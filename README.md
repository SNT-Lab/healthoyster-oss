# HealthOyster

**Compliance-native AI agent orchestration for healthcare.**

HealthOyster is an open-source platform for building, running, and auditing AI agents in HIPAA-compliant environments. It enforces policy at every step, keeps a tamper-evident audit trail, and isolates agents from each other and from the database — so you can ship AI-powered clinical workflows with confidence.

---

## What's included

| Layer | What it does |
|---|---|
| **API gateway** | FastAPI entry point — all traffic in and out flows through here |
| **Orchestrator** | LangGraph graph that routes tasks, enforces policy, and records results |
| **Agent runner** | Discovers and executes agents from the `agents/` directory |
| **Compliance agent** | Independently checks every action against YAML policies; writes Ed25519-signed audit logs |
| **Frontend** | Next.js dashboard — submit tasks, browse audit logs, manage agents and pipelines |
| **Infrastructure** | Terraform modules for Google Cloud Run, Cloud SQL, Memorystore, Secret Manager |

---

## Quick start (local)

### Prerequisites

- [Docker Desktop](https://www.docker.com/products/docker-desktop/) (Mac or Linux)
- [Git](https://git-scm.com/)

### 1. Clone and start

```bash
git clone https://github.com/SNT-Lab/healthoyster-oss.git
cd healthoyster-oss
bash start.sh
```

`start.sh` will:
1. Launch Docker Desktop if it isn't already running
2. Build the UI image
3. Start all containers
4. Wait for the API health check to pass
5. Print the service URLs

### 2. Open the dashboard

| What | URL | Default credentials |
|---|---|---|
| UI | http://localhost:3000 | `admin` / `admin` |
| API docs (Swagger) | http://localhost:8000/docs | — |

> **First thing to do:** change the admin password at **Settings → Admin Credentials**.

### 3. Try it out

1. Go to **Tasks** and submit a task to `example_agent`
2. Watch it appear in the **Audit log** with a cryptographic signature
3. Open **Agents** to see the agent card, policy, and skill definition
4. Build a **Pipeline** by connecting agents on the canvas

---

## Project structure

```
healthoyster-oss/
├── agents/                 # Agent plugins — one directory per agent
│   └── example_agent/      # Copy this to create your own agent
│       ├── agent.py        # LangGraph graph (required)
│       ├── tools.py        # Tool implementations
│       ├── agent_card.json # Metadata and skills
│       └── policy.yaml     # Per-agent policy (narrows the global floor)
├── api/                    # FastAPI + LangGraph backend
│   └── src/
│       ├── gateway/        # HTTP routes (agents, pipelines, audit, MCP…)
│       ├── orchestrator/   # LangGraph graph and router
│       ├── compliance/     # Policy engine + audit logger
│       └── agent_runner/   # Agent discovery and execution
├── config/
│   ├── policies/           # Global HIPAA policy (the floor)
│   └── otel/               # OpenTelemetry collector config
├── ui/                     # Next.js 16 frontend
├── infra/terraform/        # Google Cloud deployment modules
├── docs/                   # Architecture and deployment guides
├── docker-compose.yaml     # Local development stack
└── start.sh                # One-command local startup
```

---

## Building your first agent

Every agent is a directory under `agents/` with four files:

```
agents/my_agent/
├── agent.py        ← LangGraph graph; must expose a module-level `graph`
├── tools.py        ← Tool functions the agent can call
├── agent_card.json ← Name, description, skills (shown in the UI)
└── policy.yaml     ← What tools and data fields this agent may access
```

### Step-by-step

**1. Copy the example agent**

```bash
cp -r agents/example_agent agents/my_agent
```

**2. Edit `agent_card.json`**

```json
{
  "name": "my_agent",
  "description": "What this agent does",
  "version": "1.0.0",
  "skills": [
    {
      "name": "my_skill",
      "description": "Describe what the skill does",
      "tags": ["domain", "keyword"]
    }
  ],
  "tags": ["domain"]
}
```

**3. Edit `policy.yaml`**

Declare exactly which tools and PHI fields your agent is allowed to touch:

```yaml
agent:
  name: my_agent
  role: my_role
  allowed_tools:
    - my_tool
  allowed_data_fields:
    - patient_id
  denied_data_fields:
    - ssn
    - billing_info
  max_data_scope: minimum_necessary
  mcp_external_access: false
  timeout_seconds: 30
  on_failure: escalate_to_human
```

**4. Write your logic in `agent.py` and `tools.py`**

The runner loads your `graph` object and calls `graph.ainvoke(state)`. The `state["input"]` dict contains the task payload. Return your result in `state["result"]`.

**5. Restart the agent runner**

```bash
docker compose restart agent-runner
```

The runner hot-discovers agents on startup — no image rebuild needed.

---

## Architecture principles

These invariants are enforced at the platform level and must not be violated:

1. **Agents never talk directly to each other** — all communication goes through the orchestrator
2. **The compliance agent is mandatory** — every task is policy-checked and audit-logged
3. **Per-agent key isolation** — each agent has its own private key subdirectory
4. **Audit logs are append-only** — the compliance DB role has INSERT permission only
5. **Global policy is the floor** — `config/policies/hipaa_default.yaml` cannot be relaxed by per-agent policy
6. **Agents have no database access** — only the API and compliance-agent containers can reach the DB
7. **All external traffic enters through port 8000** — agent-runner and compliance-agent expose no host ports
8. **All inbound MCP calls are authenticated** — API key + optional HMAC signature required

---

## Configuration

Copy `.env.example` to `.env` and fill in values for production use:

```bash
cp .env.example .env
```

Key variables:

| Variable | Default | Purpose |
|---|---|---|
| `ANTHROPIC_API_KEY` | — | Claude API key for LLM-based routing |
| `OPENAI_API_KEY` | — | OpenAI API key (alternative router) |
| `GEMINI_API_KEY` | — | Gemini API key (alternative router) |
| `GOOGLE_CLIENT_ID` | — | Google OAuth client ID |
| `GOOGLE_CLIENT_SECRET` | — | Google OAuth client secret |
| `JWT_SECRET` | dev default | Change in production |
| `NEXTAUTH_SECRET` | dev default | Change in production |
| `MCP_API_KEYS` | dev default | Comma-separated MCP API keys |

---

## Running in production on Google Cloud

See **[docs/deployment.md](docs/deployment.md)** for the complete step-by-step guide covering:

- Google Cloud project setup
- Terraform apply for all GCP resources (Cloud Run, Cloud SQL, Memorystore, Secret Manager)
- Container image build and push
- Domain + SSL configuration via Cloud Load Balancer
- Google OAuth setup and allowlist enforcement
- Ongoing operations (deploy updates, view logs, scale)

---

## Useful commands

```bash
# View live logs for all services
docker compose logs -f

# View logs for one service
docker compose logs -f api
docker compose logs -f compliance-agent

# Restart a single service (picks up code changes in api/src/)
docker compose restart api

# Rebuild the UI after frontend changes
docker compose build ui && docker compose up -d ui

# Tear everything down (data is preserved in volumes)
docker compose down

# Destroy data volumes (full reset)
docker compose down -v
```

---

## Evaluation suite

```bash
# Run the compliance and audit integrity tests
docker compose exec api python -m pytest evals/ -v
```

---

## Contributing

Pull requests are welcome. Please read [CONTRIBUTING.md](CONTRIBUTING.md) before opening a PR.

---

## Security

See [SECURITY.md](SECURITY.md) for responsible disclosure policy.

---

## License

[MIT](LICENSE)
