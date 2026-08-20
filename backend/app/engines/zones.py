"""Configurable price-zone proximity."""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class PriceZones:
    previous_day_high: float | None = None
    previous_day_low: float | None = None
    day_high: float | None = None
    day_low: float | None = None
    previous_close: float | None = None
    vwap: float | None = None
    week_52_high: float | None = None
    week_52_low: float | None = None
    opening_range_high: float | None = None
    opening_range_low: float | None = None
    ema200: float | None = None
    nearby: list[str] = field(default_factory=list)
    primary: str | None = None

    def as_dict(self) -> dict:
        return {
            "previous_day_high": self.previous_day_high,
            "previous_day_low": self.previous_day_low,
            "day_high": self.day_high,
            "day_low": self.day_low,
            "previous_close": self.previous_close,
            "vwap": self.vwap,
            "week_52_high": self.week_52_high,
            "week_52_low": self.week_52_low,
            "opening_range_high": self.opening_range_high,
            "opening_range_low": self.opening_range_low,
            "ema200": self.ema200,
            "nearby": self.nearby,
            "primary": self.primary,
        }


def _near(price: float, level: float | None, pct: float) -> bool:
    if level is None or price <= 0:
        return False
    return abs(price - level) / price * 100.0 <= pct


def analyze_zones(
    price: float,
    *,
    pdh: float | None = None,
    pdl: float | None = None,
    day_high: float | None = None,
    day_low: float | None = None,
    prev_close: float | None = None,
    vwap: float | None = None,
    high_52w: float | None = None,
    low_52w: float | None = None,
    orh: float | None = None,
    orl: float | None = None,
    ema200: float | None = None,
    proximity_pct: float = 0.35,
) -> PriceZones:
    z = PriceZones(
        previous_day_high=pdh,
        previous_day_low=pdl,
        day_high=day_high,
        day_low=day_low,
        previous_close=prev_close,
        vwap=vwap,
        week_52_high=high_52w,
        week_52_low=low_52w,
        opening_range_high=orh,
        opening_range_low=orl,
        ema200=ema200,
    )
    checks = [
        ("Previous Day High", pdh),
        ("Previous Day Low", pdl),
        ("Day High", day_high),
        ("Day Low", day_low),
        ("Previous Close", prev_close),
        ("VWAP", vwap),
        ("EMA200", ema200),
        ("52-week High", high_52w),
        ("52-week Low", low_52w),
        ("Opening Range High", orh),
        ("Opening Range Low", orl),
    ]
    nearby: list[str] = []
    closest_name = None
    closest_dist = 1e18
    for name, level in checks:
        if level is None:
            continue
        dist = abs(price - level) / price * 100.0 if price else 1e18
        if dist < closest_dist:
            closest_dist = dist
            closest_name = name
        if _near(price, level, proximity_pct):
            nearby.append(name)
    z.nearby = nearby
    z.primary = nearby[0] if nearby else closest_name
    return z
