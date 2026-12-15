variable "docker_host" {
  type = string
}

variable "image" {
  type = string
}

variable "edge_network" {
  type    = string
  default = "lab05-edge"
}

variable "db_password" {
  type      = string
  sensitive = true
}

variable "app_secret" {
  type      = string
  sensitive = true
}

variable "cat_greeting" {
  type = string
}
