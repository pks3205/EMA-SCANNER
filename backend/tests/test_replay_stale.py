from __future__ import annotations

from datetime import datetime, timedelta

import numpy as np
from app.services.market_store import CandleSet
from app.timeutil import IST, is_market_open, session_phase


def _ns_array(times: list[datetime]) -> np.ndarray:
    return np.array([int(t.timestamp() * 1_000_000_000) for t in times], dtype="datetime64[ns]")


def test_as_of_drops_future_bars():
    n = 10
    start = datetime(2026, 8, 20, 10, 0, tzinfo=IST)
    ts = _ns_array([start + timedelta(minutes=5 * i) for i in range(n)])
    cs = CandleSet(
        ts=ts,
        open=np.arange(n, dtype=float),
        high=np.arange(n, dtype=float) + 1,
        low=np.arange(n, dtype=float) - 1,
        close=np.arange(n, dtype=float) + 0.5,
        volume=np.ones(n),
    )
    as_of = start + timedelta(minutes=20)  # bar index 4
    clipped = cs.as_of(as_of)
    assert clipped.close.size == 5
    assert float(clipped.close[-1]) == 4.5


def test_session_phase_weekend_closed():
    saturday = datetime(2026, 8, 22, 12, 0, tzinfo=IST)
    assert session_phase(saturday).value == "market_closed"
    assert is_market_open(saturday) is False


def test_session_phase_weekday_open():
    thursday = datetime(2026, 8, 20, 11, 0, tzinfo=IST)
    assert is_market_open(thursday) is True
