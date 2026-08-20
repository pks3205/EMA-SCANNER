from __future__ import annotations

import numpy as np
from app.engines.ema import (
    alignment,
    analyze_ema,
    compression_bucket,
    compression_percent,
    crossover_state,
    ema_series,
)


def test_ema_constant_series():
    x = np.ones(300) * 100.0
    e = ema_series(x, 20)
    assert abs(e[-1] - 100.0) < 1e-6


def test_ema_known_step():
    x = np.array([1.0, 2.0, 3.0, 4.0, 5.0], dtype=float)
    e = ema_series(x, 3)
    assert e.shape == x.shape
    assert not np.isnan(e[-1])
    assert e[-1] > e[2]


def test_bullish_alignment():
    emas = {5: 105, 20: 104, 50: 103, 100: 102, 200: 100}
    assert alignment(emas) == "Bullish"


def test_bearish_alignment():
    emas = {5: 95, 20: 96, 50: 97, 100: 98, 200: 100}
    assert alignment(emas) == "Bearish"


def test_mixed_alignment():
    emas = {5: 105, 20: 90, 50: 103, 100: 102, 200: 100}
    assert alignment(emas) == "Mixed"


def test_compression_formula():
    emas = {5: 101.0, 20: 100.5, 50: 100.2, 100: 100.1, 200: 100.0}
    pct = compression_percent(emas, 100.0)
    assert pct is not None
    assert abs(pct - 1.0) < 1e-9


def test_compression_buckets_from_config():
    assert compression_bucket(0.4, 0.5, 1.0, 2.0) == "Extreme"
    assert compression_bucket(0.8, 0.5, 1.0, 2.0) == "Tight"
    assert compression_bucket(1.5, 0.5, 1.0, 2.0) == "Moderate"
    assert compression_bucket(3.0, 0.5, 1.0, 2.0) == "Wide"
    assert compression_bucket(None, 0.5, 1.0, 2.0) == "Unknown"


def test_analyze_ema_on_trend():
    t = np.arange(250)
    closes = 100 + t * 0.2
    snap = analyze_ema(closes)
    assert snap.alignment == "Bullish"
    assert snap.ema200_ready
    assert snap.price_vs_ema200 == "above"
    assert snap.compression_pct is not None


def test_crossover_bullish():
    slow = np.array([10.0, 10.0, 10.0, 10.0, 10.0])
    fast = np.array([9.0, 9.5, 9.8, 10.2, 10.5])
    assert crossover_state(fast, slow) == "bullish_cross"


def test_short_history_not_ready():
    closes = np.linspace(100, 110, 40)
    snap = analyze_ema(closes)
    assert snap.bars_available == 40
    assert snap.ema200_ready is False
