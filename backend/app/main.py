"""EMA OI RADAR — FastAPI application."""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from app.api.routes import router
from app.config import get_settings
from app.db.session import get_engine, init_db, session_scope
from app.jobs.scheduler import build_scheduler
from app.logging import get_logger, setup_logging
from app.providers.factory import get_provider
from app.seed import seed_if_empty
from app.services.alerts import AlertEngine
from app.services.autoscan import AutoScanEngine
from app.services.market_store import MarketStore
from app.ws.hub import Hub

log = get_logger("ema.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    setup_logging(settings.log_level)
    settings.ensure_dirs()
    from app.services.broker import apply_saved_credentials

    apply_saved_credentials(settings)
    init_db()
    with session_scope() as db:
        seed_if_empty(db)

    hub = Hub()
    try:
        hub.bind_loop(asyncio.get_running_loop())
    except RuntimeError:
        pass

    provider = get_provider(settings)
    store = MarketStore(provider=provider, settings=settings)
    log.info("bootstrapping market store", provider=provider.name)
    # Bootstrap is CPU-heavy; run in a thread so startup stays responsive.
    await asyncio.to_thread(store.bootstrap)

    autoscan = AutoScanEngine(store, hub=hub)
    alerts = AlertEngine(hub=hub)

    app.state.settings = settings
    app.state.store = store
    app.state.autoscan = autoscan
    app.state.alerts = alerts
    app.state.hub = hub
    app.state.provider = provider

    # Initial scan so the dashboard is useful immediately.
    await asyncio.to_thread(autoscan.scan, reason="startup", force=True)

    scheduler = build_scheduler(autoscan, alerts, store, hub)
    scheduler.start()
    app.state.scheduler = scheduler
    log.info("ema oi radar ready", instruments=len(store.symbols), provider=provider.name)
    yield
    scheduler.shutdown(wait=False)
    provider.disconnect()


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="EMA OI RADAR API",
        version="1.0.0",
        description=(
            "Explainable EMA + Volume + OI/PCR market scanner for the Indian cash and F&O universe. "
            "Not a buy/sell signal generator."
        ),
        lifespan=lifespan,
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        openapi_url="/api/openapi.json",
    )
    origins = settings.cors_origin_list
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"] if origins == ["*"] else origins,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def _safe_errors(request: Request, call_next):
        try:
            return await call_next(request)
        except Exception:  # noqa: BLE001
            log.exception("unhandled")
            return JSONResponse(
                status_code=500,
                content={
                    "error": "Market-data or scanner service failed. Results may be stale.",
                    "path": request.url.path,
                },
            )

    app.include_router(router)

    @app.get("/api/v1/system")
    def system(request: Request) -> dict:
        settings = request.app.state.settings
        store = request.app.state.store
        db_ok = True
        try:
            with get_engine().connect() as conn:
                conn.execute(text("SELECT 1"))
        except Exception:  # noqa: BLE001
            db_ok = False
        p = store.provider.status()
        return {
            "broker": p.connected if p.mode == "angelone" else False,
            "broker_mode": p.mode,
            "market_data": p.connected,
            "oi": p.connected,
            "database": db_ok,
            "engine": request.app.state.autoscan.state != "FAILED",
            "provider_detail": p.detail,
            "database_backend": "sqlite" if settings.is_sqlite else "postgresql",
        }

    # Serve built frontend if present (production / docker).
    dist = Path(__file__).resolve().parents[2] / "frontend" / "dist"
    if dist.is_dir():
        app.mount("/", StaticFiles(directory=str(dist), html=True), name="ui")

    return app


app = create_app()
