resource "google_artifact_registry_repository" "images" {
  repository_id = "healthoyster-${var.env}"
  project       = var.project_id
  location      = var.region
  format        = "DOCKER"
  description   = "Healthoyster container images (${var.env})"
}

variable "project_id" { type = string }
variable "region" { type = string }
variable "env" { type = string }

output "registry_url" {
  value = "${var.region}-docker.pkg.dev/${var.project_id}/${google_artifact_registry_repository.images.repository_id}"
}
