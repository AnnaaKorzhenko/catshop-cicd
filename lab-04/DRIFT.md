# Drift

- **Plan (exit code 2):** 
`# docker_container.proxy will be created` / `Plan: 1 to add, 0 to change, 0 to destroy.` 
- **Apply:** 
 `Apply complete! Resources: 1 added, 0 changed, 0 destroyed.` 
- **Why Terraform knew:** 
Terraform refreshed every resource ID stored in the remote state against the live Docker API over `DOCKER_HOST`; it  saw that only that container was diff from the config and proposed to recreat just that one resource
