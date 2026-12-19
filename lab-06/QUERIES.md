# Lab 6 PromQL Queries

Platform: `https://grizik.tech/obs/vmui/` (`student="AnnaaKorzhenko"`)

## 1. Error rate by environment

```promql
sum by (env) (rate(app_errors_total{student="AnnaaKorzhenko"}[5m]))
```

Answer:
- `integration`: `0.00333` req/s (after intentional `/boom` 500s; `/does-not-exist` 404s did not increment it)
- `prod`: `0` req/s

## 2. p95 request latency by environment

```promql
histogram_quantile(0.95,
  sum by (le, env) (rate(app_request_seconds_bucket{student="AnnaaKorzhenko"}[5m])))
```

Answer:
- `integration`: `0.0236` s (`23.6 ms`)
- `prod`: `0.0237` s (`23.7 ms`)

## 3. Request rate by environment (where integration and prod differ)

```promql
sum by (env) (rate(app_requests_total{student="AnnaaKorzhenko"}[5m]))
```

Answer:
- `integration`: `0.0133` req/s (higher because integration receives live QA checks, 404/500 fault tests, and deploy probes)
- `prod`: `0.0067` req/s
