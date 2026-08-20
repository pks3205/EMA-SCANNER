"""Structured scanner query. NEVER executes user-supplied Python."""

from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator, model_validator

ALLOWED_FIELDS = {
    "ema_compression",
    "ema_alignment",
    "ema_slope5",
    "ema_slope20",
    "price_vs_ema200",
    "rvol",
    "pcr",
    "oi_change_pct",
    "oi_structure",
    "sector",
    "industry",
    "universe",
    "timeframe",
    "price_zone",
    "liquidity",
    "mtf",
    "market_regime",
    "is_fno",
    "score",
    "symbol",
}

ALLOWED_OPS = {"lt", "lte", "gt", "gte", "eq", "neq", "between", "in", "not_in"}
ALLOWED_ALIGN = {"Bullish", "Bearish", "Mixed"}
ALLOWED_STRUCTURE = {
    "Long Buildup",
    "Short Buildup",
    "Short Covering",
    "Long Unwinding",
    "Neutral/Unclear",
    "N/A — Non-F&O",
}


class Predicate(BaseModel):
    field: str
    op: Literal["lt", "lte", "gt", "gte", "eq", "neq", "between", "in", "not_in"]
    value: Any = None
    value_to: Any = None

    @field_validator("field")
    @classmethod
    def _field_ok(cls, v: str) -> str:
        if v not in ALLOWED_FIELDS:
            raise ValueError(f"Unsupported field '{v}'. Allowed: {sorted(ALLOWED_FIELDS)}")
        return v

    @field_validator("op")
    @classmethod
    def _op_ok(cls, v: str) -> str:
        if v not in ALLOWED_OPS:
            raise ValueError(f"Unsupported operator '{v}'")
        return v

    @model_validator(mode="after")
    def _between(self) -> "Predicate":
        if self.op == "between" and self.value_to is None:
            raise ValueError("between requires value and value_to")
        return self


class ScannerQuery(BaseModel):
    universe: str = "NIFTY500"
    timeframe: str = "5m"
    combinator: Literal["AND", "OR"] = "AND"
    predicates: list[Predicate] = Field(default_factory=list)
    groups: list["ScannerQuery"] = Field(default_factory=list)
    include_non_fno: bool = True
    mtf_confirmation: bool = True
    liquidity_filter: bool = True
    apply_pcr: bool = True  # AUTO: only when OI available
    pcr_min: float | None = 1.0
    pcr_max: float | None = 1.2
    name: str | None = None

    @field_validator("timeframe")
    @classmethod
    def _tf(cls, v: str) -> str:
        allowed = {"1m", "3m", "5m", "15m", "30m", "1H", "4H", "1D", "1W"}
        if v not in allowed:
            raise ValueError(f"Unsupported timeframe '{v}'")
        return v

    @field_validator("universe")
    @classmethod
    def _uni(cls, v: str) -> str:
        return v.upper().replace(" ", "")


ScannerQuery.model_rebuild()


def default_query() -> ScannerQuery:
    """Default auto-scan: NIFTY 500 / 5m / compression <= 1% / RVOL >= 1.25 / PCR 1.0–1.2 AUTO."""
    return ScannerQuery(
        universe="NIFTY500",
        timeframe="5m",
        combinator="AND",
        include_non_fno=True,
        mtf_confirmation=True,
        liquidity_filter=True,
        apply_pcr=True,
        pcr_min=1.0,
        pcr_max=1.2,
        name="Default Auto Scan",
        predicates=[
            Predicate(field="ema_compression", op="lte", value=1.0),
            Predicate(field="rvol", op="gte", value=1.25),
        ],
    )


PRESETS: dict[str, ScannerQuery] = {
    "Bullish Compression": ScannerQuery(
        name="Bullish Compression",
        universe="NIFTY500",
        timeframe="5m",
        predicates=[
            Predicate(field="ema_compression", op="lte", value=1.0),
            Predicate(field="ema_alignment", op="eq", value="Bullish"),
            Predicate(field="rvol", op="gte", value=1.25),
        ],
    ),
    "Bearish Compression": ScannerQuery(
        name="Bearish Compression",
        universe="NIFTY500",
        timeframe="5m",
        predicates=[
            Predicate(field="ema_compression", op="lte", value=1.0),
            Predicate(field="ema_alignment", op="eq", value="Bearish"),
            Predicate(field="rvol", op="gte", value=1.25),
        ],
    ),
    "Breakout Watch": ScannerQuery(
        name="Breakout Watch",
        universe="NIFTY500",
        timeframe="5m",
        predicates=[
            Predicate(field="ema_compression", op="lte", value=1.5),
            Predicate(field="rvol", op="gte", value=1.5),
            Predicate(field="price_zone", op="in", value=["Day High", "Previous Day High", "52-week High"]),
        ],
    ),
    "Long Buildup": ScannerQuery(
        name="Long Buildup",
        universe="NIFTY500",
        timeframe="5m",
        include_non_fno=False,
        predicates=[
            Predicate(field="ema_alignment", op="eq", value="Bullish"),
            Predicate(field="oi_structure", op="eq", value="Long Buildup"),
            Predicate(field="is_fno", op="eq", value=True),
        ],
    ),
    "Short Buildup": ScannerQuery(
        name="Short Buildup",
        universe="NIFTY500",
        timeframe="5m",
        include_non_fno=False,
        predicates=[
            Predicate(field="ema_alignment", op="eq", value="Bearish"),
            Predicate(field="oi_structure", op="eq", value="Short Buildup"),
            Predicate(field="is_fno", op="eq", value=True),
        ],
    ),
    "Short Covering": ScannerQuery(
        name="Short Covering",
        universe="NIFTY500",
        timeframe="5m",
        include_non_fno=False,
        predicates=[
            Predicate(field="oi_structure", op="eq", value="Short Covering"),
            Predicate(field="is_fno", op="eq", value=True),
        ],
    ),
    "Long Unwinding": ScannerQuery(
        name="Long Unwinding",
        universe="NIFTY500",
        timeframe="5m",
        include_non_fno=False,
        predicates=[
            Predicate(field="oi_structure", op="eq", value="Long Unwinding"),
            Predicate(field="is_fno", op="eq", value=True),
        ],
    ),
}


def _extract(row: dict, field: str) -> Any:
    ema = row.get("ema") or {}
    vol = row.get("volume") or {}
    oi = row.get("oi") or {}
    mapping = {
        "ema_compression": ema.get("compression_pct"),
        "ema_alignment": ema.get("alignment"),
        "ema_slope5": ema.get("slope5"),
        "ema_slope20": ema.get("slope20"),
        "price_vs_ema200": ema.get("price_vs_ema200"),
        "rvol": vol.get("rvol"),
        "pcr": oi.get("pcr"),
        "oi_change_pct": oi.get("oi_change_pct"),
        "oi_structure": oi.get("structure"),
        "sector": row.get("sector"),
        "industry": row.get("industry"),
        "universe": row.get("universes"),
        "timeframe": row.get("timeframe"),
        "price_zone": (row.get("zones") or {}).get("nearby")
        or [(row.get("zones") or {}).get("primary")],
        "liquidity": (row.get("liquidity") or {}).get("classification"),
        "mtf": (row.get("mtf") or {}).get("summary"),
        "market_regime": (row.get("regime") or {}).get("regime"),
        "is_fno": row.get("is_fno"),
        "score": (row.get("score") or {}).get("total"),
        "symbol": row.get("symbol"),
    }
    return mapping.get(field)


def _match_pred(row: dict, p: Predicate) -> bool:
    left = _extract(row, p.field)
    op = p.op
    right = p.value
    if op == "between":
        if left is None:
            return False
        try:
            return float(right) <= float(left) <= float(p.value_to)
        except (TypeError, ValueError):
            return False
    if op in ("in", "not_in"):
        seq = right if isinstance(right, list) else [right]
        if isinstance(left, list):
            hit = any(x in seq for x in left if x is not None)
        else:
            hit = left in seq
        return hit if op == "in" else not hit
    if left is None:
        # PCR/OI predicates are skipped (treated as pass) for non-F&O so they are not rejected.
        if p.field in {"pcr", "oi_change_pct", "oi_structure"} and not row.get("is_fno"):
            return True
        return False
    if op == "eq":
        return left == right or str(left).lower() == str(right).lower()
    if op == "neq":
        return left != right
    try:
        lv, rv = float(left), float(right)
    except (TypeError, ValueError):
        return False
    if op == "lt":
        return lv < rv
    if op == "lte":
        return lv <= rv
    if op == "gt":
        return lv > rv
    if op == "gte":
        return lv >= rv
    return False


def matches(row: dict, query: ScannerQuery) -> bool:
    """Evaluate a structured query against a fully computed scanner row."""
    if query.liquidity_filter:
        liq = (row.get("liquidity") or {}).get("classification")
        if liq == "Low":
            return False
    if not query.include_non_fno and not row.get("is_fno"):
        return False
    # AUTO PCR: apply only when OI/PCR is actually available
    if query.apply_pcr and row.get("is_fno") and (row.get("oi") or {}).get("pcr") is not None:
        pcr = row["oi"]["pcr"]
        if query.pcr_min is not None and pcr < query.pcr_min:
            return False
        if query.pcr_max is not None and pcr > query.pcr_max:
            return False
    if query.mtf_confirmation:
        summary = (row.get("mtf") or {}).get("summary")
        align = (row.get("ema") or {}).get("alignment")
        if summary in ("Conflict",) and align in ("Bullish", "Bearish"):
            return False

    results = [_match_pred(row, p) for p in query.predicates]
    results += [matches(row, g) for g in query.groups]
    if not results:
        return True
    if query.combinator == "AND":
        return all(results)
    return any(results)
