"""Factual 'Why this stock?' explanations. No predictions."""

from __future__ import annotations


def explain_setup(row: dict) -> dict:
    facts: list[str] = []
    warnings: list[str] = list(row.get("warnings") or [])

    ema = row.get("ema") or {}
    vol = row.get("volume") or {}
    oi = row.get("oi") or {}
    mtf = row.get("mtf") or {}
    zones = row.get("zones") or {}
    liq = row.get("liquidity") or {}
    score = row.get("score") or {}

    if ema.get("compression_pct") is not None:
        facts.append(
            f"EMA compression = {ema['compression_pct']:.2f}% ({ema.get('compression_bucket', '')})"
        )
    facts.append(f"EMA alignment = {ema.get('alignment', 'Unknown')}")
    if ema.get("price_vs_ema200") in ("above", "below"):
        facts.append(f"Price {ema['price_vs_ema200']} EMA200")
    if ema.get("crossover") and ema["crossover"] != "none":
        facts.append(f"Recent EMA 5/20 {ema['crossover'].replace('_', ' ')}")

    if vol.get("rvol") is not None:
        facts.append(f"RVOL = {vol['rvol']:.2f}x ({vol.get('bucket', '')})")

    if not row.get("is_fno"):
        facts.append("OI = N/A — Non-F&O")
        facts.append("PCR = N/A — Non-F&O")
    else:
        if oi.get("pcr") is not None:
            facts.append(f"PCR = {oi['pcr']:.2f}")
        else:
            facts.append("PCR = N/A")
        facts.append(f"OI structure = {oi.get('structure', 'Neutral/Unclear')} (classification, not a prediction)")
        if oi.get("stale"):
            warnings.append("Stale OI")

    frames = mtf.get("frames") or {}
    if frames:
        parts = [f"{k}={v}" for k, v in frames.items()]
        facts.append("MTF: " + ", ".join(parts))
        facts.append(f"MTF summary = {mtf.get('summary')}")
    if mtf.get("conflict"):
        warnings.append("Higher timeframe conflict")
    if mtf.get("missing"):
        warnings.append("Missing timeframe: " + ", ".join(mtf["missing"]))

    nearby = zones.get("nearby") or []
    if nearby:
        warnings.append("Nearby zone: " + ", ".join(nearby))

    if liq.get("warnings"):
        warnings.extend(liq["warnings"])

    if row.get("stale_ohlc"):
        warnings.append("Stale OHLC")
    if not ema.get("ema200_ready"):
        warnings.append("Insufficient history for EMA200")

    # de-dupe warnings
    uniq_w: list[str] = []
    for w in warnings:
        if w and w not in uniq_w:
            uniq_w.append(w)

    headline = f"{row.get('symbol')} — {score.get('quality', 'Watch')} ({score.get('total', 0):.0f}/100)"
    return {
        "headline": headline,
        "facts": facts,
        "warnings": uniq_w,
        "components": score.get("components") or [],
        "disclaimer": (
            "This is a rule-based setup classification from EMA, volume and OI/PCR structure. "
            "It is not a buy/sell recommendation and does not imply a win rate or future return."
        ),
    }
