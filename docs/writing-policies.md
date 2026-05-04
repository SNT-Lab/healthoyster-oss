# Writing Policies

HealthOyster uses a two-layer policy system for access control and compliance enforcement.

## Policy Hierarchy

1. **Global policy** (`config/policies/hipaa_default.yaml`): Platform-wide constraints. This is the floor -- per-agent policies cannot relax these.
2. **Per-agent policy** (`agents/{name}/policy.yaml`): Agent-specific permissions. Can only narrow access further.

The policy engine merges them at load time. If the global policy denies `ssn`, no agent can allow it.

## Policy YAML Reference

```yaml
agent:
  name: agent_name           # Must match the folder name
  role: role_description     # Human-readable role

  # Tools this agent is allowed to call
  allowed_tools:
    - tool_name_1
    - tool_name_2

  # Data fields this agent can access
  allowed_data_fields:
    - patient_id
    - symptom_list

  # Data fields explicitly denied (overrides allowed if conflict)
  denied_data_fields:
    - ssn
    - full_address
    - insurance_id

  # Data scope constraint
  max_data_scope: minimum_necessary  # Options: minimum_necessary, full

  # Whether the agent can make external MCP tool calls
  mcp_external_access: false  # true = can call external tools via MCP Gateway

  # Error handling
  timeout_seconds: 30        # Max execution time per task
  max_retries: 2             # Retry count on failure
  on_failure: escalate_to_human  # Options: escalate_to_human, retry, fail_silent, fallback_agent
```

## Global Policy Example

```yaml
platform:
  audit_logging: always_on
  minimum_retention_years: 7

global_denied_fields:
  - ssn
  - social_security_number
  - credit_card_number

global_denied_tools: []

max_timeout_seconds: 120
max_retries: 5
```

## Merge Rules

- `denied_data_fields`: Union of global and per-agent denied fields
- `allowed_tools`: Intersection with globally allowed tools (if global list exists)
- `timeout_seconds`: Min of per-agent value and global max
- `max_retries`: Min of per-agent value and global max
- `audit_logging`: Cannot be disabled at agent level
