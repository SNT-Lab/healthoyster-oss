# Security Policy

## Reporting a Vulnerability

If you discover a security vulnerability in HealthOyster, please report it responsibly.

**Do NOT open a public GitHub issue for security vulnerabilities.**

Instead, please email: security@snt-lab.com

We will acknowledge your report within 48 hours and provide a detailed response within 5 business days.

## Security Architecture

HealthOyster is designed for healthcare environments handling Protected Health Information (PHI). Key security features:

- **Container isolation**: Each component runs in its own Docker container with network-level separation
- **Least privilege**: Containers run as non-root with dropped capabilities and read-only filesystems
- **Agent sandboxing**: Agents cannot access the database directly and cannot reach the internet without going through the compliance agent's MCP Gateway
- **Tamper-evident audit logs**: All agent activity is logged with Ed25519 signatures in append-only PostgreSQL tables
- **Identity verification**: Each agent has a unique Ed25519 keypair; all A2A messages are signed and verified
- **Policy enforcement**: YAML-defined policies evaluated at runtime before every tool invocation and data access
- **Network segmentation**: 5 isolated Docker networks ensure components can only communicate on authorized paths

## Supported Versions

| Version | Supported |
|---------|-----------|
| main    | Yes       |

## Disclosure Policy

We follow coordinated disclosure. We ask that you give us 90 days to address the issue before public disclosure.
