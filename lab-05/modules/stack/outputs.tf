output "backends" {
  value = docker_container.app[*].name
}

output "config_fingerprint" {
  value = nonsensitive(local.config_fingerprint)
}
