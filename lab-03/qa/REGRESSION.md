# Regression

- **Incident:** `DATABASE_URL` was missing in compose, so `app.py` fell back to `/data/visits.txt`. `/ready` still returned `200`, so the smoke tests passed while visit counts were lost on restart.
- **Test case:** `test_ready_uses_postgres_store` (and `test_visits_reports_postgres_store`) in `lab-03/qa/test_scenarios.py` checks that `store == "postgres"`.
