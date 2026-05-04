from datetime import datetime

from sqlalchemy import DateTime, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, UUIDPrimaryKeyMixin


class AuditLog(Base, UUIDPrimaryKeyMixin):
    """Append-only, tamper-evident audit log.

    The compliance agent's DB role only has INSERT permission on this table.
    No UPDATE, no DELETE.
    """

    __tablename__ = "audit_logs"

    timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    source_agent: Mapped[str] = mapped_column(String(255), nullable=False)
    dest_agent: Mapped[str | None] = mapped_column(String(255), nullable=True)
    task_id: Mapped[str] = mapped_column(UUID(as_uuid=True), nullable=False)
    action: Mapped[str] = mapped_column(String(100), nullable=False)
    content_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    signature: Mapped[str] = mapped_column(Text, nullable=False)
    policy_version: Mapped[str] = mapped_column(String(50), nullable=False)
    verdict: Mapped[str] = mapped_column(String(20), nullable=False)
    workspace_id: Mapped[str | None] = mapped_column(UUID(as_uuid=True), nullable=True)
    details: Mapped[dict | None] = mapped_column(JSONB, nullable=True)

    __table_args__ = (
        Index("ix_audit_logs_task_id", "task_id"),
        Index("ix_audit_logs_source_agent", "source_agent"),
        Index("ix_audit_logs_timestamp", "timestamp"),
        Index("ix_audit_logs_verdict", "verdict"),
        Index("ix_audit_logs_workspace_id", "workspace_id"),
    )

    def __repr__(self) -> str:
        return f"<AuditLog {self.id} [{self.verdict}] {self.source_agent}>"
