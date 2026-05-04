"""Compliance Agent: the mandatory oversight layer.

Runs as an independent service with four functions:
1. Audit Logger -- Ed25519-signed, SHA-256 hashed, append-only PostgreSQL
2. Policy Engine -- loads and evaluates YAML policies
3. Identity Verifier -- checks Ed25519 signatures on A2A messages
4. MCP Gateway -- evaluates policy before forwarding external tool calls
"""

from __future__ import annotations

import argparse
import logging
import os
from typing import Any

import uvicorn
from fastapi import Depends, FastAPI, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from ..db.session import get_session
from .audit_logger import AuditLogger
from .identity import IdentityVerifier
from .mcp_gateway import MCPGateway
from .policy_engine import PolicyEngine

logger = logging.getLogger(__name__)

app = FastAPI(
    title="HealthOyster Compliance Agent",
    docs_url=None,
    redoc_url=None,
)

policy_engine = PolicyEngine(policies_dir=os.environ.get("POLICIES_DIR", "/policies"))
audit_logger = AuditLogger(
    keys_dir=os.environ.get("KEYS_DIR", "/keys"),
    agent_name="compliance",
)
identity_verifier = IdentityVerifier(
    keys_dir=os.environ.get("KEYS_DIR", "/keys"),
)
mcp_gateway = MCPGateway(policy_engine=policy_engine)


class ComplianceCheckRequest(BaseModel):
    agent_name: str
    task_id: str
    action: str
    tool_name: str | None = None
    data_fields: list[str] | None = None
    message_data: dict[str, Any] | None = None
    message_signature: str | None = None
    workspace_id: str | None = None


class ComplianceCheckResponse(BaseModel):
    allowed: bool
    reason: str
    audit_log_id: str | None = None


class AuditLogRequest(BaseModel):
    source_agent: str
    task_id: str
    action: str
    verdict: str
    policy_version: str = "1.0.0"
    dest_agent: str | None = None
    details: dict[str, Any] | None = None
    workspace_id: str | None = None


class MCPRequest(BaseModel):
    agent_name: str
    tool_name: str
    tool_input: dict[str, Any]
    task_id: str


@app.get("/health")
async def health():
    return {"status": "healthy", "service": "compliance-agent"}


@app.post("/check", response_model=ComplianceCheckResponse)
async def compliance_check(
    request: ComplianceCheckRequest,
    session: AsyncSession = Depends(get_session),
):
    """Pre-flight compliance check before agent execution."""
    if request.message_data and request.message_signature:
        is_valid = identity_verifier.verify_agent_message(
            request.agent_name,
            request.message_data,
            request.message_signature,
        )
        if not is_valid:
            await audit_logger.log(
                session=session,
                source_agent=request.agent_name,
                task_id=request.task_id,
                action=request.action,
                verdict="denied",
                details={"reason": "signature_verification_failed"},
                workspace_id=request.workspace_id,
            )
            return ComplianceCheckResponse(
                allowed=False,
                reason="Identity verification failed: invalid signature",
            )

    allowed, reason = policy_engine.evaluate(
        agent_name=request.agent_name,
        action=request.action,
        tool_name=request.tool_name,
        data_fields=request.data_fields,
    )

    verdict = "allowed" if allowed else "denied"
    entry = await audit_logger.log(
        session=session,
        source_agent=request.agent_name,
        task_id=request.task_id,
        action=request.action,
        verdict=verdict,
        details={"reason": reason, "tool": request.tool_name},
        workspace_id=request.workspace_id,
    )

    return ComplianceCheckResponse(
        allowed=allowed,
        reason=reason,
        audit_log_id=str(entry.id),
    )


@app.post("/audit")
async def log_audit_entry(
    request: AuditLogRequest,
    session: AsyncSession = Depends(get_session),
):
    """Directly log an audit entry (used by the orchestrator after task completion)."""
    entry = await audit_logger.log(
        session=session,
        source_agent=request.source_agent,
        task_id=request.task_id,
        action=request.action,
        verdict=request.verdict,
        policy_version=request.policy_version,
        dest_agent=request.dest_agent,
        details=request.details,
        workspace_id=request.workspace_id,
    )
    return {"audit_log_id": str(entry.id)}


@app.post("/mcp/proxy")
async def mcp_proxy(
    request: MCPRequest,
    session: AsyncSession = Depends(get_session),
):
    """MCP Gateway: evaluate policy and proxy external tool call."""
    allowed, result = await mcp_gateway.evaluate_and_proxy(
        agent_name=request.agent_name,
        tool_name=request.tool_name,
        tool_input=request.tool_input,
        task_id=request.task_id,
    )

    verdict = "allowed" if allowed else "denied"
    await audit_logger.log(
        session=session,
        source_agent=request.agent_name,
        task_id=request.task_id,
        action=f"mcp_tool_call:{request.tool_name}",
        verdict=verdict,
        details={"tool_input_keys": list(request.tool_input.keys())},
    )

    if not allowed:
        raise HTTPException(status_code=403, detail=result.get("error", "Denied"))

    return result


@app.post("/identity/register")
async def register_identity(agent_name: str, public_key_pem: str):
    """Register an agent's public key for identity verification."""
    try:
        identity_verifier.register_public_key_pem(agent_name, public_key_pem)
        return {"status": "registered", "agent": agent_name}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))


@app.on_event("startup")
async def on_startup():
    policy_engine.load_global_policy()
    identity_verifier.load_public_keys()
    logger.info("Compliance agent started")


def main():
    parser = argparse.ArgumentParser(description="HealthOyster Compliance Agent")
    parser.add_argument("--host", default="0.0.0.0")
    parser.add_argument("--port", type=int, default=8002)
    args = parser.parse_args()

    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
