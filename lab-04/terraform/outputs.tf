output "url" {
  value = var.public_url != "" ? trimsuffix(var.public_url, "/") : "http://${var.bind_ip}:${var.port}"
}

output "backends" {
  value = docker_container.web[*].name
}

output "db_password" {
  value     = random_password.db.result
  sensitive = true
}
