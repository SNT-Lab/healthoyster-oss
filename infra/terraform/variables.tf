variable "project_id" {
  description = "GCP project ID"
  type        = string
  default     = "healthoyster"
}

variable "region" {
  description = "GCP region for all resources"
  type        = string
  default     = "us-central1"
}

variable "env" {
  description = "Environment name (dev, staging, prod)"
  type        = string
  default     = "prod"
}

variable "jwt_secret" {
  description = "JWT signing secret"
  type        = string
  sensitive   = true
}

variable "google_client_id" {
  description = "Google OAuth client ID"
  type        = string
  sensitive   = true
}

variable "google_client_secret" {
  description = "Google OAuth client secret"
  type        = string
  sensitive   = true
}

variable "nextauth_secret" {
  description = "NextAuth.js session encryption secret"
  type        = string
  sensitive   = true
}

variable "mcp_api_keys" {
  description = "Comma-separated MCP API keys"
  type        = string
  default     = ""
  sensitive   = true
}

variable "openai_api_key" {
  description = "OpenAI API key for LLM routing"
  type        = string
  default     = ""
  sensitive   = true
}

variable "gemini_api_key" {
  description = "Google Gemini API key"
  type        = string
  default     = ""
  sensitive   = true
}

variable "nextauth_url" {
  description = "Public URL for NextAuth — set to your domain after mapping (e.g. https://healthoyster.healthagents.cloud)"
  type        = string
  default     = ""
}

variable "bootstrap_images" {
  description = "Use placeholder image for initial apply before CI/CD has pushed real images. Set to false after first deployment."
  type        = bool
  default     = false
}
