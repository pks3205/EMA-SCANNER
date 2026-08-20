"""Scanner orchestration: query → snapshots → score → rank. Purely rule-based."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from app.config import Settings, get_settings
from app.engines.explain import explain_setup
from app.engines.lifecycle import classify_lifecycle
from app.engines.query import ScannerQuery, default_query, matches
from app.engines.score import score_setup
from app.services.market_store import MarketStore
from app.services.universe import universe_symbols
from app.timeutil import now_ist


def enrich(row: dict, query: ScannerQuery, settings: Settings) -> dict:
    ema = row["ema"]
    vol = row["volume"]
    oi = row["oi"]
    mtf = row["mtf"]
    breakdown = score_setup(
        ema_alignment=ema.get("alignment") or "Mixed",
        compression_pct=ema.get("compression_pct"),
        compression_max=settings.default_compression_max,
        rvol=vol.get("rvol"),
        rvol_min=settings.default_rvol_min,
        oi_available=bool(oi.get("available")),
        is_fno=bool(row.get("is_fno")),
        oi_structure=oi.get("structure"),
        pcr=oi.get("pcr"),
        pcr_min=query.pcr_min or 1.0,
        pcr_max=query.pcr_max or 1.2,
        mtf_summary=mtf.get("summary") or "Unknown",
        mtf_conflict=bool(mtf.get("conflict")),
        regime=(row.get("regime") or {}).get("regime") or "Unknown",
        liquidity_class=(row.get("liquidity") or {}).get("classification") or "Unknown",
        ema200_ready=bool(ema.get("ema200_ready")),
        price_vs_ema200=ema.get("price_vs_ema200") or "unknown",
        weights=settings.score_weights(),
    )
    row["score"] = breakdown.as_dict()
    row["quality"] = breakdown.quality
    row["lifecycle"] = classify_lifecycle(
        compression_pct=ema.get("compression_pct"),
        expansion=ema.get("expansion") or "unknown",
        rvol=vol.get("rvol"),
        alignment=ema.get("alignment") or "Mixed",
        price_vs_ema200=ema.get("price_vs_ema200") or "unknown",
        nearby_break_zone=any(
            z in (row.get("zones") or {}).get("nearby") or []
            for z in ("Day High", "Previous Day High", "52-week High", "Day Low", "Previous Day Low")
        ),
    )
    row["why"] = explain_setup(row)
    row["pcr_display"] = "N/A" if not row.get("is_fno") else (
        f"{oi['pcr']:.2f}" if oi.get("pcr") is not None else "N/A"
    )
    row["oi_display"] = "N/A — Non-F&O" if not row.get("is_fno") else (oi.get("structure") or "Neutral/Unclear")
    return row


def run_scanner(
    store: MarketStore,
    query: ScannerQuery | None = None,
    *,
    as_of: datetime | None = None,
    watchlist: list[str] | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    query = query or default_query()
    symbols = watchlist if watchlist is not None else universe_symbols(query.universe)
    started = now_ist()
    rows: list[dict] = []
    scanned = 0
    skipped = 0
    for sym in symbols:
        scanned += 1
        snap = store.snapshot(sym, query.timeframe, as_of=as_of)
        if snap is None:
            skipped += 1
            continue
        snap = enrich(snap, query, settings)
        if matches(snap, query):
            rows.append(snap)
    rows.sort(key=lambda r: (r.get("score") or {}).get("total") or 0, reverse=True)
    finished = now_ist()
    duration_ms = int((finished - started).total_seconds() * 1000)
    return {
        "query": query.model_dump(),
        "mode": "historical" if as_of else "live",
        "as_of": as_of.isoformat() if as_of else None,
        "universe": query.universe,
        "timeframe": query.timeframe,
        "scanned": scanned,
        "universe_size": len(symbols),
        "skipped": skipped,
        "matched": len(rows),
        "duration_ms": duration_ms,
        "generated_at": finished.isoformat(),
        "results": rows,
    }
