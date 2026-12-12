output "url" {
  value = "http://${var.bind_ip}:${var.port}"
}

output "backends" {
  value = docker_container.web[*].name
}

output "db_password" {
  value     = random_password.db.result
  sensitive = true
}
