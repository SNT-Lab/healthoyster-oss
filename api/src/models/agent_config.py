from datetime import datetime

from sqlalchemy import Boolean, DateTime, String, Text
from sqlalchemy.dialects.postgresql import JSONB, UUID
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class AgentConfig(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Registered agent configuration and metadata."""

    __tablename__ = "agent_configs"

    name: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    version: Mapped[str] = mapped_column(String(50), nullable=False, default="1.0.0")
    a2a_endpoint: Mapped[str | None] = mapped_column(String(500), nullable=True)
    public_key: Mapped[str | None] = mapped_column(Text, nullable=True)
    agent_card: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    policy: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_heartbeat: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    workspace_id: Mapped[str | None] = mapped_column(UUID(as_uuid=True), nullable=True)

    def __repr__(self) -> str:
        return f"<AgentConfig {self.name} v{self.version} active={self.is_active}>"
