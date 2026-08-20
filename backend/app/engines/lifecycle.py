"""Objective setup lifecycle from measurable conditions. No narrative invention."""

from __future__ import annotations


def classify_lifecycle(
    *,
    compression_pct: float | None,
    expansion: str,
    rvol: float | None,
    alignment: str,
    price_vs_ema200: str,
    nearby_break_zone: bool,
) -> str:
    """
    Compression → Early Expansion → Breakout/Breakdown context → Trend → Exhaustion/Invalidation
    """
    if compression_pct is None:
        return "Unknown"
    if compression_pct <= 1.0 and expansion in ("compression", "stable", "contraction"):
        return "Compression"
    if compression_pct <= 2.0 and expansion == "expansion" and (rvol or 0) >= 1.1:
        if nearby_break_zone:
            return "Breakout/Breakdown context"
        return "Early Expansion"
    if alignment in ("Bullish", "Bearish") and compression_pct > 1.5:
        if (rvol or 0) >= 2.5 and compression_pct > 4:
            return "Exhaustion/Invalidation"
        return "Trend"
    if expansion == "expansion" and nearby_break_zone:
        return "Breakout/Breakdown context"
    return "Early Expansion"
