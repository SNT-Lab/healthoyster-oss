"""Tamper-evident audit logging with Ed25519 signatures.

All agent activity is logged here. The compliance agent's DB role
only has INSERT permission -- no UPDATE, no DELETE.
"""

from __future__ import annotations

import logging
import uuid
from typing import Any

from sqlalchemy.ext.asyncio import AsyncSession

from ..agent_runner.crypto import content_hash, load_private_key, sign_message
from ..models.audit_log import AuditLog

logger = logging.getLogger(__name__)


class AuditLogger:
    def __init__(self, keys_dir: str = "/keys", agent_name: str = "compliance"):
        self.keys_dir = keys_dir
        self.agent_name = agent_name
        self._private_key = None

    @property
    def private_key(self):
        if self._private_key is None:
            try:
                self._private_key = load_private_key(
                    f"{self.keys_dir}/{self.agent_name}/private.pem"
                )
            except FileNotFoundError:
                logger.error(f"Private key not found for {self.agent_name}")
                raise
        return self._private_key

    async def log(
        self,
        session: AsyncSession,
        source_agent: str,
        task_id: str | uuid.UUID,
        action: str,
        verdict: str,
        policy_version: str = "1.0.0",
        dest_agent: str | None = None,
        details: dict[str, Any] | None = None,
        workspace_id: str | uuid.UUID | None = None,
    ) -> AuditLog:
        log_data = {
            "source_agent": source_agent,
            "dest_agent": dest_agent,
            "task_id": str(task_id),
            "action": action,
            "verdict": verdict,
            "policy_version": policy_version,
            "details": details or {},
        }

        hash_value = content_hash(log_data)
        signature = sign_message(self.private_key, log_data)

        ws_id = None
        if workspace_id:
            ws_id = workspace_id if isinstance(workspace_id, uuid.UUID) else uuid.UUID(workspace_id)

        entry = AuditLog(
            source_agent=source_agent,
            dest_agent=dest_agent,
            task_id=task_id if isinstance(task_id, uuid.UUID) else uuid.UUID(task_id),
            action=action,
            content_hash=hash_value,
            signature=signature,
            policy_version=policy_version,
            verdict=verdict,
            details=details,
            workspace_id=ws_id,
        )

        session.add(entry)
        await session.flush()
        logger.info(f"Audit log: {source_agent} -> {action} [{verdict}] task={task_id}")
        return entry
