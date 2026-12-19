"""
Marsik's spaceship shop, now with more than one of it — and observable.

    /health    nothing            is the process alive
    /ready     THE CONFIGURATION  a hash of what this copy was started with
    /whoami    WHICH COPY         the hostname answering
    /version   WHICH BYTES        the digest this image was deployed as
    /visits    OUR state          a counter, in this environment's own database
    /cats      the shop           the catalogue, with this environment's greeting
    /metrics   OBSERVABILITY      Prometheus counters and latency histogram
    /boom      FAULT TEST         intentional 500 to verify error counting
"""
import hashlib
import json
import logging
import os
import socket
import time
import uuid
from pathlib import Path

import flask.cli
from flask import Flask, Response, g, jsonify, request
from prometheus_client import CONTENT_TYPE_LATEST, CollectorRegistry, Counter, Histogram, generate_latest
from werkzeug.exceptions import HTTPException

# Keep container stdout 100% JSON: silence Flask banner and Werkzeug plain-text logs.
flask.cli.show_server_banner = lambda *args, **kwargs: None
logging.getLogger("werkzeug").disabled = True

app = Flask(__name__)

# ── what the environment decides ─────────────────────────────────────────────
APP_ENV = os.environ.get("APP_ENV", "local")
LOG_LEVEL = os.environ.get("LOG_LEVEL", "info")
CAT_GREETING = os.environ.get("CAT_GREETING", "meow")
CATS_PER_PAGE = int(os.environ.get("CATS_PER_PAGE", "3"))

APP_SECRET = os.environ.get("APP_SECRET", "")
DATABASE_URL = os.environ.get("DATABASE_URL", "")

GIT_SHA = os.environ.get("GIT_SHA", "unknown")
IMAGE_DIGEST = os.environ.get("IMAGE_DIGEST", "unknown")

DB_RETRIES = int(os.environ.get("DB_RETRIES", "30"))
COUNTER_FILE = Path(os.environ.get("COUNTER_FILE", "/tmp/visits.txt"))

CATALOGUE = [
    {"sku": "cat-001", "name": "Marsik", "price": 42.0},
    {"sku": "cat-002", "name": "Sirko", "price": 37.5},
    {"sku": "cat-003", "name": "Barsik", "price": 55.0},
    {"sku": "cat-004", "name": "Murchyk", "price": 29.0},
    {"sku": "cat-005", "name": "Lapka", "price": 61.0},
]

# ── metrics (bounded labels only; request_id stays in JSON logs) ─────────────
# Buckets tuned for a fast Flask + local Postgres service (1ms to 500ms) rather
# than the library defaults (which stretch to 10s).
LATENCY_BUCKETS = (0.001, 0.0025, 0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5)

REGISTRY = CollectorRegistry()
REQUESTS = Counter(
    "app_requests_total",
    "HTTP requests served by route and status code.",
    labelnames=["route", "status"],
    registry=REGISTRY,
)
ERRORS = Counter(
    "app_errors_total",
    "HTTP 5xx errors served.",
    registry=REGISTRY,
)
LATENCY = Histogram(
    "app_request_seconds",
    "HTTP request duration in seconds.",
    buckets=LATENCY_BUCKETS,
    registry=REGISTRY,
)


def log_json(level, message, **fields):
    """Emit one JSON object per line on stdout."""
    record = {
        "ts": round(time.time(), 3),
        "level": level,
        "message": message,
        "env": APP_ENV,
        **fields,
    }
    print(json.dumps(record, separators=(",", ":")), flush=True)


def route_label():
    """Return a strictly bounded route template, never the raw request path."""
    if request.url_rule is not None:
        return request.url_rule.rule
    return "unmatched"


@app.before_request
def start_request():
    g.start = time.perf_counter()
    g.request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex
    log_json(
        "info",
        "request.start",
        request_id=g.request_id,
        method=request.method,
        route=route_label(),
        path=request.path,
    )


@app.after_request
def finish_request(response):
    rid = getattr(g, "request_id", None) or request.headers.get("X-Request-ID") or uuid.uuid4().hex
    response.headers["X-Request-ID"] = rid
    duration = time.perf_counter() - getattr(g, "start", time.perf_counter())
    route = route_label()

    if route != "/metrics":
        REQUESTS.labels(route=route, status=str(response.status_code)).inc()
        LATENCY.observe(duration)
        if response.status_code >= 500:
            ERRORS.inc()

    log_json(
        "error" if response.status_code >= 500 else "info",
        "request.done",
        request_id=rid,
        method=request.method,
        route=route,
        path=request.path,
        status=response.status_code,
        duration_ms=round(duration * 1000, 2),
    )
    return response


@app.errorhandler(Exception)
def handle_exception(exc):
    # Let 404/405/etc. remain HTTP client errors rather than turning them into 500s.
    if isinstance(exc, HTTPException):
        return exc
    rid = getattr(g, "request_id", None) or uuid.uuid4().hex
    log_json(
        "error",
        "request.error",
        request_id=rid,
        route=route_label(),
        error=str(exc)[:200],
    )
    return jsonify(error="internal server error", request_id=rid), 500


def fingerprint(value):
    if not value:
        return "unset"
    return hashlib.sha256(value.encode()).hexdigest()[:12]


def config_hash():
    material = {
        "log_level": LOG_LEVEL,
        "cat_greeting": CAT_GREETING,
        "cats_per_page": CATS_PER_PAGE,
        "app_secret": fingerprint(APP_SECRET),
        "database": fingerprint(DATABASE_URL),
    }
    blob = json.dumps(material, sort_keys=True, separators=(",", ":"))
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


# ── storage ──────────────────────────────────────────────────────────────────
def _db():
    import psycopg

    return psycopg.connect(DATABASE_URL, connect_timeout=3)


def init_db():
    for attempt in range(1, DB_RETRIES + 1):
        try:
            with _db() as conn:
                conn.execute(
                    "CREATE TABLE IF NOT EXISTS visits ("
                    "  id serial PRIMARY KEY, at timestamptz DEFAULT now())"
                )
            log_json("info", "db.ready", attempt=attempt)
            return True
        except Exception as exc:  # noqa: BLE001
            log_json("warning", "db.not_ready", attempt=attempt, max_attempts=DB_RETRIES, error=str(exc)[:200])
            time.sleep(1)
    log_json("error", "db.give_up")
    return False


def bump_db():
    with _db() as conn:
        conn.execute("INSERT INTO visits DEFAULT VALUES")
        return conn.execute("SELECT count(*) FROM visits").fetchone()[0]


def bump_file():
    COUNTER_FILE.parent.mkdir(parents=True, exist_ok=True)
    n = int(COUNTER_FILE.read_text().strip() or 0) if COUNTER_FILE.exists() else 0
    n += 1
    COUNTER_FILE.write_text(str(n))
    return n


# ── routes ───────────────────────────────────────────────────────────────────
@app.get("/health")
def health():
    return "ok\n"


@app.get("/metrics")
def metrics():
    return Response(generate_latest(REGISTRY), mimetype=CONTENT_TYPE_LATEST)


@app.get("/boom")
def boom():
    """Intentional 500 so error counting can be verified on demand."""
    raise RuntimeError("intentional 500 error")


@app.get("/ready")
def ready():
    body = {
        "env": APP_ENV,
        "config": config_hash(),
        "greeting": CAT_GREETING,
        "log_level": LOG_LEVEL,
        "cats_per_page": CATS_PER_PAGE,
        "secret": fingerprint(APP_SECRET),
        "database": fingerprint(DATABASE_URL),
        "store": "postgres" if DATABASE_URL else "file",
    }
    try:
        if DATABASE_URL:
            with _db() as conn:
                conn.execute("SELECT 1")
        return jsonify(ready=True, **body)
    except Exception as exc:  # noqa: BLE001
        return jsonify(ready=False, error=str(exc)[:200], **body), 503


@app.get("/whoami")
def whoami():
    return jsonify(
        host=socket.gethostname(),
        env=APP_ENV,
        instance=os.environ.get("INSTANCE_ID", socket.gethostname()),
        forwarded_for=request.headers.get("X-Forwarded-For"),
        request_id=g.request_id,
    )


@app.get("/version")
def version():
    return jsonify(sha=GIT_SHA, digest=IMAGE_DIGEST, env=APP_ENV)


@app.get("/visits")
def visits():
    try:
        n = bump_db() if DATABASE_URL else bump_file()
        return jsonify(visits=n, store="postgres" if DATABASE_URL else "file", env=APP_ENV)
    except Exception as exc:  # noqa: BLE001
        return jsonify(error=str(exc)[:200], store="postgres" if DATABASE_URL else "file"), 503


@app.get("/cats")
def cats():
    page = max(1, int(request.args.get("page", "1")))
    start = (page - 1) * CATS_PER_PAGE
    return jsonify(
        greeting=CAT_GREETING,
        env=APP_ENV,
        page=page,
        per_page=CATS_PER_PAGE,
        total=len(CATALOGUE),
        cats=CATALOGUE[start : start + CATS_PER_PAGE],
    )


if __name__ == "__main__":
    if DATABASE_URL:
        init_db()
    port = int(os.environ.get("PORT", "8080"))
    log_json(
        "info",
        "app.started",
        port=port,
        config=config_hash(),
        store="postgres" if DATABASE_URL else str(COUNTER_FILE),
    )
    app.run(host="0.0.0.0", port=port, threaded=True)
