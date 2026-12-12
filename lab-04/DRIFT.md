# Drift

- **Plan (exit 2):** `# docker_container.proxy will be created` / `Plan: 1 to add, 0 to change, 0 to destroy.` (after stopping `catshop-proxy` behind Terraform's back in run `49017104998`).
- **Apply:** `Apply complete! Resources: 1 added, 0 changed, 0 destroyed.` — recreated the stopped container and restored `200 ok`.
- **Why Terraform knew:** Before planning, Terraform refreshed every resource ID stored in the remote state against the live Docker API over `DOCKER_HOST`, saw that only that container differed from the config, and proposed recreating just that one resource.
