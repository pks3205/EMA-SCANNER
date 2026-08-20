"""Default auto-scan worker. Never overlaps. Rate-limit aware. IST market hours."""

from __future__ import annotations

import json
import threading
from datetime import datetime, timedelta
from typing import Any

from app.config import get_settings
from app.db.models import ScannerRun, Top5Snapshot
from app.db.session import session_scope
from app.engines.query import ScannerQuery, default_query
from app.services.scanner import run_scanner
from app.timeutil import SessionPhase, is_market_open, now_ist, session_phase, to_iso

IDLE = "IDLE"
RUNNING = "RUNNING"
COMPLETED = "COMPLETED"
FAILED = "FAILED"

CHANGE_NEW = "NEW ENTRY"
CHANGE_UP = "MOVED UP"
CHANGE_DOWN = "MOVED DOWN"
CHANGE_FLAT = "UNCHANGED"
CHANGE_DROP = "DROPPED OUT"


class AutoScanEngine:
    def __init__(self, store, hub=None) -> None:
        self.store = store
        self.hub = hub
        self.lock = threading.Lock()
        self.state = IDLE
        self.last_error: str | None = None
        self.last_started: datetime | None = None
        self.last_finished: datetime | None = None
        self.next_scan: datetime | None = None
        self.last_duration_ms: int = 0
        self.last_results: dict[str, Any] | None = None
        self.top: list[dict] = []
        self.top_meta: list[dict] = []
        self.prev_top_symbols: list[str] = []
        self.dropped: list[str] = []
        self.scanned = 0
        self.universe_size = 0
        self.data_flag = "Partial"
        self.enabled = True
        self.interval = 30
        self.universe = "NIFTY500"
        self.timeframe = "5m"
        self.top_n = 5
        self.query: ScannerQuery = default_query()
        self._load_settings()

    def _load_settings(self) -> None:
        s = get_settings()
        self.enabled = s.auto_scan_enabled
        self.interval = max(s.auto_scan_interval_seconds, s.auto_scan_min_interval_seconds)
        self.universe = s.auto_scan_universe
        self.timeframe = s.auto_scan_timeframe
        self.top_n = s.auto_scan_top_n
        self.query = default_query()
        self.query.universe = self.universe
        self.query.timeframe = self.timeframe

    def apply_settings(self, payload: dict) -> None:
        s = get_settings()
        if "enabled" in payload:
            self.enabled = bool(payload["enabled"])
        if "interval" in payload:
            self.interval = max(int(payload["interval"]), s.auto_scan_min_interval_seconds)
        if "universe" in payload:
            self.universe = str(payload["universe"])
        if "timeframe" in payload:
            self.timeframe = str(payload["timeframe"])
        if "top_n" in payload:
            self.top_n = max(1, min(25, int(payload["top_n"])))
        self.query.universe = self.universe
        self.query.timeframe = self.timeframe

    def should_run_auto(self) -> bool:
        if not self.enabled:
            return False
        s = get_settings()
        if s.data_provider == "mock" and s.mock_force_open:
            return True
        return is_market_open()

    def scan(self, *, reason: str = "auto", force: bool = False) -> dict[str, Any]:
        if not self.lock.acquire(blocking=False):
            return {
                "ok": False,
                "state": RUNNING,
                "message": "A scan is already running. Duplicate scan avoided.",
            }
        try:
            return self._scan_locked(reason=reason, force=force)
        finally:
            self.lock.release()

    def _scan_locked(self, *, reason: str, force: bool) -> dict[str, Any]:
        phase = session_phase()
        simulated = get_settings().data_provider == "mock" and get_settings().mock_force_open
        live_label = "LIVE"
        if not is_market_open() and not (force or simulated):
            self.state = COMPLETED
            return {
                "ok": True,
                "state": self.state,
                "market": "MARKET CLOSED",
                "phase": phase.value,
                "message": "Market closed. Showing last results. Use SCAN NOW to refresh from cached data.",
                "top": self.top_payload(),
                "status": self.status_payload(),
            }
        if not is_market_open():
            live_label = "HISTORICAL" if not simulated else "SIMULATED"

        self.state = RUNNING
        self.last_started = now_ist()
        self.last_error = None
        try:
            if reason in {"auto", "manual"} and hasattr(self.store, "step_live"):
                self.store.step_live()
            result = run_scanner(self.store, self.query)
            self.last_results = result
            self.scanned = result["scanned"]
            self.universe_size = result["universe_size"]
            self.last_duration_ms = result["duration_ms"]
            ranked = result["results"]
            new_top = ranked[: self.top_n]
            self._detect_changes(new_top)
            self.top = new_top
            self.state = COMPLETED
            self.last_finished = now_ist()
            self.next_scan = self.last_finished + timedelta(seconds=self.interval)
            self.data_flag = "Fresh" if result["skipped"] == 0 else "Partial"
            if self.store.provider.status().rate_limited:
                self.data_flag = "Delayed"
            self._persist_run(reason, live_label, result)
            self._persist_top()
            payload = {
                "ok": True,
                "state": self.state,
                "market": phase.value,
                "label": live_label,
                "reason": reason,
                "top": self.top_payload(),
                "matched": result["matched"],
                "scanned": result["scanned"],
                "duration_ms": result["duration_ms"],
                "status": self.status_payload(),
            }
            if self.hub:
                try:
                    self.hub.broadcast_nowait(
                        {"type": "scanner_update", "payload": payload}
                    )
                except Exception:  # noqa: BLE001
                    pass
            return payload
        except Exception as exc:  # noqa: BLE001
            self.state = FAILED
            self.last_error = "Scanner engine failed. Results may be stale."
            self.last_finished = now_ist()
            self.next_scan = self.last_finished + timedelta(seconds=self.interval)
            self._persist_failed(reason, str(type(exc).__name__))
            return {
                "ok": False,
                "state": FAILED,
                "message": self.last_error,
                "status": self.status_payload(),
            }

    def _detect_changes(self, new_top: list[dict]) -> None:
        new_syms = [r["symbol"] for r in new_top]
        old = self.prev_top_symbols
        old_rank = {s: i for i, s in enumerate(old)}
        meta = []
        for i, r in enumerate(new_top):
            sym = r["symbol"]
            if sym not in old_rank:
                change = CHANGE_NEW
            elif old_rank[sym] == i:
                change = CHANGE_FLAT
            elif old_rank[sym] > i:
                change = CHANGE_UP
            else:
                change = CHANGE_DOWN
            meta.append(
                {
                    "rank": i + 1,
                    "symbol": sym,
                    "change": change,
                    "prev_rank": old_rank.get(sym),
                }
            )
        dropped = [s for s in old if s not in new_syms]
        self.dropped = dropped
        self.top_meta = meta
        self.prev_top_symbols = new_syms

    def _persist_run(self, reason: str, label: str, result: dict) -> None:
        try:
            with session_scope() as db:
                db.add(
                    ScannerRun(
                        scanner_name="default",
                        mode=reason if reason != "auto" else ("live" if label == "LIVE" else label.lower()),
                        universe=self.universe,
                        timeframe=self.timeframe,
                        status=COMPLETED,
                        scanned=result["scanned"],
                        universe_size=result["universe_size"],
                        duration_ms=result["duration_ms"],
                        started_at=self.last_started,
                        finished_at=self.last_finished,
                    )
                )
        except Exception:  # noqa: BLE001
            pass

    def _persist_failed(self, reason: str, err: str) -> None:
        try:
            with session_scope() as db:
                db.add(
                    ScannerRun(
                        scanner_name="default",
                        mode=reason,
                        universe=self.universe,
                        timeframe=self.timeframe,
                        status=FAILED,
                        error=err,
                        started_at=self.last_started,
                        finished_at=self.last_finished,
                    )
                )
        except Exception:  # noqa: BLE001
            pass

    def _persist_top(self) -> None:
        try:
            payload = json.dumps(
                {
                    "top": self.top_payload(),
                    "dropped": self.dropped,
                    "taken_at": to_iso(now_ist()),
                }
            )
            with session_scope() as db:
                db.add(
                    Top5Snapshot(
                        universe=self.universe,
                        timeframe=self.timeframe,
                        payload_json=payload,
                    )
                )
                # retain last 200 snapshots only
                rows = (
                    db.query(Top5Snapshot)
                    .order_by(Top5Snapshot.taken_at.desc())
                    .offset(200)
                    .all()
                )
                for r in rows:
                    db.delete(r)
        except Exception:  # noqa: BLE001
            pass

    def top_payload(self) -> list[dict]:
        out = []
        meta_by = {m["symbol"]: m for m in self.top_meta}
        for i, r in enumerate(self.top):
            m = meta_by.get(r["symbol"], {})
            out.append(
                {
                    "rank": i + 1,
                    "symbol": r["symbol"],
                    "name": r.get("name"),
                    "price": r.get("price"),
                    "score": (r.get("score") or {}).get("total"),
                    "quality": r.get("quality"),
                    "ema_compression": (r.get("ema") or {}).get("compression_pct"),
                    "ema_alignment": (r.get("ema") or {}).get("alignment"),
                    "rvol": (r.get("volume") or {}).get("rvol"),
                    "pcr": r.get("pcr_display"),
                    "oi_structure": r.get("oi_display"),
                    "mtf": (r.get("mtf") or {}).get("summary"),
                    "freshness": r.get("freshness"),
                    "is_fno": r.get("is_fno"),
                    "change": m.get("change", CHANGE_FLAT),
                    "why": r.get("why"),
                    "warnings": r.get("warnings") or [],
                }
            )
        return out

    def status_payload(self) -> dict:
        phase = session_phase()
        simulated = get_settings().data_provider == "mock" and get_settings().mock_force_open
        market_label = "MARKET CLOSED" if phase == SessionPhase.MARKET_CLOSED and not simulated else phase.value
        scanner_health = "Healthy"
        if self.state == FAILED:
            scanner_health = "Error"
        elif self.data_flag in {"Delayed", "Partial"}:
            scanner_health = "Warning"
        now = now_ist()
        remaining = None
        if self.next_scan:
            remaining = max(0, int((self.next_scan - now).total_seconds()))
        return {
            "auto_scan": "ON" if self.enabled else "OFF",
            "state": self.state,
            "last_scan": to_iso(self.last_finished),
            "next_scan": to_iso(self.next_scan),
            "countdown_s": remaining,
            "universe": self.universe,
            "timeframe": self.timeframe,
            "scanned": self.scanned,
            "universe_size": self.universe_size,
            "data": self.data_flag,
            "scanner": scanner_health,
            "market": market_label,
            "phase": phase.value,
            "simulated": simulated,
            "duration_ms": self.last_duration_ms,
            "error": self.last_error,
            "top_n": self.top_n,
            "interval": self.interval,
            "dropped": self.dropped,
        }

    def results_table(self, limit: int = 100) -> list[dict]:
        if not self.last_results:
            return []
        rows = []
        for r in self.last_results["results"][:limit]:
            rows.append(
                {
                    "symbol": r["symbol"],
                    "name": r.get("name"),
                    "price": r.get("price"),
                    "change_pct": r.get("change_pct"),
                    "ema_compression": (r.get("ema") or {}).get("compression_pct"),
                    "ema_alignment": (r.get("ema") or {}).get("alignment"),
                    "rvol": (r.get("volume") or {}).get("rvol"),
                    "pcr": r.get("pcr_display"),
                    "oi_structure": r.get("oi_display"),
                    "mtf": (r.get("mtf") or {}).get("summary"),
                    "price_zone": (r.get("zones") or {}).get("primary"),
                    "score": (r.get("score") or {}).get("total"),
                    "quality": r.get("quality"),
                    "status": r.get("lifecycle"),
                    "warnings": r.get("warnings") or [],
                    "is_fno": r.get("is_fno"),
                    "sector": r.get("sector"),
                    "freshness": r.get("freshness"),
                }
            )
        return rows
