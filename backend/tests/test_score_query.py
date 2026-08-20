from __future__ import annotations

import pytest
from app.engines.query import Predicate, ScannerQuery, default_query, matches
from app.engines.score import score_setup
from pydantic import ValidationError

WEIGHTS = {
    "ema_structure": 25,
    "ema_compression": 20,
    "volume": 20,
    "oi": 15,
    "mtf": 10,
    "regime": 5,
    "liquidity": 5,
}


def _score(**kwargs):
    base = dict(
        ema_alignment="Bullish",
        compression_pct=0.4,
        compression_max=1.0,
        rvol=1.9,
        rvol_min=1.25,
        oi_available=True,
        is_fno=True,
        oi_structure="Long Buildup",
        pcr=1.14,
        pcr_min=1.0,
        pcr_max=1.2,
        mtf_summary="Bullish",
        mtf_conflict=False,
        regime="Bullish",
        liquidity_class="Adequate",
        ema200_ready=True,
        price_vs_ema200="above",
        weights=WEIGHTS,
    )
    base.update(kwargs)
    return score_setup(**base)


def test_score_is_explainable_and_bounded():
    b = _score()
    assert 0 <= b.total <= 100
    assert b.components
    assert abs(sum(c["points"] for c in b.components) - b.total) < 0.2
    assert b.quality in {"Excellent", "Strong", "Developing", "Watch", "Weak", "Insufficient Data"}


def test_non_fno_not_penalised_for_missing_oi():
    fno = _score(is_fno=True, oi_available=True)
    cash = _score(is_fno=False, oi_available=False, oi_structure=None, pcr=None)
    # cash redistributes OI weight — can still reach a high score
    assert cash.total >= 70
    oi_comp = next(c for c in cash.components if c["key"] == "oi")
    assert oi_comp["points"] == 0
    assert "Non-F&O" in oi_comp["reason"]
    assert fno.total > 0


def test_insufficient_history_quality():
    b = _score(ema200_ready=False)
    assert b.quality == "Insufficient Data"
    assert b.insufficient


def test_query_rejects_unknown_field():
    with pytest.raises(ValidationError):
        Predicate(field="macd", op="gt", value=1)


def test_query_rejects_arbitrary_code_shape():
    with pytest.raises(ValidationError):
        ScannerQuery(timeframe="1Y")


def test_default_query_shape():
    q = default_query()
    assert q.universe == "NIFTY500"
    assert q.timeframe == "5m"
    assert q.apply_pcr is True


def test_matches_and_non_fno_pcr_skipped():
    q = default_query()
    row = {
        "is_fno": False,
        "ema": {"compression_pct": 0.5, "alignment": "Bullish", "price_vs_ema200": "above"},
        "volume": {"rvol": 1.8},
        "oi": {"pcr": None, "structure": "N/A — Non-F&O", "available": False},
        "liquidity": {"classification": "Adequate"},
        "mtf": {"summary": "Bullish", "conflict": False},
        "zones": {"nearby": [], "primary": None},
        "regime": {"regime": "Bullish"},
        "score": {"total": 80},
    }
    assert matches(row, q) is True


def test_matches_pcr_filter_on_fno():
    q = default_query()
    row = {
        "is_fno": True,
        "ema": {"compression_pct": 0.5, "alignment": "Bullish"},
        "volume": {"rvol": 1.8},
        "oi": {"pcr": 0.5, "structure": "Long Buildup", "available": True},
        "liquidity": {"classification": "Adequate"},
        "mtf": {"summary": "Bullish", "conflict": False},
        "zones": {},
        "regime": {},
        "score": {"total": 80},
    }
    assert matches(row, q) is False


def test_liquidity_filter_excludes_low():
    q = default_query()
    row = {
        "is_fno": False,
        "ema": {"compression_pct": 0.4},
        "volume": {"rvol": 2.0},
        "oi": {},
        "liquidity": {"classification": "Low"},
        "mtf": {"summary": "Bullish", "conflict": False},
        "zones": {},
        "regime": {},
        "score": {"total": 50},
    }
    assert matches(row, q) is False
