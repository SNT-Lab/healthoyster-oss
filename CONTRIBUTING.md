# Contributing to HealthOyster

Thank you for your interest in contributing to HealthOyster. This document provides guidelines for contributing to the project.

## Getting Started

1. Fork the repository
2. Clone your fork locally
3. Copy `.env.example` to `.env` and configure required values
4. Run `docker compose up` to start all services
5. Create a feature branch from `main`

## Development Setup

**Prerequisites:**
- Docker and Docker Compose
- Python 3.12+ (for local development without Docker)
- Node.js 20+ (for frontend development, Phase 1b)

**Running locally:**

```bash
docker compose up
```

The API is available at `http://localhost:8000`. See `docs/setup-guide.md` for detailed instructions.

## Adding a New Agent

See `docs/adding-agents.md` for the complete guide. In brief:

1. Create a folder under `agents/` with `agent.py`, `tools.py`, `agent_card.json`, `policy.yaml`
2. Follow the template from `agents/triage/` or `agents/note_prep/`
3. Restart the agent-runner: `docker compose restart agent-runner`

## Writing Policies

See `docs/writing-policies.md` for the YAML policy reference. Key rules:
- Per-agent policies cannot relax global constraints from `config/policies/hipaa_default.yaml`
- Every agent must have a `policy.yaml`

## Code Style

- **Python**: Formatted with `ruff`. Run `ruff check .` and `ruff format .`
- **TypeScript**: Formatted with Prettier
- Avoid adding comments that just narrate what code does

## Pull Requests

1. Create a descriptive PR title
2. Reference any related issues
3. Ensure CI passes (lint, test, Docker build)
4. Keep PRs focused -- one feature or fix per PR

## Security

See [SECURITY.md](SECURITY.md) for reporting vulnerabilities. Never commit secrets, API keys, or patient data.

## License

By contributing, you agree that your contributions will be licensed under the BSD-2-Clause license.
