from __future__ import annotations

from app.services.broker import lan_urls, mask_tail


def test_mask_tail():
    assert mask_tail("") == ""
    assert mask_tail("ab") == "••"
    assert mask_tail("ABCDEFGH", 4) == "••••EFGH"


def test_lan_urls_shape():
    data = lan_urls()
    assert "laptop" in data
    assert "android" in data
    assert any("localhost" in u for u in data["laptop"])
