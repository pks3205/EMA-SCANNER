"""Broad market regime. Contextual — never a trade signal."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class MarketRegime:
    nifty_trend: str
    banknifty_trend: str
    vix: float | None
    vix_regime: str
    breadth_pct: float | None
    regime: str
    notes: list[str]

    def as_dict(self) -> dict:
        return {
            "nifty_trend": self.nifty_trend,
            "banknifty_trend": self.banknifty_trend,
            "vix": self.vix,
            "vix_regime": self.vix_regime,
            "breadth_pct": self.breadth_pct,
            "regime": self.regime,
            "notes": self.notes,
        }


def classify_vix(vix: float | None) -> str:
    if vix is None:
        return "Unknown"
    if vix >= 20:
        return "High Volatility"
    if vix <= 12:
        return "Low Volatility"
    return "Normal Volatility"


def classify_regime(
    nifty_trend: str,
    banknifty_trend: str,
    vix: float | None,
    breadth_pct: float | None,
) -> MarketRegime:
    notes: list[str] = []
    vix_reg = classify_vix(vix)
    if nifty_trend == "Unknown" and banknifty_trend == "Unknown":
        regime = "Unknown"
        notes.append("Index trend unavailable")
    elif nifty_trend == "Bullish" and banknifty_trend in ("Bullish", "Mixed", "Unknown"):
        regime = "Bullish"
    elif nifty_trend == "Bearish" and banknifty_trend in ("Bearish", "Mixed", "Unknown"):
        regime = "Bearish"
    elif nifty_trend != banknifty_trend and nifty_trend != "Unknown" and banknifty_trend != "Unknown":
        regime = "Neutral"
        notes.append("NIFTY and BANKNIFTY disagree")
    else:
        regime = "Neutral"
    if vix_reg == "High Volatility":
        notes.append("Elevated India VIX — treat setups as higher-risk context")
        if regime in ("Bullish", "Bearish"):
            regime = "High Volatility"
    elif vix_reg == "Low Volatility":
        notes.append("Low India VIX — compression more common")
        if regime == "Neutral":
            regime = "Low Volatility"
    if breadth_pct is not None:
        if breadth_pct >= 65:
            notes.append(f"Advance breadth {breadth_pct:.0f}%")
        elif breadth_pct <= 35:
            notes.append(f"Decline breadth {(100 - breadth_pct):.0f}%")
    notes.append("Regime is contextual information, not a trading signal.")
    return MarketRegime(
        nifty_trend=nifty_trend,
        banknifty_trend=banknifty_trend,
        vix=vix,
        vix_regime=vix_reg,
        breadth_pct=breadth_pct,
        regime=regime,
        notes=notes,
    )
