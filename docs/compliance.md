# Compliance

How HealthOyster maps to HIPAA technical safeguard requirements.

## HIPAA Mapping

| HIPAA Requirement | HealthOyster Implementation |
|-------------------|---------------------------|
| Access Control (164.312(a)) | Per-agent policy.yaml with allowed/denied data fields; agents cannot access DB directly |
| Audit Controls (164.312(b)) | Ed25519-signed append-only audit logs in PostgreSQL; every action logged |
| Integrity Controls (164.312(c)) | SHA-256 content hashing + Ed25519 signatures on all audit records |
| Transmission Security (164.312(e)) | A2A protocol with signed messages; TLS in production |
| Authentication (164.312(d)) | Per-agent Ed25519 keypairs; signature verification on every A2A message |
| Minimum Necessary (164.502(b)) | Policy engine enforces data field scoping; MCP Gateway gates external access |
| Documentation (164.316(b)) | 7-year default retention on audit logs; policy versions tracked |

## Audit Log Schema

```sql
CREATE TABLE audit_logs (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    timestamp TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    source_agent VARCHAR(255) NOT NULL,
    dest_agent VARCHAR(255),
    task_id UUID NOT NULL,
    content_hash VARCHAR(64) NOT NULL,  -- SHA-256
    signature TEXT NOT NULL,             -- Ed25519
    policy_version VARCHAR(50) NOT NULL,
    verdict VARCHAR(20) NOT NULL,        -- allowed, denied, error
    workspace_id UUID,                   -- Phase 2
    details JSONB
);
```

The compliance agent's database role only has `INSERT` permission on this table. No `UPDATE`, no `DELETE`.

## Disclaimer

HealthOyster implements technical safeguards that support HIPAA compliance. It does not constitute legal compliance on its own. Organizations must implement administrative and physical safeguards, sign Business Associate Agreements, and consult legal counsel for their specific compliance requirements.
