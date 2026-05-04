output "api_url" {
  description = "URL of the API Gateway Cloud Run service"
  value       = module.cloudrun.api_url
}

output "ui_url" {
  description = "URL of the UI Cloud Run service"
  value       = module.cloudrun.ui_url
}

output "registry_url" {
  description = "URL of the Artifact Registry"
  value       = module.registry.registry_url
}

output "database_instance" {
  description = "Cloud SQL instance connection name"
  value       = module.database.instance_connection_name
}
