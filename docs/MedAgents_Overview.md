# MedAgents: Compliance-Native Agent Orchestration for Healthcare

**An open-source platform for building HIPAA-compliant agentic workflows**

---

## 1. The Problem

Healthcare organizations need AI agents for triage, clinical note preparation, workflow coordination, and decision support. But deploying autonomous agents in a regulated environment is fundamentally different from deploying them anywhere else:

- **Patient data (PHI)** cannot be accessed without justification, and every access must be logged
- **HIPAA and SOC 2** require tamper-evident audit trails, least-privilege access controls, and provable data boundaries
- **Trust is the bottleneck**: agent capability is improving fast, but real enterprise adoption stalls when organizations cannot prove privacy, accountability, and safe execution

Existing agent frameworks (LangGraph, Google ADK, OpenClaw) solve the *capability* problem. None of them solve the *trust and governance* problem natively. Healthcare startups building with these frameworks must bolt on compliance as an afterthought -- recreating audit logging, policy enforcement, and sandboxing from scratch every time.

**MedAgents solves this by building compliance as the architecture, not a feature.**

---

## 2. What MedAgents Is

An open-source platform that healthcare startups fork from GitHub and use as the foundation for regulated agentic workflows. It provides three things:

1. **A sandboxed agent orchestration environment** where AI agents run in isolated Docker containers with strict network boundaries, least-privilege access, and no direct database access

2. **An always-on compliance agent** that independently monitors all agent activity, enforces policies, signs audit records, and gates all external data access through a single chokepoint

3. **A plug-and-play agent registry** where adding a new agent is as simple as dropping a folder into a directory -- no infrastructure changes required

The end-user journey:

```
Fork repo -> Configure API keys -> Drop agent folders -> Define policies -> Deploy
```

---

## 3. Architecture

### System Overview

```mermaid
graph TB
    subgraph apiContainer [Control Plane]
        FastAPI["FastAPI Gateway"]
        LangGraph["LangGraph Orchestrator"]
        DynRouter["Dynamic Router"]
        CompCheck["Compliance Checkpoint"]
        AgentRegistry["Agent Registry"]
    end

    subgraph agentRunner [Execution Plane]
        AgentA["Agent: triage"]
        AgentB["Agent: note-prep"]
        AgentN["Agent: custom..."]
        A2AServer["A2A Endpoints"]
    end

    subgraph complianceContainer [Compliance Plane]
        PolicyEngine["Policy Engine"]
        AuditLog["Audit Logger"]
        IDVerifier["Identity Verifier"]
        MCPGateway["MCP Gateway"]
    end

    subgraph dataLayer [Data Layer]
        Postgres["PostgreSQL 16"]
        Redis["Redis 7"]
    end

    subgraph otelLayer [Observability]
        OTelCollector["OpenTelemetry"]
    end

    FastAPI --> LangGraph
    LangGraph --> DynRouter
    DynRouter -->|"discover"| AgentRegistry
    DynRouter --> CompCheck
    CompCheck -->|"control plane: policy gate"| PolicyEngine
    CompCheck -->|"A2A dispatch"| A2AServer
    A2AServer --> AgentA
    A2AServer --> AgentB
    A2AServer --> AgentN
    AgentA -->|"data plane: external tool calls"| MCPGateway
    AgentB -->|"data plane: external tool calls"| MCPGateway
    AuditLog --> Postgres
    LangGraph --> Postgres
    FastAPI --> Redis
    FastAPI -.->|"traces"| OTelCollector
    A2AServer -.->|"traces"| OTelCollector
    AuditLog -.->|"traces"| OTelCollector
```

### Three Planes of Separation

The architecture separates concerns into three planes, each running in its own Docker container(s):

**Control Plane (API container):** Receives tasks from users, resolves which agent should handle them (via the Agent Registry), and enforces a compliance checkpoint before every dispatch. Uses LangGraph's deterministic state machine to guarantee every task follows the path: `receive -> route -> compliance gate -> dispatch -> collect -> audit log -> return`. No shortcuts, no bypasses.

**Execution Plane (Agent Runner container):** Runs all registered agents in an isolated environment. Agents are loaded dynamically from an `agents/` directory -- each agent is a folder containing its code, tools, A2A Agent Card, and policy definition. The runner starts an A2A endpoint per agent and registers them with the central registry. Agents cannot access the database, cannot access the internet directly, and cannot talk to each other except through the orchestrator.

**Compliance Plane (Compliance Agent container):** The independent oversight agent. It serves two roles:
- **Control plane gate**: The orchestrator calls it before every agent dispatch to verify the task is within policy
- **Data plane gateway**: When agents need to call external tools (EHR APIs, lab systems), they route through the compliance agent's MCP Gateway, which evaluates whether the agent is allowed to make that call, logs it, and either forwards or denies

### Network Isolation

```mermaid
graph LR
    subgraph agentNet ["agent-network"]
        API["api"]
        Runner["agent-runner"]
        Comp["compliance-agent"]
    end

    subgraph compNet ["compliance-network"]
        Runner2["agent-runner"]
        Comp2["compliance-agent"]
    end

    subgraph dataNet ["data-network (internal)"]
        API2["api"]
        Comp3["compliance-agent"]
        PG["postgres"]
        RD["redis"]
    end
```

Key rule: **agents cannot reach the database**. Only the API (control plane) and the compliance agent have database access. The data-network is marked `internal: true` in Docker, blocking all external routing. This is the technical enforcement of HIPAA's "minimum necessary" standard.

---

## 4. Technology Choices and Rationale

### Orchestration: LangGraph

**What it does:** Defines the workflow as an explicit state machine with nodes (steps) and edges (transitions). Every task follows a deterministic, auditable path.

**Why LangGraph over alternatives:**

- vs. **Google ADK**: ADK uses LLM-driven routing (the AI decides which agent to call at runtime) -- this is non-deterministic and harder to audit. LangGraph's explicit graph means we can *prove* to a regulator which paths are possible. ADK is also 11 months old with incomplete documentation; LangGraph has 400+ production deployments and 1B+ downloads.
- vs. **CrewAI / AutoGen**: These are higher-level abstractions that hide the control flow. In a regulated environment, hidden control flow is a liability. We need every transition to be inspectable.
- vs. **AWS Step Functions**: Tight vendor lock-in to AWS. Our platform must be self-hostable and cloud-agnostic.

LangGraph is MIT-licensed (free forever), model-agnostic (works with Gemini, GPT-4, Claude, open-source models), and has native support for both A2A and MCP protocols.

### Internal Communication: A2A Protocol

**What it does:** Google's open standard (Apache 2.0, Linux Foundation) for agent-to-agent communication. Each agent publishes an Agent Card (JSON metadata describing its skills and endpoint), and agents communicate via structured task objects with a defined lifecycle.

**Why A2A over custom REST:**
- Standardized discovery (Agent Cards at `/.well-known/agent-card.json`)
- Structured task lifecycle (`submitted -> working -> completed/failed`)
- Identity headers for signature verification
- Framework-agnostic: any agent (LangGraph, ADK, custom) can speak A2A
- Backed by 50+ technology partners including Google, Microsoft, Salesforce

### External Communication: MCP (Model Context Protocol)

**What it does:** Standardized interface for agents to call external tools (APIs, databases, services). All MCP calls go through the compliance agent's gateway.

**Why MCP over direct API calls:**
- Standardized tool schema (one interface for all external services)
- Built-in permission checks before execution
- Gatable: all calls flow through a single chokepoint (the compliance agent)
- Widely adopted: official support from Google, Anthropic, and major tool providers

### Sandboxing: Docker Compose (local) / Cloud Run (production)

**Why Docker over E2B:**
- E2B uses Firecracker microVMs (stronger isolation) but is ephemeral-first -- it destroys state after execution. Our agents need persistent state across sessions.
- Docker provides sufficient isolation when combined with network segmentation, non-root users, read-only filesystems, capability dropping, and memory/CPU limits.
- Docker is universally available; E2B requires a commercial account or self-hosted Firecracker setup.

**Why Google Cloud Run for production:**
- HIPAA-eligible under Google Cloud's BAA (Business Associate Agreement)
- Free tier: 2M requests/month, 360K vCPU-seconds/month
- Native support for deploying A2A agents (official Google documentation)
- Same container images used in development work in production

### Database: PostgreSQL 16

**Why PostgreSQL over alternatives:**
- ACID compliance is essential for audit logs (no partial writes, no corruption)
- Append-only tables with INSERT-only DB roles make audit trails tamper-resistant at the database level
- 7-year retention compliant with HIPAA 164.316(b)(2)(i)
- LangGraph's native checkpointer (`AsyncPostgresSaver`) uses PostgreSQL
- 14x cheaper than Redis for long-term compliance storage

### Observability: Three-Layer Stack

| Layer | Purpose | Technology |
|-------|---------|-----------|
| **Compliance audit trail** | Regulatory-grade evidence | Ed25519-signed records in PostgreSQL (always on, non-optional) |
| **Operational traces** | Debugging, performance | OpenTelemetry (open standard, zero vendor lock-in) |
| **Dashboard** | Human monitoring | Next.js UI with audit log viewer, agent health, policy violations |

**Why not Langfuse as the primary observability layer:**
Langfuse is excellent for LLM debugging but it's not designed for regulatory audit trails. It produces mutable traces without cryptographic signatures -- a compliance auditor needs tamper-evident evidence. Our compliance agent provides that natively. Langfuse can optionally be used alongside as an OTel exporter for developer convenience.

---

## 5. The Compliance Agent: What Makes This Different

Most agent platforms treat compliance as a middleware or logging library. MedAgents treats it as an **independent agent with its own container, its own database access, and its own enforcement authority**. It cannot be disabled, bypassed, or weakened by the agents it monitors.

### Four Functions

**Audit Logger:** Every inter-agent message produces an Ed25519-signed, SHA-256-hashed, timestamped record in an append-only PostgreSQL table. The compliance agent's database role only has `INSERT` permission -- no `UPDATE`, no `DELETE`. Even a compromised compliance agent cannot alter past records.

**Policy Engine:** Two-layer policy hierarchy. A global `hipaa_default.yaml` sets the platform floor (SSN is always denied, audit logging is always on). Per-agent `policy.yaml` files narrow permissions further. The engine merges them at load time -- per-agent policies can only restrict, never relax. This mirrors HIPAA's organizational-to-individual access model.

**Identity Verifier:** Each agent has a unique Ed25519 keypair. Private keys are isolated per-agent (stored in separate subdirectories). Every A2A message carries a signature header. The compliance agent verifies signatures against the public key registry before processing. An agent cannot impersonate another agent.

**MCP Gateway:** All external tool calls from agents are proxied through this gateway. Before forwarding any request, the gateway checks the agent's policy, logs the request, and either allows or denies. This is HIPAA's "minimum necessary" standard enforced architecturally -- not by hoping agents behave correctly, but by making it structurally impossible for them to access data they're not authorized for.

---

## Summary

| Dimension | MedAgents Approach |
|-----------|-------------------|
| **Compliance** | Built into the architecture (independent agent), not bolted on |
| **Sandboxing** | Docker network isolation, non-root, read-only FS, capability dropping |
| **Agent scalability** | Registry-based plugin model: add a folder, restart, done |
| **Audit trail** | Ed25519-signed, append-only, 7-year retention, tamper-evident |
| **Internal comms** | A2A Protocol (open standard, framework-agnostic) |
| **External comms** | MCP through compliance gateway (single auditable chokepoint) |
| **Orchestration** | LangGraph deterministic state machine (provable, auditable paths) |
| **Open source** | BSD-2-Clause, forkable, self-hostable, no vendor lock-in |
| **Deployment** | `docker compose up` locally; Cloud Run + Vercel for production |
