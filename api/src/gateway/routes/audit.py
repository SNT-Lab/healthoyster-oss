"""Audit log query routes."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...db.session import get_session
from ...models.audit_log import AuditLog

router = APIRouter(prefix="/api/v1/audit", tags=["audit"])


@router.get("")
async def list_audit_logs(
    task_id: str | None = Query(None),
    agent: str | None = Query(None),
    verdict: str | None = Query(None),
    workspace_id: str | None = Query(None),
    limit: int = Query(default=50, le=500),
    offset: int = Query(default=0, ge=0),
    session: AsyncSession = Depends(get_session),
):
    """Query the tamper-evident audit trail."""
    query = select(AuditLog).order_by(desc(AuditLog.timestamp))

    if workspace_id:
        query = query.where(AuditLog.workspace_id == workspace_id)
    if task_id:
        query = query.where(AuditLog.task_id == task_id)
    if agent:
        query = query.where(AuditLog.source_agent == agent)
    if verdict:
        query = query.where(AuditLog.verdict == verdict)

    query = query.offset(offset).limit(limit)
    result = await session.execute(query)
    logs = result.scalars().all()

    return [
        {
            "id": str(log.id),
            "timestamp": log.timestamp.isoformat(),
            "source_agent": log.source_agent,
            "dest_agent": log.dest_agent,
            "task_id": str(log.task_id),
            "action": log.action,
            "content_hash": log.content_hash,
            "verdict": log.verdict,
            "policy_version": log.policy_version,
            "details": log.details,
        }
        for log in logs
    ]


@router.get("/verify/{log_id}")
async def verify_audit_entry(
    log_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Verify the integrity of a specific audit log entry (hash + Ed25519 signature)."""
    result = await session.execute(select(AuditLog).where(AuditLog.id == log_id))
    log = result.scalar_one_or_none()

    if not log:
        return {"valid": False, "reason": "Log entry not found"}

    import os
    from ...agent_runner.crypto import content_hash, load_public_key, verify_signature

    log_data = {
        "source_agent": log.source_agent,
        "dest_agent": log.dest_agent,
        "task_id": str(log.task_id),
        "action": log.action,
        "verdict": log.verdict,
        "policy_version": log.policy_version,
        "details": log.details or {},
    }

    expected_hash = content_hash(log_data)
    hash_valid = expected_hash == log.content_hash

    sig_valid = False
    sig_error = None
    try:
        keys_dir = os.environ.get("KEYS_DIR", "/keys")
        pub_key = load_public_key(f"{keys_dir}/compliance/public.pem")
        sig_valid = verify_signature(pub_key, log_data, log.signature)
    except Exception as e:
        sig_error = str(e)

    return {
        "valid": hash_valid and sig_valid,
        "log_id": str(log.id),
        "hash_match": hash_valid,
        "signature_valid": sig_valid,
        "signature_error": sig_error,
        "stored_hash": log.content_hash,
        "computed_hash": expected_hash,
    }
