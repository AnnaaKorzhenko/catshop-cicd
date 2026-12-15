# Concurrency

- **Cancelled run:** https://github.com/AnnaaKorzhenko/catshop-cicd/actions/runs/46978089095
- **Superseding run:** https://github.com/AnnaaKorzhenko/catshop-cicd/actions/runs/46978215335
- **What was cancelled:** `ci-lab-03` (`build / build`) in group `ci-lab-03-refs/heads/lab-03` after 49s when a second push arrived on `lab-03`.
- **Why it was safe:** It was an outdated commit on branch `lab-03` (not `main`), already replaced by the new push, and did not deploy to production.
