"""Liquidity classification. Never hide the warning — always expose it."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class LiquiditySnapshot:
    classification: str
    min_price_ok: bool
    avg_volume_ok: bool
    avg_turnover_ok: bool
    warnings: list[str]
    avg_volume: float | None
    avg_turnover: float | None
    price: float | None

    def as_dict(self) -> dict:
        return {
            "classification": self.classification,
            "min_price_ok": self.min_price_ok,
            "avg_volume_ok": self.avg_volume_ok,
            "avg_turnover_ok": self.avg_turnover_ok,
            "warnings": self.warnings,
            "avg_volume": self.avg_volume,
            "avg_turnover": self.avg_turnover,
            "price": self.price,
        }


def analyze_liquidity(
    price: float | None,
    avg_volume: float | None,
    *,
    min_price: float = 20.0,
    min_avg_volume: float = 50_000,
    min_turnover: float = 2_000_000,
) -> LiquiditySnapshot:
    warnings: list[str] = []
    px_ok = price is not None and price >= min_price
    vol_ok = avg_volume is not None and avg_volume >= min_avg_volume
    turnover = (price * avg_volume) if (price and avg_volume) else None
    turn_ok = turnover is not None and turnover >= min_turnover
    if price is None or avg_volume is None:
        warnings.append("WIDE/UNKNOWN MARKET QUALITY")
        cls = "Unknown"
    elif not px_ok or not vol_ok:
        if not vol_ok:
            warnings.append("INSUFFICIENT VOLUME")
        if not px_ok:
            warnings.append("LOW LIQUIDITY")
        warnings.append("LOW LIQUIDITY")
        cls = "Low"
    elif not turn_ok:
        warnings.append("LOW LIQUIDITY")
        cls = "Moderate"
    else:
        cls = "Adequate"
    # de-dupe
    uniq = []
    for w in warnings:
        if w not in uniq:
            uniq.append(w)
    return LiquiditySnapshot(
        classification=cls,
        min_price_ok=bool(px_ok),
        avg_volume_ok=bool(vol_ok),
        avg_turnover_ok=bool(turn_ok),
        warnings=uniq,
        avg_volume=avg_volume,
        avg_turnover=turnover,
        price=price,
    )
