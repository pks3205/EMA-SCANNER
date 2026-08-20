"""Multi-timeframe summary. Never invent missing timeframes."""

from __future__ import annotations

from dataclasses import dataclass, field

MTF_TFS = ("5m", "15m", "30m", "1H", "4H", "1D")


@dataclass
class MTFSnapshot:
    frames: dict[str, str]
    summary: str
    aligned_bullish: bool
    aligned_bearish: bool
    conflict: bool
    missing: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "frames": self.frames,
            "summary": self.summary,
            "aligned_bullish": self.aligned_bullish,
            "aligned_bearish": self.aligned_bearish,
            "conflict": self.conflict,
            "missing": self.missing,
        }


def summarize_mtf(frames: dict[str, str | None]) -> MTFSnapshot:
    """frames maps timeframe -> Bullish|Bearish|Mixed|None (None = unavailable)."""
    present: dict[str, str] = {}
    missing: list[str] = []
    for tf in MTF_TFS:
        v = frames.get(tf)
        if v in (None, "", "Unknown", "Insufficient"):
            missing.append(tf)
        else:
            present[tf] = v
    vals = list(present.values())
    bull = sum(1 for v in vals if v == "Bullish")
    bear = sum(1 for v in vals if v == "Bearish")
    mixed = sum(1 for v in vals if v == "Mixed")
    aligned_bull = bull >= 3 and bear == 0
    aligned_bear = bear >= 3 and bull == 0
    conflict = bull > 0 and bear > 0
    if not vals:
        summary = "Unknown"
    elif aligned_bull:
        summary = "Bullish"
    elif aligned_bear:
        summary = "Bearish"
    elif conflict:
        summary = "Conflict"
    elif mixed >= bull and mixed >= bear:
        summary = "Mixed"
    elif bull > bear:
        summary = "Lean Bullish"
    elif bear > bull:
        summary = "Lean Bearish"
    else:
        summary = "Mixed"
    return MTFSnapshot(
        frames=present,
        summary=summary,
        aligned_bullish=aligned_bull,
        aligned_bearish=aligned_bear,
        conflict=conflict,
        missing=missing,
    )
