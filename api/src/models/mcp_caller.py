from sqlalchemy import Boolean, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class MCPCaller(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Registered external MCP caller with per-caller tool scopes."""

    __tablename__ = "mcp_callers"

    caller_id: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    api_key_hash: Mapped[str] = mapped_column(String(128), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    allowed_tools: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    denied_tools: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    allowed_data_fields: Mapped[dict | None] = mapped_column(JSONB, nullable=True)
    metadata_: Mapped[dict | None] = mapped_column("metadata", JSONB, nullable=True)

    def __repr__(self) -> str:
        return f"<MCPCaller {self.caller_id} active={self.is_active}>"
