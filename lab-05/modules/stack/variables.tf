variable "env" {
  type = string
}

variable "image" {
  type = string
}

variable "edge_network" {
  type    = string
  default = "lab05-edge"
}

variable "replicas" {
  type    = number
  default = 2

  validation {
    condition     = var.replicas >= 2
    error_message = "Each environment must run at least two app copies."
  }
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

variable "log_level" {
  type    = string
  default = "info"
}

variable "cats_per_page" {
  type    = number
  default = 3
}
