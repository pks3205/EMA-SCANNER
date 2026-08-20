"""Open-interest / PCR / OI-structure engine. F&O only. Never fabricate missing OI."""

from __future__ import annotations

from dataclasses import dataclass


def pcr(put_oi: float | None, call_oi: float | None) -> float | None:
    if put_oi is None or call_oi is None:
        return None
    if call_oi <= 0:
        return None
    return float(put_oi / call_oi)


def oi_structure(price_change_pct: float | None, oi_change_pct: float | None, *, eps: float = 0.05) -> str:
    """
    Long Buildup:    Price ↑ + OI ↑
    Short Buildup:   Price ↓ + OI ↑
    Short Covering:  Price ↑ + OI ↓
    Long Unwinding:  Price ↓ + OI ↓
    Neutral/Unclear otherwise.

    These are market-structure classifications, not predictions.
    """
    if price_change_pct is None or oi_change_pct is None:
        return "Neutral/Unclear"
    px_up = price_change_pct > eps
    px_dn = price_change_pct < -eps
    oi_up = oi_change_pct > eps
    oi_dn = oi_change_pct < -eps
    if px_up and oi_up:
        return "Long Buildup"
    if px_dn and oi_up:
        return "Short Buildup"
    if px_up and oi_dn:
        return "Short Covering"
    if px_dn and oi_dn:
        return "Long Unwinding"
    return "Neutral/Unclear"


@dataclass
class OISnapshot:
    is_fno: bool
    available: bool
    call_oi: float | None
    put_oi: float | None
    total_oi: float | None
    call_oi_change: float | None
    put_oi_change: float | None
    oi_change: float | None
    oi_change_pct: float | None
    pcr: float | None
    structure: str
    expiry: str | None
    underlying_price: float | None
    stale: bool
    na_reason: str | None

    def as_dict(self) -> dict:
        return {
            "is_fno": self.is_fno,
            "available": self.available,
            "call_oi": self.call_oi,
            "put_oi": self.put_oi,
            "total_oi": self.total_oi,
            "call_oi_change": self.call_oi_change,
            "put_oi_change": self.put_oi_change,
            "oi_change": self.oi_change,
            "oi_change_pct": self.oi_change_pct,
            "pcr": self.pcr,
            "structure": self.structure,
            "expiry": self.expiry,
            "underlying_price": self.underlying_price,
            "stale": self.stale,
            "na_reason": self.na_reason,
        }


def non_fno_snapshot() -> OISnapshot:
    return OISnapshot(
        is_fno=False,
        available=False,
        call_oi=None,
        put_oi=None,
        total_oi=None,
        call_oi_change=None,
        put_oi_change=None,
        oi_change=None,
        oi_change_pct=None,
        pcr=None,
        structure="N/A — Non-F&O",
        expiry=None,
        underlying_price=None,
        stale=False,
        na_reason="N/A — Non-F&O",
    )


def analyze_oi(
    *,
    is_fno: bool,
    call_oi: float | None = None,
    put_oi: float | None = None,
    call_oi_change: float | None = None,
    put_oi_change: float | None = None,
    price_change_pct: float | None = None,
    expiry: str | None = None,
    underlying_price: float | None = None,
    stale: bool = False,
) -> OISnapshot:
    if not is_fno:
        return non_fno_snapshot()
    if call_oi is None and put_oi is None:
        return OISnapshot(
            is_fno=True,
            available=False,
            call_oi=None,
            put_oi=None,
            total_oi=None,
            call_oi_change=None,
            put_oi_change=None,
            oi_change=None,
            oi_change_pct=None,
            pcr=None,
            structure="Neutral/Unclear",
            expiry=expiry,
            underlying_price=underlying_price,
            stale=stale,
            na_reason="OI unavailable",
        )
    total = (call_oi or 0) + (put_oi or 0)
    chg = None
    if call_oi_change is not None or put_oi_change is not None:
        chg = (call_oi_change or 0) + (put_oi_change or 0)
    chg_pct = None
    if chg is not None and total:
        prev = total - chg
        if prev:
            chg_pct = chg / abs(prev) * 100.0
    return OISnapshot(
        is_fno=True,
        available=True,
        call_oi=call_oi,
        put_oi=put_oi,
        total_oi=total if total else None,
        call_oi_change=call_oi_change,
        put_oi_change=put_oi_change,
        oi_change=chg,
        oi_change_pct=chg_pct,
        pcr=pcr(put_oi, call_oi),
        structure=oi_structure(price_change_pct, chg_pct),
        expiry=expiry,
        underlying_price=underlying_price,
        stale=stale,
        na_reason=None,
    )
