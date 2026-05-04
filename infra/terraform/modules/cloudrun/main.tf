locals {
  image_prefix      = var.registry_url
  # Placeholder used on first Terraform apply before real images are pushed by CI/CD.
  # GitHub Actions deploy step overwrites this with the actual image.
  bootstrap_image   = "us-docker.pkg.dev/cloudrun/container/hello"
  use_bootstrap     = var.bootstrap_images
}

# --- Service Account ---

resource "google_service_account" "api" {
  account_id   = "healthoyster-${var.env}-api"
  display_name = "Healthoyster API (${var.env})"
  project      = var.project_id
}

resource "google_service_account" "agent_runner" {
  account_id   = "ho-${var.env}-agent-runner"
  display_name = "Healthoyster Agent Runner (${var.env})"
  project      = var.project_id
}

resource "google_service_account" "compliance" {
  account_id   = "ho-${var.env}-compliance"
  display_name = "Healthoyster Compliance Agent (${var.env})"
  project      = var.project_id
}

resource "google_service_account" "ui" {
  account_id   = "healthoyster-${var.env}-ui"
  display_name = "Healthoyster UI (${var.env})"
  project      = var.project_id
}

# Grant secret access to service accounts
resource "google_secret_manager_secret_iam_member" "api_secrets" {
  for_each  = var.secret_ids
  secret_id = each.value
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.api.email}"
  project   = var.project_id
}

resource "google_secret_manager_secret_iam_member" "compliance_secrets" {
  for_each  = { for k, v in var.secret_ids : k => v if contains(["compliance-database-url", "jwt-secret"], k) }
  secret_id = each.value
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.compliance.email}"
  project   = var.project_id
}

resource "google_secret_manager_secret_iam_member" "ui_secrets" {
  for_each  = { for k, v in var.secret_ids : k => v if contains(["nextauth-secret", "google-client-id", "google-client-secret"], k) }
  secret_id = each.value
  role      = "roles/secretmanager.secretAccessor"
  member    = "serviceAccount:${google_service_account.ui.email}"
  project   = var.project_id
}

# --- Cloud Run Services ---

resource "google_cloud_run_v2_service" "api" {
  name     = "healthoyster-${var.env}-api"
  location = var.region
  project  = var.project_id

  template {
    service_account = google_service_account.api.email

    scaling {
      min_instance_count = var.env == "prod" ? 1 : 0
      max_instance_count = var.env == "prod" ? 10 : 2
    }

    containers {
      image = local.use_bootstrap ? local.bootstrap_image : "${local.image_prefix}/api:latest"

      ports {
        container_port = 8000
      }

      resources {
        limits = {
          cpu    = var.env == "prod" ? "2" : "1"
          memory = var.env == "prod" ? "1Gi" : "512Mi"
        }
      }

      startup_probe {
        http_get {
          path = "/api/v1/health"
          port = 8000
        }
        initial_delay_seconds = 5
        period_seconds        = 5
        failure_threshold     = 10
      }

      liveness_probe {
        http_get {
          path = "/api/v1/health"
          port = 8000
        }
        period_seconds = 30
      }

      env {
        name  = "ENVIRONMENT"
        value = "production"
      }
      env {
        name = "DATABASE_URL"
        value_source {
          secret_key_ref {
            secret  = var.secret_ids["database-url"]
            version = "latest"
          }
        }
      }
      env {
        name = "REDIS_URL"
        value_source {
          secret_key_ref {
            secret  = var.secret_ids["redis-url"]
            version = "latest"
          }
        }
      }
      env {
        name = "JWT_SECRET"
        value_source {
          secret_key_ref {
            secret  = var.secret_ids["jwt-secret"]
            version = "latest"
          }
        }
      }
      env {
        name  = "AGENT_RUNNER_BASE_URL"
        value = "https://healthoyster-${var.env}-agent-runner-${data.google_project.project.number}.${var.region}.run.app"
      }
      env {
        name  = "COMPLIANCE_AGENT_BASE_URL"
        value = "https://healthoyster-${var.env}-compliance-${data.google_project.project.number}.${var.region}.run.app"
      }
    }

    vpc_access {
      connector = var.vpc_connector_id
      egress    = "PRIVATE_RANGES_ONLY"
    }
  }
}

resource "google_cloud_run_v2_service" "agent_runner" {
  name     = "healthoyster-${var.env}-agent-runner"
  location = var.region
  project  = var.project_id

  template {
    service_account = google_service_account.agent_runner.email

    execution_environment = "EXECUTION_ENVIRONMENT_GEN2"

    scaling {
      min_instance_count = 0
      max_instance_count = var.env == "prod" ? 5 : 1
    }

    containers {
      image = local.use_bootstrap ? local.bootstrap_image : "${local.image_prefix}/agent-runner:latest"

      ports {
        container_port = 8001
      }

      resources {
        limits = {
          cpu    = var.env == "prod" ? "2" : "1"
          memory = var.env == "prod" ? "1Gi" : "512Mi"
        }
      }

      startup_probe {
        http_get {
          path = "/health"
          port = 8001
        }
        initial_delay_seconds = 10
        period_seconds        = 5
        failure_threshold     = 15
      }

      env {
        name  = "ENVIRONMENT"
        value = "production"
      }
      env {
        name  = "REGISTRY_API_URL"
        value = "https://healthoyster-${var.env}-api-${data.google_project.project.number}.${var.region}.run.app/api/v1/registry"
      }
    }

    vpc_access {
      connector = var.vpc_connector_id
      egress    = "PRIVATE_RANGES_ONLY"
    }
  }
}

resource "google_cloud_run_v2_service" "compliance" {
  name     = "healthoyster-${var.env}-compliance"
  location = var.region
  project  = var.project_id

  template {
    service_account = google_service_account.compliance.email

    execution_environment = "EXECUTION_ENVIRONMENT_GEN2"

    scaling {
      min_instance_count = var.env == "prod" ? 1 : 0
      max_instance_count = var.env == "prod" ? 5 : 1
    }

    containers {
      image = local.use_bootstrap ? local.bootstrap_image : "${local.image_prefix}/compliance:latest"

      ports {
        container_port = 8002
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
      }

      startup_probe {
        http_get {
          path = "/health"
          port = 8002
        }
        initial_delay_seconds = 5
        period_seconds        = 5
        failure_threshold     = 10
      }

      env {
        name  = "ENVIRONMENT"
        value = "production"
      }
      env {
        name = "DATABASE_URL"
        value_source {
          secret_key_ref {
            secret  = var.secret_ids["compliance-database-url"]
            version = "latest"
          }
        }
      }
    }

    vpc_access {
      connector = var.vpc_connector_id
      egress    = "PRIVATE_RANGES_ONLY"
    }
  }
}

resource "google_cloud_run_v2_service" "ui" {
  name     = "healthoyster-${var.env}-ui"
  location = var.region
  project  = var.project_id

  template {
    service_account = google_service_account.ui.email

    scaling {
      min_instance_count = var.env == "prod" ? 1 : 0
      max_instance_count = var.env == "prod" ? 5 : 2
    }

    containers {
      image = local.use_bootstrap ? local.bootstrap_image : "${local.image_prefix}/ui:latest"

      ports {
        container_port = 3000
      }

      resources {
        limits = {
          cpu    = "1"
          memory = "512Mi"
        }
      }

      startup_probe {
        http_get {
          path = "/"
          port = 3000
        }
        initial_delay_seconds = 5
        period_seconds        = 5
        failure_threshold     = 10
      }

      env {
        name  = "NEXT_PUBLIC_API_URL"
        value = "https://healthoyster-${var.env}-api-${data.google_project.project.number}.${var.region}.run.app"
      }
      env {
        name  = "API_URL"
        value = "https://healthoyster-${var.env}-api-${data.google_project.project.number}.${var.region}.run.app"
      }
      env {
        name  = "NEXTAUTH_URL"
        value = var.nextauth_url
      }
      env {
        name = "NEXTAUTH_SECRET"
        value_source {
          secret_key_ref {
            secret  = var.secret_ids["nextauth-secret"]
            version = "latest"
          }
        }
      }
      env {
        name = "AUTH_SECRET"
        value_source {
          secret_key_ref {
            secret  = var.secret_ids["nextauth-secret"]
            version = "latest"
          }
        }
      }
      env {
        name  = "DEV_LOGIN"
        value = "true"
      }
      env {
        name  = "GOOGLE_CLIENT_ID"
        value = var.google_client_id
      }
      env {
        name  = "GOOGLE_CLIENT_SECRET"
        value = var.google_client_secret
      }
    }
  }
}

# Allow unauthenticated access to UI and API (they have their own auth)
resource "google_cloud_run_v2_service_iam_member" "api_public" {
  name     = google_cloud_run_v2_service.api.name
  location = var.region
  project  = var.project_id
  role     = "roles/run.invoker"
  member   = "domain:hudsonhealthgroup.com"
}

resource "google_cloud_run_v2_service_iam_member" "ui_public" {
  name     = google_cloud_run_v2_service.ui.name
  location = var.region
  project  = var.project_id
  role     = "roles/run.invoker"
  member   = "domain:hudsonhealthgroup.com"
}

# Internal-only access for agent-runner and compliance
resource "google_cloud_run_v2_service_iam_member" "agent_runner_api" {
  name     = google_cloud_run_v2_service.agent_runner.name
  location = var.region
  project  = var.project_id
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.api.email}"
}

resource "google_cloud_run_v2_service_iam_member" "compliance_api" {
  name     = google_cloud_run_v2_service.compliance.name
  location = var.region
  project  = var.project_id
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.api.email}"
}

resource "google_cloud_run_v2_service_iam_member" "compliance_agent_runner" {
  name     = google_cloud_run_v2_service.compliance.name
  location = var.region
  project  = var.project_id
  role     = "roles/run.invoker"
  member   = "serviceAccount:${google_service_account.agent_runner.email}"
}

# --- Data Sources ---

data "google_project" "project" {
  project_id = var.project_id
}

# --- Variables ---

variable "project_id" { type = string }
variable "region" { type = string }
variable "env" { type = string }
variable "vpc_connector_id" { type = string }
variable "registry_url" { type = string }
variable "secret_ids" { type = map(string) }
variable "nextauth_url" {
  description = "Public URL for NextAuth (e.g. https://healthoyster.healthagents.cloud)"
  type        = string
  default     = ""
}

variable "google_client_id" {
  type    = string
  default = ""
}

variable "google_client_secret" {
  type    = string
  default = ""
}

variable "bootstrap_images" {
  description = "Use placeholder image for initial Terraform apply (before CI/CD pushes real images)"
  type        = bool
  default     = false
}

# --- Outputs ---

output "api_url" {
  value = google_cloud_run_v2_service.api.uri
}

output "ui_url" {
  value = google_cloud_run_v2_service.ui.uri
}

output "api_service_name" {
  value = google_cloud_run_v2_service.api.name
}

output "agent_runner_service_name" {
  value = google_cloud_run_v2_service.agent_runner.name
}

output "compliance_service_name" {
  value = google_cloud_run_v2_service.compliance.name
}

output "ui_service_name" {
  value = google_cloud_run_v2_service.ui.name
}
