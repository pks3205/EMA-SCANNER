from __future__ import annotations

from app.engines.oi import analyze_oi, non_fno_snapshot, oi_structure, pcr


def test_pcr():
    assert abs(pcr(120, 100) - 1.2) < 1e-9
    assert pcr(10, 0) is None
    assert pcr(None, 10) is None


def test_oi_structure_classifications():
    assert oi_structure(1.0, 2.0) == "Long Buildup"
    assert oi_structure(-1.0, 2.0) == "Short Buildup"
    assert oi_structure(1.0, -2.0) == "Short Covering"
    assert oi_structure(-1.0, -2.0) == "Long Unwinding"
    assert oi_structure(0.01, 0.01) == "Neutral/Unclear"
    assert oi_structure(None, 1.0) == "Neutral/Unclear"


def test_non_fno_not_rejected_marker():
    snap = non_fno_snapshot()
    assert snap.is_fno is False
    assert snap.pcr is None
    assert snap.na_reason == "N/A — Non-F&O"
    assert snap.structure == "N/A — Non-F&O"


def test_fno_with_data():
    snap = analyze_oi(
        is_fno=True,
        call_oi=1000,
        put_oi=1100,
        call_oi_change=50,
        put_oi_change=80,
        price_change_pct=0.8,
    )
    assert snap.available
    assert snap.pcr is not None
    assert abs(snap.pcr - 1.1) < 1e-9
    assert snap.structure == "Long Buildup"


def test_missing_oi_not_fabricated():
    snap = analyze_oi(is_fno=True)
    assert snap.available is False
    assert snap.pcr is None
    assert snap.na_reason == "OI unavailable"
