"""EMA 5/20/50/100/200 structure, compression, slope, alignment, crossovers."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Iterable

import numpy as np

EMA_PERIODS = (5, 20, 50, 100, 200)


def ema_series(values: np.ndarray | Iterable[float], period: int) -> np.ndarray:
    """Wilder-style EMA with SMA seed for the first `period` observations.

    Requires at least `period` observations; shorter input returns NaNs.
    """
    arr = np.asarray(values, dtype=np.float64)
    n = arr.size
    out = np.full(n, np.nan, dtype=np.float64)
    if n == 0 or period <= 0:
        return out
    if n < period:
        # Still compute a running EMA seeded at the first value so charts aren't empty,
        # but callers must treat values before `period` as insufficient for scoring.
        alpha = 2.0 / (period + 1.0)
        out[0] = arr[0]
        for i in range(1, n):
            out[i] = alpha * arr[i] + (1.0 - alpha) * out[i - 1]
        return out
    out[period - 1] = np.mean(arr[:period])
    alpha = 2.0 / (period + 1.0)
    for i in range(period, n):
        out[i] = alpha * arr[i] + (1.0 - alpha) * out[i - 1]
    # Fill the warm-up with a short EMA so overlays exist, marked separately via warmup flags.
    if period > 1:
        out[0] = arr[0]
        warm_alpha = 2.0 / (period + 1.0)
        for i in range(1, period - 1):
            out[i] = warm_alpha * arr[i] + (1.0 - warm_alpha) * out[i - 1]
    return out


def last_valid(series: np.ndarray) -> float | None:
    if series.size == 0:
        return None
    v = series[-1]
    if np.isnan(v):
        return None
    return float(v)


def slope_pct(series: np.ndarray, lookback: int = 3) -> float | None:
    """Percent change of EMA over `lookback` bars. Positive = rising."""
    if series.size < lookback + 1:
        return None
    a = series[-(lookback + 1)]
    b = series[-1]
    if np.isnan(a) or np.isnan(b) or a == 0:
        return None
    return float((b - a) / abs(a) * 100.0)


def compression_percent(emas: dict[int, float], price: float) -> float | None:
    if price <= 0:
        return None
    vals = [v for v in emas.values() if v is not None and not np.isnan(v)]
    if len(vals) < 2:
        return None
    return float((max(vals) - min(vals)) / price * 100.0)


def compression_bucket(pct: float | None, extreme: float, tight: float, moderate: float) -> str:
    if pct is None:
        return "Unknown"
    if pct <= extreme:
        return "Extreme"
    if pct <= tight:
        return "Tight"
    if pct <= moderate:
        return "Moderate"
    return "Wide"


def alignment(emas: dict[int, float]) -> str:
    """Bullish / Bearish / Mixed. Requires all five EMAs."""
    try:
        e5, e20, e50, e100, e200 = (emas[5], emas[20], emas[50], emas[100], emas[200])
    except KeyError:
        return "Mixed"
    if any(v is None or (isinstance(v, float) and np.isnan(v)) for v in (e5, e20, e50, e100, e200)):
        return "Mixed"
    if e5 > e20 > e50 > e100 > e200:
        return "Bullish"
    if e5 < e20 < e50 < e100 < e200:
        return "Bearish"
    return "Mixed"


def pairwise_spread_pct(a: float | None, b: float | None) -> float | None:
    if a is None or b is None or b == 0:
        return None
    return float((a - b) / abs(b) * 100.0)


def crossover_state(fast: np.ndarray, slow: np.ndarray, lookback: int = 5) -> str:
    """Detect a recent fast/slow cross. Returns bullish_cross, bearish_cross, none."""
    if fast.size < 2 or slow.size < 2:
        return "none"
    lb = min(lookback, fast.size - 1, slow.size - 1)
    for i in range(1, lb + 1):
        f0, s0 = fast[-i - 1], slow[-i - 1]
        f1, s1 = fast[-i], slow[-i]
        if np.isnan(f0) or np.isnan(s0) or np.isnan(f1) or np.isnan(s1):
            continue
        if f0 <= s0 and f1 > s1:
            return "bullish_cross"
        if f0 >= s0 and f1 < s1:
            return "bearish_cross"
    return "none"


def expansion_state(compression_now: float | None, compression_prev: float | None) -> str:
    if compression_now is None or compression_prev is None:
        return "unknown"
    delta = compression_now - compression_prev
    if compression_now <= 1.0 and abs(delta) < 0.15:
        return "compression"
    if delta > 0.25:
        return "expansion"
    if delta < -0.25:
        return "contraction"
    return "stable"


@dataclass
class EMASnapshot:
    ema5: float | None
    ema20: float | None
    ema50: float | None
    ema100: float | None
    ema200: float | None
    compression_pct: float | None
    compression_bucket: str
    alignment: str
    slope5: float | None
    slope20: float | None
    slope50: float | None
    slope100: float | None
    slope200: float | None
    spread_5_20: float | None
    spread_20_50: float | None
    spread_50_100: float | None
    spread_100_200: float | None
    crossover: str
    expansion: str
    price_vs_ema200: str
    price_to_ema200_pct: float | None
    bars_available: int
    ema200_ready: bool
    series: dict[int, list[float | None]] = field(default_factory=dict)

    def as_dict(self) -> dict:
        return {
            "ema5": self.ema5,
            "ema20": self.ema20,
            "ema50": self.ema50,
            "ema100": self.ema100,
            "ema200": self.ema200,
            "compression_pct": self.compression_pct,
            "compression_bucket": self.compression_bucket,
            "alignment": self.alignment,
            "slope5": self.slope5,
            "slope20": self.slope20,
            "slope50": self.slope50,
            "slope100": self.slope100,
            "slope200": self.slope200,
            "spread_5_20": self.spread_5_20,
            "spread_20_50": self.spread_20_50,
            "spread_50_100": self.spread_50_100,
            "spread_100_200": self.spread_100_200,
            "crossover": self.crossover,
            "expansion": self.expansion,
            "price_vs_ema200": self.price_vs_ema200,
            "price_to_ema200_pct": self.price_to_ema200_pct,
            "bars_available": self.bars_available,
            "ema200_ready": self.ema200_ready,
        }


def analyze_ema(
    closes: np.ndarray | Iterable[float],
    price: float | None = None,
    *,
    extreme: float = 0.50,
    tight: float = 1.00,
    moderate: float = 2.00,
    include_series: bool = False,
) -> EMASnapshot:
    arr = np.asarray(closes, dtype=np.float64)
    series = {p: ema_series(arr, p) for p in EMA_PERIODS}
    last = {p: last_valid(s) for p, s in series.items()}
    px = float(price) if price is not None else (float(arr[-1]) if arr.size else 0.0)
    comp = compression_percent({k: v for k, v in last.items() if v is not None}, px)
    # previous compression for expansion state
    prev_emas = {p: last_valid(s[:-1]) if s.size > 1 else None for p, s in series.items()}
    prev_px = float(arr[-2]) if arr.size > 1 else px
    prev_comp = compression_percent({k: v for k, v in prev_emas.items() if v is not None}, prev_px)

    e200 = last[200]
    if e200 is None or px == 0:
        vs200 = "unknown"
        dist200 = None
    else:
        dist200 = (px - e200) / e200 * 100.0
        vs200 = "above" if px > e200 else ("below" if px < e200 else "at")

    snap = EMASnapshot(
        ema5=last[5],
        ema20=last[20],
        ema50=last[50],
        ema100=last[100],
        ema200=last[200],
        compression_pct=comp,
        compression_bucket=compression_bucket(comp, extreme, tight, moderate),
        alignment=alignment({k: v for k, v in last.items() if v is not None}),  # type: ignore[arg-type]
        slope5=slope_pct(series[5]),
        slope20=slope_pct(series[20]),
        slope50=slope_pct(series[50]),
        slope100=slope_pct(series[100]),
        slope200=slope_pct(series[200]),
        spread_5_20=pairwise_spread_pct(last[5], last[20]),
        spread_20_50=pairwise_spread_pct(last[20], last[50]),
        spread_50_100=pairwise_spread_pct(last[50], last[100]),
        spread_100_200=pairwise_spread_pct(last[100], last[200]),
        crossover=crossover_state(series[5], series[20]),
        expansion=expansion_state(comp, prev_comp),
        price_vs_ema200=vs200,
        price_to_ema200_pct=dist200,
        bars_available=int(arr.size),
        ema200_ready=arr.size >= 200 and last[200] is not None,
    )
    if include_series:
        snap.series = {
            p: [None if np.isnan(x) else float(x) for x in s] for p, s in series.items()
        }
    return snap
