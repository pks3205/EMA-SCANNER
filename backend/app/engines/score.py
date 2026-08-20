"""Explainable 0–100 setup score. No AI, no fake probabilities.

Non-F&O instruments do NOT lose score because OI is unavailable —
the OI weight is redistributed across EMA structure and volume.
"""

from __future__ import annotations

from dataclasses import dataclass, field

QUALITY_BANDS = [
    (85, "Excellent"),
    (70, "Strong"),
    (55, "Developing"),
    (40, "Watch"),
    (20, "Weak"),
    (0, "Insufficient Data"),
]


def quality_from_score(score: float, insufficient: bool) -> str:
    if insufficient:
        return "Insufficient Data"
    for threshold, label in QUALITY_BANDS:
        if score >= threshold:
            return label
    return "Insufficient Data"


@dataclass
class ScoreBreakdown:
    total: float
    quality: str
    components: list[dict] = field(default_factory=list)
    insufficient: bool = False

    def as_dict(self) -> dict:
        return {
            "total": self.total,
            "quality": self.quality,
            "components": self.components,
            "insufficient": self.insufficient,
        }


def _clip(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return max(lo, min(hi, v))


def score_setup(
    *,
    ema_alignment: str,
    compression_pct: float | None,
    compression_max: float,
    rvol: float | None,
    rvol_min: float,
    oi_available: bool,
    is_fno: bool,
    oi_structure: str | None,
    pcr: float | None,
    pcr_min: float,
    pcr_max: float,
    mtf_summary: str,
    mtf_conflict: bool,
    regime: str,
    liquidity_class: str,
    ema200_ready: bool,
    price_vs_ema200: str,
    weights: dict[str, float],
) -> ScoreBreakdown:
    insufficient = (not ema200_ready) or compression_pct is None
    w = dict(weights)
    components: list[dict] = []

    # Redistribute OI weight for non-F&O so they are not penalised.
    oi_w = w.get("oi", 0.0)
    if not is_fno:
        w["ema_structure"] = w.get("ema_structure", 0) + oi_w * 0.6
        w["volume"] = w.get("volume", 0) + oi_w * 0.4
        w["oi"] = 0.0

    # --- EMA structure ---
    if ema_alignment == "Bullish":
        struct = 1.0 if price_vs_ema200 == "above" else 0.8
        reason = "Bullish EMA stack"
        if price_vs_ema200 == "above":
            reason += "; price above EMA200"
    elif ema_alignment == "Bearish":
        struct = 1.0 if price_vs_ema200 == "below" else 0.8
        reason = "Bearish EMA stack"
        if price_vs_ema200 == "below":
            reason += "; price below EMA200"
    else:
        struct = 0.35
        reason = "Mixed EMA structure"
    components.append(
        {
            "key": "ema_structure",
            "label": "EMA structure",
            "weight": w["ema_structure"],
            "factor": struct,
            "points": round(w["ema_structure"] * struct, 1),
            "reason": reason,
        }
    )

    # --- Compression (tighter = higher, but only if we have a number) ---
    if compression_pct is None:
        comp_f = 0.0
        comp_reason = "Compression unavailable"
    elif compression_pct <= 0.5:
        comp_f = 1.0
        comp_reason = f"Extreme compression {compression_pct:.2f}%"
    elif compression_pct <= compression_max:
        # linear 1.0 at 0.5 → 0.7 at compression_max
        span = max(compression_max - 0.5, 1e-6)
        comp_f = 1.0 - 0.3 * ((compression_pct - 0.5) / span)
        comp_reason = f"Tight compression {compression_pct:.2f}%"
    elif compression_pct <= compression_max * 2:
        comp_f = 0.35
        comp_reason = f"Moderate compression {compression_pct:.2f}%"
    else:
        comp_f = 0.1
        comp_reason = f"Wide EMAs {compression_pct:.2f}%"
    components.append(
        {
            "key": "ema_compression",
            "label": "EMA compression",
            "weight": w["ema_compression"],
            "factor": comp_f,
            "points": round(w["ema_compression"] * comp_f, 1),
            "reason": comp_reason,
        }
    )

    # --- Volume ---
    if rvol is None:
        vol_f = 0.2
        vol_reason = "RVOL unavailable"
    elif rvol >= rvol_min * 1.6:
        vol_f = 1.0
        vol_reason = f"High RVOL {rvol:.2f}x"
    elif rvol >= rvol_min:
        vol_f = 0.75 + 0.25 * _clip((rvol - rvol_min) / max(rvol_min * 0.6, 1e-6))
        vol_reason = f"Elevated RVOL {rvol:.2f}x"
    elif rvol >= 0.9:
        vol_f = 0.4
        vol_reason = f"Normal RVOL {rvol:.2f}x"
    else:
        vol_f = 0.15
        vol_reason = f"Low RVOL {rvol:.2f}x"
    components.append(
        {
            "key": "volume",
            "label": "Volume",
            "weight": w["volume"],
            "factor": vol_f,
            "points": round(w["volume"] * vol_f, 1),
            "reason": vol_reason,
        }
    )

    # --- OI (F&O only) ---
    if w["oi"] > 0:
        if not oi_available:
            oi_f = 0.25
            oi_reason = "F&O OI not available this scan"
        else:
            struct_bonus = {
                "Long Buildup": 1.0,
                "Short Buildup": 1.0,
                "Short Covering": 0.7,
                "Long Unwinding": 0.7,
            }.get(oi_structure or "", 0.4)
            pcr_bonus = 0.0
            if pcr is not None and pcr_min <= pcr <= pcr_max:
                pcr_bonus = 0.25
            oi_f = _clip(struct_bonus * 0.8 + pcr_bonus)
            oi_reason = f"OI structure {oi_structure or 'n/a'}"
            if pcr is not None:
                oi_reason += f"; PCR {pcr:.2f}"
        components.append(
            {
                "key": "oi",
                "label": "OI / PCR",
                "weight": w["oi"],
                "factor": oi_f,
                "points": round(w["oi"] * oi_f, 1),
                "reason": oi_reason,
            }
        )
    else:
        components.append(
            {
                "key": "oi",
                "label": "OI / PCR",
                "weight": 0,
                "factor": 0,
                "points": 0,
                "reason": "N/A — Non-F&O (weight redistributed)",
            }
        )

    # --- MTF ---
    if mtf_conflict:
        mtf_f = 0.25
        mtf_reason = "Higher-timeframe conflict"
    elif mtf_summary in ("Bullish", "Bearish"):
        mtf_f = 1.0
        mtf_reason = f"MTF {mtf_summary}"
    elif mtf_summary in ("Lean Bullish", "Lean Bearish"):
        mtf_f = 0.65
        mtf_reason = f"MTF {mtf_summary}"
    elif mtf_summary == "Unknown":
        mtf_f = 0.3
        mtf_reason = "MTF incomplete"
    else:
        mtf_f = 0.4
        mtf_reason = f"MTF {mtf_summary}"
    components.append(
        {
            "key": "mtf",
            "label": "MTF",
            "weight": w["mtf"],
            "factor": mtf_f,
            "points": round(w["mtf"] * mtf_f, 1),
            "reason": mtf_reason,
        }
    )

    # --- Regime ---
    if regime in ("Bullish", "Bearish"):
        # Align regime with EMA alignment when they agree
        if (regime == "Bullish" and ema_alignment == "Bullish") or (
            regime == "Bearish" and ema_alignment == "Bearish"
        ):
            reg_f = 1.0
            reg_reason = f"Regime {regime} agrees with EMA alignment"
        elif regime != "Unknown" and ema_alignment in ("Bullish", "Bearish") and regime != ema_alignment:
            reg_f = 0.35
            reg_reason = f"Regime {regime} disagrees with EMA alignment"
        else:
            reg_f = 0.6
            reg_reason = f"Regime {regime}"
    elif regime in ("High Volatility",):
        reg_f = 0.4
        reg_reason = "High volatility regime"
    elif regime in ("Low Volatility", "Neutral"):
        reg_f = 0.55
        reg_reason = f"Regime {regime}"
    else:
        reg_f = 0.3
        reg_reason = "Regime unknown"
    components.append(
        {
            "key": "regime",
            "label": "Market regime",
            "weight": w["regime"],
            "factor": reg_f,
            "points": round(w["regime"] * reg_f, 1),
            "reason": reg_reason,
        }
    )

    # --- Liquidity ---
    liq_map = {"Adequate": 1.0, "Moderate": 0.55, "Low": 0.15, "Unknown": 0.25}
    liq_f = liq_map.get(liquidity_class, 0.25)
    components.append(
        {
            "key": "liquidity",
            "label": "Liquidity",
            "weight": w["liquidity"],
            "factor": liq_f,
            "points": round(w["liquidity"] * liq_f, 1),
            "reason": f"Liquidity {liquidity_class}",
        }
    )

    total = round(sum(c["points"] for c in components), 1)
    total = float(max(0.0, min(100.0, total)))
    quality = quality_from_score(total, insufficient)
    return ScoreBreakdown(total=total, quality=quality, components=components, insufficient=insufficient)
