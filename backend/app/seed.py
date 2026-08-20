"""First-run seed: default scanner, presets, local user, default watchlist."""

from __future__ import annotations

import json

from sqlalchemy.orm import Session

from app.db.models import AppSetting, AuditLog, SavedScanner, User, Watchlist, WatchlistItem
from app.engines.query import PRESETS, default_query
from app.timeutil import now_ist


def seed_if_empty(db: Session) -> None:
    if db.query(User).first() is None:
        user = User(username="local", display_name="Local Operator")
        db.add(user)
        db.flush()
        wl = Watchlist(user_id=user.id, name="Core")
        db.add(wl)
        db.flush()
        for sym in ["RELIANCE", "TCS", "HDFCBANK", "INFY", "SBIN", "ITC"]:
            db.add(WatchlistItem(watchlist_id=wl.id, symbol=sym))

    if db.query(SavedScanner).filter(SavedScanner.is_default == True).first() is None:  # noqa: E712
        q = default_query()
        db.add(
            SavedScanner(
                name="Default Auto Scan",
                description="NIFTY 500 / 5m / compression ≤ 1% / RVOL ≥ 1.25 / PCR 1.00–1.20 AUTO",
                is_preset=True,
                is_default=True,
                query_json=q.model_dump_json(),
            )
        )
    existing = {s.name for s in db.query(SavedScanner).all()}
    for name, query in PRESETS.items():
        if name in existing:
            continue
        db.add(
            SavedScanner(
                name=name,
                description=name,
                is_preset=True,
                is_default=False,
                query_json=query.model_dump_json(),
            )
        )
    if db.query(AppSetting).filter(AppSetting.key == "autoscan").first() is None:
        db.add(
            AppSetting(
                key="autoscan",
                value_json=json.dumps(
                    {
                        "enabled": True,
                        "interval": 30,
                        "universe": "NIFTY500",
                        "timeframe": "5m",
                        "top_n": 5,
                    }
                ),
            )
        )
    db.add(AuditLog(at=now_ist(), action="seed", detail="default configuration ensured"))
    db.commit()
