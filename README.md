# catshop-cicd

CI/CD, Infrastructure as Code, and observability pipeline for Catshop (`AnnaaKorzhenko/catshop-cicd`).

## Structure

- `lab-01/` — multi-stage non-root Dockerfile, Compose + Postgres volume, WireMock stub, isolated networks
- `lab-02/` — pytest suite and test -> build -> publish workflow to GHCR
- `lab-03/` — reusable workflows (`_build-and-test.yml`, `_qa.yml`), composite action, Buildx/pip caches
- `lab-04/` — Terraform Docker stack with remote locked HTTP state and drift check
- `lab-05/` — app (`app/`), shared Terraform module (`modules/stack`), three isolated states (`edge`, `envs/integration`, `envs/prod`), live QA (`qa/test_live.py`), `PROMOTION.md`
- `lab-06/` — PromQL queries (`QUERIES.md`), alert rules (`alerts.yml`), and local VictoriaMetrics + Grafana stack (`obs/`)

## Pipeline (`.github/workflows/lab-05.yml`)

1. Builds `lab-05/app` once to GHCR and resolves one immutable `@sha256:` digest (`resolve`); manual rollback skips `build` and reuses an existing digest.
2. Applies `edge` (nginx on `127.0.0.1`, blocking public `/metrics` via `$http_x_forwarded_for`), then `integration` + live `_qa.yml` tests.
3. Gates `prod` behind a required reviewer and `main`-only rule, deploying the same digest to `prod` with its own Postgres, secrets, and config.
4. App exposes Prometheus `/metrics` (bounded labels) and JSON stdout logs with `X-Request-ID`; per-copy `/metrics/0` and `/metrics/1` are scraped over loopback by VictoriaMetrics (`https://grizik.tech/obs/vmui/`).

## Secrets & state

No `.env` or static credentials are committed. Per-run OIDC tokens mint SSH certs and HTTP state auth; `DB_PASSWORD`, `APP_SECRET`, and `CAT_GREETING` live in GitHub Environments (`integration`, `prod`); Terraform uses three remote locked HTTP states (`lab-05-edge`, `lab-05-integration`, `lab-05-prod`).

## Run locally

```bash
docker build -t catshop:local lab-05/app && docker run --rm -p 8000:8080 catshop:local
cd lab-06/obs && docker compose up
```
