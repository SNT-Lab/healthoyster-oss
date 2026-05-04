terraform {
  required_version = ">= 1.5"

  required_providers {
    google = {
      source  = "hashicorp/google"
      version = "~> 5.0"
    }
    google-beta = {
      source  = "hashicorp/google-beta"
      version = "~> 5.0"
    }
  }

  backend "gcs" {
    bucket = "healthoyster-terraform-state"
    prefix = "terraform/state"
  }
}

provider "google" {
  project = var.project_id
  region  = var.region
}

provider "google-beta" {
  project = var.project_id
  region  = var.region
}

module "network" {
  source     = "./modules/network"
  project_id = var.project_id
  region     = var.region
  env        = var.env
}

module "secrets" {
  source     = "./modules/secrets"
  project_id = var.project_id
  region     = var.region
  env        = var.env

  database_url            = module.database.connection_url
  compliance_database_url = module.database.compliance_connection_url
  redis_url               = module.redis.connection_url
  jwt_secret              = var.jwt_secret
  google_client_id        = var.google_client_id
  google_client_secret    = var.google_client_secret
  nextauth_secret         = var.nextauth_secret
  mcp_api_keys            = var.mcp_api_keys
  openai_api_key          = var.openai_api_key
  gemini_api_key          = var.gemini_api_key
}

module "registry" {
  source     = "./modules/registry"
  project_id = var.project_id
  region     = var.region
  env        = var.env
}

module "database" {
  source     = "./modules/database"
  project_id = var.project_id
  region     = var.region
  env        = var.env
  network_id = module.network.vpc_id
}

module "redis" {
  source     = "./modules/redis"
  project_id = var.project_id
  region     = var.region
  env        = var.env
  network_id = module.network.vpc_id
}

module "cloudrun" {
  source     = "./modules/cloudrun"
  project_id = var.project_id
  region     = var.region
  env        = var.env

  vpc_connector_id     = module.network.vpc_connector_id
  registry_url         = module.registry.registry_url
  secret_ids           = module.secrets.secret_ids
  nextauth_url         = var.nextauth_url
  google_client_id     = var.google_client_id
  google_client_secret = var.google_client_secret
  bootstrap_images     = var.bootstrap_images

  depends_on = [
    module.database,
    module.redis,
    module.secrets,
    module.registry,
  ]
}

module "monitoring" {
  source     = "./modules/monitoring"
  project_id = var.project_id
  env        = var.env

  api_service_name          = module.cloudrun.api_service_name
  agent_runner_service_name = module.cloudrun.agent_runner_service_name
  compliance_service_name   = module.cloudrun.compliance_service_name
  ui_service_name           = module.cloudrun.ui_service_name
}
