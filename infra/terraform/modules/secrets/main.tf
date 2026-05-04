locals {
  secrets = {
    database-url            = var.database_url
    compliance-database-url = var.compliance_database_url
    redis-url               = var.redis_url
    jwt-secret              = var.jwt_secret
    google-client-id        = var.google_client_id
    google-client-secret    = var.google_client_secret
    nextauth-secret         = var.nextauth_secret
    mcp-api-keys            = var.mcp_api_keys
    openai-api-key          = var.openai_api_key
    gemini-api-key          = var.gemini_api_key
  }

  # Terraform cannot use sensitive values as for_each keys.
  # Required secrets always have values; optional ones get versions only when set.
  required_version_keys = toset([
    "database-url",
    "compliance-database-url",
    "redis-url",
    "jwt-secret",
    "nextauth-secret",
    "mcp-api-keys",
  ])
}

resource "google_secret_manager_secret" "secrets" {
  for_each  = local.secrets
  secret_id = "healthoyster-${var.env}-${each.key}"
  project   = var.project_id

  replication {
    auto {}
  }
}

resource "google_secret_manager_secret_version" "versions" {
  for_each    = local.required_version_keys
  secret      = google_secret_manager_secret.secrets[each.key].id
  secret_data = local.secrets[each.key]
}

variable "project_id" { type = string }
variable "region" { type = string }
variable "env" { type = string }

variable "database_url" {
  type      = string
  sensitive = true
}

variable "compliance_database_url" {
  type      = string
  sensitive = true
}

variable "redis_url" {
  type      = string
  sensitive = true
}

variable "jwt_secret" {
  type      = string
  sensitive = true
}

variable "google_client_id" {
  type      = string
  sensitive = true
}

variable "google_client_secret" {
  type      = string
  sensitive = true
}

variable "nextauth_secret" {
  type      = string
  sensitive = true
}

variable "mcp_api_keys" {
  type      = string
  sensitive = true
}

variable "openai_api_key" {
  type      = string
  sensitive = true
}

variable "gemini_api_key" {
  type      = string
  sensitive = true
}

output "secret_ids" {
  value = { for k, v in google_secret_manager_secret.secrets : k => v.id }
}
