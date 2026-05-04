resource "google_redis_instance" "cache" {
  name               = "healthoyster-${var.env}-redis"
  project            = var.project_id
  region             = var.region
  tier               = var.env == "prod" ? "STANDARD_HA" : "BASIC"
  memory_size_gb     = var.env == "prod" ? 2 : 1
  authorized_network = var.network_id
  redis_version      = "REDIS_7_0"

  redis_configs = {
    maxmemory-policy = "allkeys-lru"
  }

  auth_enabled            = true
  transit_encryption_mode = "SERVER_AUTHENTICATION"
}

variable "project_id" { type = string }
variable "region" { type = string }
variable "env" { type = string }
variable "network_id" { type = string }

output "connection_url" {
  value     = "redis://:${google_redis_instance.cache.auth_string}@${google_redis_instance.cache.host}:${google_redis_instance.cache.port}"
  sensitive = true
}

output "host" {
  value = google_redis_instance.cache.host
}

output "port" {
  value = google_redis_instance.cache.port
}
