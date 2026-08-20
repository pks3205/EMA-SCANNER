from __future__ import annotations

import numpy as np
from app.engines.volume import analyze_volume, average_volume, rvol, rvol_bucket


def test_rvol_basic():
    assert rvol(200, 100) == 2.0
    assert rvol(50, 0) is None
    assert rvol(10, None) is None  # type: ignore[arg-type]


def test_average_excludes_last():
    vol = np.array([10.0] * 20 + [999.0])
    avg = average_volume(vol, lookback=20)
    assert avg is not None
    assert abs(avg - 10.0) < 1e-9


def test_rvol_buckets_configurable():
    assert rvol_bucket(0.5, 0.75, 1.25, 2.0) == "Low"
    assert rvol_bucket(1.0, 0.75, 1.25, 2.0) == "Normal"
    assert rvol_bucket(1.5, 0.75, 1.25, 2.0) == "Elevated"
    assert rvol_bucket(2.5, 0.75, 1.25, 2.0) == "High"


def test_analyze_volume_spike():
    vol = np.array([1000.0] * 20 + [3000.0])
    snap = analyze_volume(vol, 100.0, lookback=20)
    assert snap.rvol is not None
    assert snap.rvol == 3.0
    assert snap.bucket == "High"
    assert snap.state == "spike"
    assert snap.turnover == 3000.0 * 100.0
