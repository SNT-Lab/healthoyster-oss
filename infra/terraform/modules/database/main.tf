resource "google_sql_database_instance" "postgres" {
  name                = "healthoyster-${var.env}-db"
  project             = var.project_id
  region              = var.region
  database_version    = "POSTGRES_16"
  deletion_protection = var.env == "prod"

  settings {
    tier              = var.env == "prod" ? "db-custom-2-7680" : "db-f1-micro"
    availability_type = var.env == "prod" ? "REGIONAL" : "ZONAL"

    ip_configuration {
      ipv4_enabled    = false
      private_network = var.network_id
    }

    backup_configuration {
      enabled                        = true
      point_in_time_recovery_enabled = var.env == "prod"
      start_time                     = "03:00"
      transaction_log_retention_days = 7
    }

    database_flags {
      name  = "log_min_duration_statement"
      value = "1000"
    }

    maintenance_window {
      day  = 7
      hour = 4
    }
  }
}

resource "google_sql_database" "healthoyster" {
  name     = "healthoyster"
  instance = google_sql_database_instance.postgres.name
  project  = var.project_id
}

resource "random_password" "db_password" {
  length  = 32
  special = false
}

resource "google_sql_user" "app" {
  name     = "healthoyster"
  instance = google_sql_database_instance.postgres.name
  project  = var.project_id
  password = random_password.db_password.result
}

resource "random_password" "compliance_password" {
  length  = 32
  special = false
}

resource "google_sql_user" "compliance" {
  name     = "compliance"
  instance = google_sql_database_instance.postgres.name
  project  = var.project_id
  password = random_password.compliance_password.result
}

variable "project_id" { type = string }
variable "region" { type = string }
variable "env" { type = string }
variable "network_id" { type = string }

output "instance_connection_name" {
  value = google_sql_database_instance.postgres.connection_name
}

output "connection_url" {
  value     = "postgresql+asyncpg://${google_sql_user.app.name}:${random_password.db_password.result}@/${google_sql_database.healthoyster.name}?host=/cloudsql/${google_sql_database_instance.postgres.connection_name}"
  sensitive = true
}

output "compliance_connection_url" {
  value     = "postgresql+asyncpg://${google_sql_user.compliance.name}:${random_password.compliance_password.result}@/${google_sql_database.healthoyster.name}?host=/cloudsql/${google_sql_database_instance.postgres.connection_name}"
  sensitive = true
}
