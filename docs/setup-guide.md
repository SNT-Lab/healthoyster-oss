# Setup Guide

## Prerequisites

1. **Docker** -- Install Docker Desktop from https://docker.com
2. **Google Cloud Project** -- Create a project at https://console.cloud.google.com
   - Enable the OAuth consent screen
   - Create an OAuth 2.0 Client ID (Web application)
   - Set authorized redirect URI to `http://localhost:3010/api/auth/callback/google`
   - Note your Client ID and Client Secret
3. **LLM API Key** -- At minimum one of:
   - Google Gemini: https://aistudio.google.com/apikey
   - OpenAI: https://platform.openai.com/api-keys
   - Anthropic: https://console.anthropic.com/

## First Run

```bash
# 1. Clone the repository
git clone https://github.com/SNT-Lab/healthoyster.git
cd healthoyster

# 2. Configure environment
cp .env.example .env
# Edit .env and fill in GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET, and at least one LLM key

# 3. Start all services
docker compose up

# 4. Wait for the init container to complete (generates keys, runs migrations)
# You'll see "Init complete" in the logs

# 5. Test the API
curl http://localhost:8000/api/v1/health
```

## Verify It Works

```bash
# List registered agents
curl http://localhost:8000/api/v1/agents

# Submit a test task
curl -X POST http://localhost:8000/api/v1/tasks \
  -H "Content-Type: application/json" \
  -d '{"task": "triage", "input": "Patient reports chest pain"}'

# View the audit trail
curl http://localhost:8000/api/v1/audit
```

## Troubleshooting

- **Init container fails**: Check that Docker has enough memory (at least 4GB)
- **OAuth errors**: Verify your redirect URI matches exactly
- **LLM errors**: Verify your API key is valid and has quota
