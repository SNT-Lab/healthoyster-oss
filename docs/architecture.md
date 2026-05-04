# Architecture

For the full architecture overview with diagrams, design choices, and technology rationale, see [MedAgents_Overview.md](MedAgents_Overview.md).

This document will be expanded with implementation-specific details as the system is built.

## Three Planes of Separation

- **Control Plane** (API container): FastAPI + LangGraph orchestrator + Agent Registry
- **Execution Plane** (Agent Runner container): Loads agents, runs A2A endpoints, isolated from DB
- **Compliance Plane** (Compliance Agent container): Independent oversight, audit logging, policy enforcement

## Network Isolation

Five Docker networks enforce communication boundaries:

1. `public-network`: nginx + ui (exposed to host)
2. `api-network`: ui <-> api only
3. `agent-network`: api <-> agent-runner + compliance-agent
4. `compliance-network`: agent-runner <-> compliance-agent
5. `data-network`: api + compliance-agent <-> postgres + redis (internal, agents blocked)
