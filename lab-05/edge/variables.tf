variable "docker_host" {
  type = string
}

variable "port" {
  type    = number
  default = 8080
}

variable "bind_ip" {
  type    = string
  default = "127.0.0.1"
}

variable "edge_network" {
  type    = string
  default = "lab05-edge"
}

variable "envs" {
  type    = list(string)
  default = ["integration", "prod"]
}
