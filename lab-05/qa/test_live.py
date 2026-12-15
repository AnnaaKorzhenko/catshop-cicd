import os
import requests
import urllib3.util.connection as urllib3_cn

# actions runners on github are IPv4 only, xskip IPv6 AAAA records 
urllib3_cn.HAS_IPV6 = False

BASE = os.environ["QA_BASE_URL"].rstrip("/")
EXPECTED_DIGEST = os.environ.get("EXPECTED_DIGEST", "")


def test_health():
    r = requests.get(f"{BASE}/health", timeout=15)
    assert r.status_code == 200
    assert r.text.strip() == "ok"


def test_ready_on_postgres():
    r = requests.get(f"{BASE}/ready", timeout=15)
    assert r.status_code == 200
    body = r.json()
    assert body["ready"] is True
    assert body["store"] == "postgres"
    assert body["secret"] != "unset"
    assert body["database"] != "unset"


def test_whoami_balances_across_two_copies():
    hosts = {requests.get(f"{BASE}/whoami", timeout=15).json()["host"] for _ in range(8)}
    assert len(hosts) >= 2


def test_version_matches_promoted_digest():
    r = requests.get(f"{BASE}/version", timeout=15)
    assert r.status_code == 200
    if EXPECTED_DIGEST:
        assert r.json()["digest"] == EXPECTED_DIGEST


def test_visits_counts_up_and_cats_answers():
    v1 = requests.get(f"{BASE}/visits", timeout=15).json()["visits"]
    v2 = requests.get(f"{BASE}/visits", timeout=15).json()["visits"]
    assert v2 == v1 + 1

    cats = requests.get(f"{BASE}/cats", timeout=15)
    assert cats.status_code == 200
    assert len(cats.json()["cats"]) >= 1
