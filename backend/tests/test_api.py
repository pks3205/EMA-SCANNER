from __future__ import annotations

import os

import pytest

os.environ.setdefault("DATA_PROVIDER", "mock")
os.environ.setdefault("APP_ENV", "test")


@pytest.fixture(scope="module")
def client():
    from app.main import app
    from fastapi.testclient import TestClient

    with TestClient(app) as c:
        yield c


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"


def test_status_and_top5(client):
    r = client.get("/api/v1/status")
    assert r.status_code == 200
    body = r.json()
    assert "autoscan" in body
    assert "indicators" in body
    top = client.get("/api/v1/scanner/top")
    assert top.status_code == 200
    payload = top.json()
    assert "top" in payload
    assert len(payload["top"]) <= 5
    if payload["top"]:
        row = payload["top"][0]
        assert "symbol" in row
        assert "score" in row
        assert "why" in row


def test_symbol_detail_non_fno_marker(client):
    # BIOCON is non-F&O in the mock universe
    r = client.get("/api/v1/symbols/BIOCON")
    assert r.status_code == 200
    body = r.json()
    assert body["is_fno"] is False
    assert body["oi"]["na_reason"] == "N/A — Non-F&O"
    assert "BUY" not in (body.get("quality") or "")


def test_query_validation_rejects_unknown_field(client):
    r = client.post(
        "/api/v1/scanner/run",
        json={"query": {"universe": "NIFTY50", "timeframe": "5m", "predicates": [{"field": "macd", "op": "gt", "value": 1}]}},
    )
    assert r.status_code in {422, 400}


def test_universes(client):
    r = client.get("/api/v1/universes")
    assert r.status_code == 200
    ids = [i["id"] for i in r.json()["items"]]
    assert "NIFTY500" in ids


def test_broker_status_never_leaks_secrets(client):
    r = client.get("/api/v1/broker")
    assert r.status_code == 200
    body = r.json()
    blob = r.text.lower()
    for banned in ("api_key", "totp_secret", "jwt", "feed_token", "password"):
        assert banned not in body
        assert banned not in blob
    assert "pin" not in body
    assert "connected" in body
    assert "mode" in body


def test_broker_connect_requires_fields(client):
    r = client.post("/api/v1/broker/connect", json={})
    assert r.status_code == 422


def test_broker_connect_test_env_does_not_call_angel(client):
    r = client.post(
        "/api/v1/broker/connect",
        json={
            "api_key": "demo-key-xxxx",
            "client_code": "A12345",
            "pin": "4321",
            "totp_secret": "JBSWY3DPEHPK3PXP",
        },
    )
    assert r.status_code == 200
    body = r.json()
    assert body["ok"] is False
    assert "Test environment" in body["message"]
    blob = r.text
    assert "4321" not in blob
    assert "JBSWY3DPEHPK3PXP" not in blob
    assert "demo-key-xxxx" not in blob


def test_access_endpoints(client):
    r = client.get("/api/v1/access")
    assert r.status_code == 200
    body = r.json()
    assert "laptop" in body
    assert "android" in body
