import os
import requests

BASE = os.environ.get("QA_BASE_URL", "http://localhost:8080")
PARTNER = os.environ.get("QA_PROFILE", "") == "partner"


def test_ready_uses_postgres_store():
    r = requests.get(f"{BASE}/ready", timeout=5)
    assert r.status_code == 200
    body = r.json()
    assert body["ready"] is True
    assert body["store"] == "postgres"


def test_visits_reports_postgres_store():
    r1 = requests.get(f"{BASE}/visits", timeout=5)
    r2 = requests.get(f"{BASE}/visits", timeout=5)
    assert r1.status_code == 200
    assert r2.status_code == 200
    b1, b2 = r1.json(), r2.json()
    assert b1["store"] == "postgres"
    assert b2["store"] == "postgres"
    assert b2["visits"] == b1["visits"] + 1


def test_post_visits_is_rejected_with_405():
    r = requests.post(f"{BASE}/visits", json={"visits": 999}, timeout=5)
    assert r.status_code == 405


def test_price_contract_matches_profile():
    r = requests.get(f"{BASE}/price/MK-II", timeout=10)
    body = r.json()
    assert body["sku"] == "MK-II"
    assert "source" in body
    if PARTNER:
        assert r.status_code == 200
        assert body["price"] == "1234.56"
        assert body["currency"] == "UAH"
    else:
        assert r.status_code == 502
        assert "error" in body
        assert "detail" in body
