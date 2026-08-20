"""Background jobs: auto-scan, quality ping, instrument freshness."""

from __future__ import annotations

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger

from app.config import get_settings
from app.timeutil import now_ist


def build_scheduler(autoscan, alerts, store, hub) -> BackgroundScheduler:
    settings = get_settings()
    sched = BackgroundScheduler(timezone="Asia/Kolkata")

    def _auto() -> None:
        if not autoscan.enabled:
            return
        if not autoscan.should_run_auto():
            autoscan.next_scan = None
            return
        if autoscan.state == "RUNNING":
            return
        result = autoscan.scan(reason="auto")
        if result.get("ok") and result.get("top"):
            alerts.evaluate_top(result["top"], autoscan.timeframe)

    def _quality() -> None:
        if hub:
            hub.broadcast_nowait(
                {
                    "type": "data_quality",
                    "payload": {
                        "quality": store.quality,
                        "at": now_ist().isoformat(),
                        "status": autoscan.status_payload(),
                    },
                }
            )

    sched.add_job(
        _auto,
        IntervalTrigger(seconds=max(settings.auto_scan_min_interval_seconds, autoscan.interval)),
        id="auto_scan",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )
    sched.add_job(
        _quality,
        IntervalTrigger(seconds=15),
        id="quality_ping",
        max_instances=1,
        coalesce=True,
        replace_existing=True,
    )
    return sched
