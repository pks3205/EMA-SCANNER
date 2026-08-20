"""Alert evaluation with cooldown / de-duplication. Browser channel first; Telegram adapter ready."""

from __future__ import annotations

import json
from datetime import timedelta

from app.db.models import Alert
from app.db.session import session_scope
from app.timeutil import now_ist, to_iso


class AlertEngine:
    def __init__(self, hub=None, cooldown_s: int = 300) -> None:
        self.hub = hub
        self.cooldown_s = cooldown_s

    def evaluate_top(self, top: list[dict], timeframe: str) -> list[dict]:
        created: list[dict] = []
        now = now_ist()
        with session_scope() as db:
            for row in top:
                key = f"{row['symbol']}:{timeframe}:{int(row.get('score') or 0)//5}"
                recent = (
                    db.query(Alert)
                    .filter(Alert.cooldown_key == key)
                    .order_by(Alert.created_at.desc())
                    .first()
                )
                if recent and recent.created_at and (now - recent.created_at) < timedelta(seconds=self.cooldown_s):
                    continue
                body = (
                    f"EMA RADAR\n{row['symbol']}\n{timeframe}\n\n"
                    f"Compression: {row.get('ema_compression')}\n"
                    f"RVOL: {row.get('rvol')}\n"
                    f"PCR: {row.get('pcr')}\n"
                    f"OI: {row.get('oi_structure')}\n"
                    f"Score: {row.get('score')}\n"
                    f"Quality: {row.get('quality')}\n"
                    f"Freshness: {row.get('freshness')}\n"
                    f"Time: {to_iso(now)}"
                )
                rec = Alert(
                    symbol=row["symbol"],
                    title=f"{row['symbol']} {row.get('quality')} {row.get('score')}",
                    body=body,
                    channel="browser",
                    score=float(row.get("score") or 0),
                    payload_json=json.dumps(row, default=str),
                    cooldown_key=key,
                    delivered=True,
                )
                db.add(rec)
                db.flush()
                item = {
                    "id": rec.id,
                    "symbol": rec.symbol,
                    "title": rec.title,
                    "body": rec.body,
                    "score": rec.score,
                    "created_at": to_iso(now),
                    "channel": rec.channel,
                }
                created.append(item)
        if created and self.hub:
            self.hub.broadcast_nowait({"type": "alert", "payload": created})
        return created

    def list_alerts(self, limit: int = 50) -> list[dict]:
        with session_scope() as db:
            rows = db.query(Alert).order_by(Alert.created_at.desc()).limit(limit).all()
            return [
                {
                    "id": r.id,
                    "symbol": r.symbol,
                    "title": r.title,
                    "body": r.body,
                    "score": r.score,
                    "created_at": to_iso(r.created_at),
                    "channel": r.channel,
                }
                for r in rows
            ]
