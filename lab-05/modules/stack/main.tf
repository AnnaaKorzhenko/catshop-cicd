terraform {
  required_providers {
    docker = {
      source  = "kreuzwerker/docker"
      version = "~> 3.0"
    }
  }
}

locals {
  db_name      = "catshop-${var.env}-db"
  database_url = "postgresql://catshop:${var.db_password}@${local.db_name}:5432/catshop"
  config_json = jsonencode({
    app_secret    = var.app_secret != "" ? substr(sha256(var.app_secret), 0, 12) : "unset"
    cat_greeting  = var.cat_greeting
    cats_per_page = var.cats_per_page
    database      = substr(sha256(local.database_url), 0, 12)
    log_level     = var.log_level
  })
  config_fingerprint = substr(sha256(local.config_json), 0, 16)
}

resource "docker_network" "private" {
  name = "catshop-${var.env}-net"
}

resource "docker_volume" "db_data" {
  name = "catshop-${var.env}-db-data"
}

resource "docker_image" "postgres" {
  name         = "postgres:16-alpine"
  keep_locally = true
}

resource "docker_image" "nginx" {
  name         = "nginx:1.27-alpine"
  keep_locally = true
}

resource "docker_image" "app" {
  name         = var.image
  keep_locally = true
}

resource "docker_container" "db" {
  name    = local.db_name
  image   = docker_image.postgres.image_id
  restart = "unless-stopped"

  networks_advanced {
    name = docker_network.private.name
  }

  volumes {
    volume_name    = docker_volume.db_data.name
    container_path = "/var/lib/postgresql/data"
  }

  env = [
    "POSTGRES_DB=catshop",
    "POSTGRES_USER=catshop",
    "POSTGRES_PASSWORD=${var.db_password}",
  ]

  healthcheck {
    test     = ["CMD-SHELL", "pg_isready -U catshop -d catshop"]
    interval = "3s"
    timeout  = "3s"
    retries  = 20
  }
}

resource "docker_container" "app" {
  count = var.replicas

  name     = "catshop-${var.env}-app-${count.index}"
  hostname = "catshop-${var.env}-app-${count.index}"
  image    = docker_image.app.image_id
  restart  = "unless-stopped"

  networks_advanced {
    name = docker_network.private.name
  }

  env = [
    "APP_ENV=${var.env}",
    "LOG_LEVEL=${var.log_level}",
    "CAT_GREETING=${var.cat_greeting}",
    "CATS_PER_PAGE=${var.cats_per_page}",
    "APP_SECRET=${var.app_secret}",
    "DATABASE_URL=${local.database_url}",
    "IMAGE_DIGEST=${var.image}",
    "INSTANCE_ID=catshop-${var.env}-app-${count.index}",
  ]

  healthcheck {
    test     = ["CMD", "python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8080/health')"]
    interval = "5s"
    timeout  = "3s"
    retries  = 10
  }

  depends_on = [docker_container.db]
}

resource "docker_container" "proxy" {
  name    = "catshop-${var.env}-proxy"
  image   = docker_image.nginx.image_id
  restart = "unless-stopped"

  networks_advanced {
    name = docker_network.private.name
  }

  networks_advanced {
    name = var.edge_network
  }

  upload {
    file = "/etc/nginx/conf.d/default.conf"
    content = templatefile("${path.module}/nginx.conf.tftpl", {
      backends = docker_container.app[*].name
    })
  }
}
