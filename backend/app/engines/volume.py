"""Volume / relative-volume engine."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np


def rvol(current: float, average: float) -> float | None:
    if average is None or average <= 0 or current is None:
        return None
    return float(current / average)


def average_volume(volumes: np.ndarray, lookback: int = 20, *, exclude_last: bool = True) -> float | None:
    arr = np.asarray(volumes, dtype=np.float64)
    if arr.size == 0:
        return None
    body = arr[:-1] if exclude_last and arr.size > 1 else arr
    if body.size == 0:
        return None
    window = body[-lookback:]
    window = window[~np.isnan(window)]
    if window.size == 0:
        return None
    return float(np.mean(window))


def rvol_bucket(value: float | None, low: float, normal: float, elevated: float) -> str:
    if value is None:
        return "Unknown"
    if value < low:
        return "Low"
    if value < normal:
        return "Normal"
    if value < elevated:
        return "Elevated"
    return "High"


def volume_state(value: float | None, low: float, normal: float, elevated: float) -> str:
    """dry-up / contraction / expansion / spike from RVOL."""
    if value is None:
        return "unknown"
    if value < 0.5:
        return "dry_up"
    if value < low:
        return "contraction"
    if value >= elevated:
        return "spike"
    if value >= normal:
        return "expansion"
    return "normal"


@dataclass
class VolumeSnapshot:
    current: float | None
    average: float | None
    rvol: float | None
    bucket: str
    state: str
    lookback: int
    turnover: float | None

    def as_dict(self) -> dict:
        return {
            "current": self.current,
            "average": self.average,
            "rvol": self.rvol,
            "bucket": self.bucket,
            "state": self.state,
            "lookback": self.lookback,
            "turnover": self.turnover,
        }


def analyze_volume(
    volumes: np.ndarray,
    price: float | None = None,
    *,
    lookback: int = 20,
    low: float = 0.75,
    normal: float = 1.25,
    elevated: float = 2.0,
) -> VolumeSnapshot:
    arr = np.asarray(volumes, dtype=np.float64)
    current = float(arr[-1]) if arr.size else None
    avg = average_volume(arr, lookback=lookback)
    rv = rvol(current or 0.0, avg or 0.0) if current is not None and avg else None
    turnover = None
    if current is not None and price:
        turnover = float(current * price)
    return VolumeSnapshot(
        current=current,
        average=avg,
        rvol=rv,
        bucket=rvol_bucket(rv, low, normal, elevated),
        state=volume_state(rv, low, normal, elevated),
        lookback=lookback,
        turnover=turnover,
    )
