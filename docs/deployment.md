# HealthOyster — Deployment Guide

This guide covers two paths:

1. **Local setup** — get running on your laptop in under 5 minutes (Docker only)
2. **Google Cloud** — production deployment with full HIPAA-eligible infrastructure

---

## Part 1 — Local Setup

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) running
- Git

### Steps

```bash
git clone https://github.com/SNT-Lab/healthoyster-oss.git
cd healthoyster-oss
bash start.sh
```

Open http://localhost:3000 — log in with `admin` / `admin`.

**Change the admin password immediately:** Settings → Admin Credentials.

### Optional: add AI routing

The platform works without any AI API key (agents run in demo mode). To enable LLM-based task routing, add your key to `.env`:

```bash
cp .env.example .env
# Add one of:
# ANTHROPIC_API_KEY=sk-ant-...
# OPENAI_API_KEY=sk-...
# GEMINI_API_KEY=AIza...

# Then restart:
docker compose down && bash start.sh
```

### Optional: Google OAuth (local)

1. Create a Google OAuth client at console.cloud.google.com → APIs & Services → Credentials
2. Set Authorized redirect URI to `http://localhost:3000/api/auth/callback/google`
3. Add to `.env`:
   ```
   GOOGLE_CLIENT_ID=...
   GOOGLE_CLIENT_SECRET=...
   ```
4. Restart: `docker compose restart ui`

Once OAuth is configured, use **Settings → Allowed Emails** in the UI to restrict which Google accounts can log in.

---

## Part 2 — Google Cloud Production Deployment

### Prerequisites

- Google Cloud account with billing enabled
- Signed GCP Business Associate Agreement (BAA) -- **required before processing any PHI**
- `gcloud` CLI installed and authenticated
- Terraform >= 1.5 installed
- Docker installed locally for building images

## Architecture Overview

```
Google Cloud Platform
├── Cloud Run (gVisor sandboxed containers)
│   ├── API Gateway (port 8000)
│   ├── Agent Runner (port 8001, internal only)
│   ├── Compliance Agent (port 8002, internal only)
│   └── UI - Next.js (port 3000)
├── Cloud SQL PostgreSQL 16 (HIPAA-eligible)
├── Memorystore Redis 7.0 (HIPAA-eligible)
├── Secret Manager (HIPAA-eligible)
├── Artifact Registry (container images)
├── VPC with private connectivity
└── Cloud Logging + Monitoring
```

Only the API Gateway and UI are publicly accessible. Agent Runner and Compliance Agent are internal-only, invocable only by the API Gateway's service account.

## Step 1: GCP Project Setup

```bash
# Create project (or use existing)
gcloud projects create healthoyster-prod --name="HealthOyster"
gcloud config set project healthoyster-prod

# Enable required APIs
gcloud services enable \
  run.googleapis.com \
  sqladmin.googleapis.com \
  redis.googleapis.com \
  secretmanager.googleapis.com \
  artifactregistry.googleapis.com \
  vpcaccess.googleapis.com \
  servicenetworking.googleapis.com \
  compute.googleapis.com \
  monitoring.googleapis.com \
  logging.googleapis.com \
  iam.googleapis.com
```

## Step 2: Sign the BAA

Before processing any PHI, you must sign Google's Business Associate Agreement:

1. Go to **Settings > Legal > HIPAA Business Associate Agreement** in the GCP Console
2. Review and sign the BAA
3. This covers Cloud Run, Cloud SQL, Memorystore, Secret Manager, and Cloud Logging

## Step 3: Create Terraform State Bucket

```bash
gsutil mb -p healthoyster-prod -l us-central1 gs://healthoyster-terraform-state
gsutil versioning set on gs://healthoyster-terraform-state
```

## Step 4: Configure Terraform Variables

Create `infra/terraform/environments/prod/terraform.tfvars`:

```hcl
project_id           = "healthoyster-prod"
region               = "us-central1"
env                  = "prod"
jwt_secret           = "generate-a-strong-random-secret"
google_client_id     = "your-oauth-client-id"
google_client_secret = "your-oauth-client-secret"
nextauth_secret      = "generate-another-random-secret"
mcp_api_keys         = "key1,key2"
openai_api_key       = "sk-..."
gemini_api_key       = "AIza..."
```

**Important:** Never commit this file. It contains secrets.

## Step 5: Deploy Infrastructure

```bash
cd infra/terraform

# Initialize
terraform init

# Plan
terraform plan -var-file=environments/prod/terraform.tfvars

# Apply
terraform apply -var-file=environments/prod/terraform.tfvars
```

This creates:
- VPC with private subnets
- Cloud SQL PostgreSQL 16 instance
- Memorystore Redis 7.0 instance
- Secret Manager secrets
- Artifact Registry repository
- Cloud Run services (API, Agent Runner, Compliance, UI)
- Cloud Monitoring alerts

## Step 6: Build and Push Container Images

```bash
# Configure Docker for Artifact Registry
REGION=us-central1
PROJECT_ID=healthoyster-prod
gcloud auth configure-docker ${REGION}-docker.pkg.dev

# Build and push
REGISTRY="${REGION}-docker.pkg.dev/${PROJECT_ID}/healthoyster-prod"

docker build -f api/Dockerfile -t ${REGISTRY}/api:latest .
docker push ${REGISTRY}/api:latest

docker build -f api/Dockerfile.agent-runner -t ${REGISTRY}/agent-runner:latest .
docker push ${REGISTRY}/agent-runner:latest

docker build -f api/Dockerfile.compliance -t ${REGISTRY}/compliance:latest .
docker push ${REGISTRY}/compliance:latest

docker build -f ui/Dockerfile -t ${REGISTRY}/ui:latest ./ui
docker push ${REGISTRY}/ui:latest
```

## Step 7: Initialize Database

Run the init script against Cloud SQL:

```bash
# Connect via Cloud SQL Proxy
gcloud sql connect healthoyster-prod-db --user=postgres

# Or run init container as a Cloud Run Job
gcloud run jobs create healthoyster-init \
  --image=${REGISTRY}/init:latest \
  --set-env-vars="DATABASE_URL=$(terraform output -raw database_connection_url)" \
  --region=${REGION} \
  --execute-now
```

## Step 8: Verify Deployment

```bash
# Get service URLs
API_URL=$(gcloud run services describe healthoyster-prod-api --region=${REGION} --format='value(status.url)')
UI_URL=$(gcloud run services describe healthoyster-prod-ui --region=${REGION} --format='value(status.url)')

# Health check
curl ${API_URL}/api/v1/health

# Open UI
echo "UI: ${UI_URL}"
```

## Step 9: CI/CD Setup (GitHub Actions)

The repository includes a deploy workflow at `.github/workflows/deploy.yaml`.

Required GitHub Secrets:
- `GCP_PROJECT_ID` -- your GCP project ID
- `GCP_WORKLOAD_IDENTITY_PROVIDER` -- Workload Identity Federation provider
- `GCP_SERVICE_ACCOUNT` -- Service account email for deployments

### Setting up Workload Identity Federation

```bash
# Create a Workload Identity Pool
gcloud iam workload-identity-pools create github-pool \
  --location=global \
  --display-name="GitHub Actions Pool"

# Create a provider
gcloud iam workload-identity-pools providers create-oidc github-provider \
  --location=global \
  --workload-identity-pool=github-pool \
  --display-name="GitHub Actions" \
  --attribute-mapping="google.subject=assertion.sub,attribute.repository=assertion.repository" \
  --issuer-uri="https://token.actions.githubusercontent.com"

# Create a service account for deployments
gcloud iam service-accounts create healthoyster-deployer \
  --display-name="HealthOyster CI/CD Deployer"

# Grant required roles
gcloud projects add-iam-policy-binding ${PROJECT_ID} \
  --member="serviceAccount:healthoyster-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/run.admin"

gcloud projects add-iam-policy-binding ${PROJECT_ID} \
  --member="serviceAccount:healthoyster-deployer@${PROJECT_ID}.iam.gserviceaccount.com" \
  --role="roles/artifactregistry.writer"

# Allow GitHub Actions to impersonate
gcloud iam service-accounts add-iam-policy-binding \
  healthoyster-deployer@${PROJECT_ID}.iam.gserviceaccount.com \
  --role="roles/iam.workloadIdentityUser" \
  --member="principalSet://iam.googleapis.com/projects/$(gcloud projects describe ${PROJECT_ID} --format='value(projectNumber)')/locations/global/workloadIdentityPools/github-pool/attribute.repository/SNT-Lab/healthoyster-oss"
```

## Self-Hosted Docker Deployment

For non-GCP deployments, use the production Docker Compose override:

```bash
# Copy and configure environment
cp .env.example .env
# Edit .env with production values

# Start with production overrides
docker compose -f docker-compose.yaml -f docker-compose.prod.yaml up -d

# Verify
curl http://localhost:8000/api/v1/health
```

## HIPAA Compliance Checklist

- [ ] GCP BAA signed
- [ ] All services use HIPAA-eligible GCP products
- [ ] Cloud SQL encrypted at rest (default)
- [ ] Cloud SQL private IP only (no public access)
- [ ] Cloud Run services use gVisor (Gen2 execution environment)
- [ ] Agent Runner and Compliance Agent are internal-only (not publicly accessible)
- [ ] Secrets stored in Secret Manager (not environment variables or files)
- [ ] VPC with private subnets
- [ ] Audit logs are append-only (compliance DB role has INSERT-only)
- [ ] Ed25519 signatures on all audit log entries
- [ ] Cloud Logging enabled for all services
- [ ] Monitoring alerts configured for error rates and latency
