from sqlalchemy import String
from sqlalchemy.orm import Mapped, mapped_column

from .base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class AllowedEmail(Base, UUIDPrimaryKeyMixin, TimestampMixin):
    """Allowlist for Google OAuth sign-in. When non-empty, only listed emails may log in."""

    __tablename__ = "allowed_emails"

    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False, index=True)
    added_by: Mapped[str | None] = mapped_column(String(255), nullable=True)
