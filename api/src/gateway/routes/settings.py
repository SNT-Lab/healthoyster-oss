"""Settings routes: allowed-emails allowlist and admin credentials management."""

from __future__ import annotations

import base64
import hashlib
import os
import secrets

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...db.session import get_session
from ...models.allowed_email import AllowedEmail
from ...models.system_setting import SystemSetting

router = APIRouter(prefix="/api/v1/settings", tags=["settings"])

# ---------------------------------------------------------------------------
# Allowed-emails allowlist
# ---------------------------------------------------------------------------


class AllowedEmailCreate(BaseModel):
    email: str
    added_by: str | None = None


@router.get("/allowed-emails")
async def list_allowed_emails(session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(AllowedEmail).order_by(AllowedEmail.created_at))
    entries = result.scalars().all()
    count_result = await session.execute(select(func.count()).select_from(AllowedEmail))
    total = count_result.scalar_one()
    return {
        "emails": [
            {
                "id": str(e.id),
                "email": e.email,
                "added_by": e.added_by,
                "created_at": e.created_at.isoformat(),
            }
            for e in entries
        ],
        "total": total,
        "allowlist_active": total > 0,
    }


@router.post("/allowed-emails", status_code=201)
async def add_allowed_email(
    body: AllowedEmailCreate,
    session: AsyncSession = Depends(get_session),
):
    existing = await session.execute(select(AllowedEmail).where(AllowedEmail.email == body.email))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"{body.email} is already in the allowlist")

    entry = AllowedEmail(email=body.email, added_by=body.added_by)
    session.add(entry)
    await session.flush()
    return {"status": "added", "email": body.email}


@router.delete("/allowed-emails/{email}")
async def remove_allowed_email(email: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(AllowedEmail).where(AllowedEmail.email == email))
    entry = result.scalar_one_or_none()
    if not entry:
        raise HTTPException(status_code=404, detail=f"{email} not found in allowlist")

    await session.delete(entry)
    return {"status": "removed", "email": email}


# ---------------------------------------------------------------------------
# Admin credentials
# ---------------------------------------------------------------------------

_ITERATIONS = 100_000


def _hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), _ITERATIONS)
    return f"{salt}${base64.b64encode(key).decode()}"


def _verify_password(password: str, stored: str) -> bool:
    try:
        salt, key_b64 = stored.split("$", 1)
        key = hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), _ITERATIONS)
        return base64.b64encode(key).decode() == key_b64
    except Exception:
        return False


async def _get_setting(session: AsyncSession, key: str) -> str | None:
    result = await session.execute(select(SystemSetting).where(SystemSetting.key == key))
    row = result.scalar_one_or_none()
    return row.value if row else None


async def _set_setting(session: AsyncSession, key: str, value: str) -> None:
    result = await session.execute(select(SystemSetting).where(SystemSetting.key == key))
    row = result.scalar_one_or_none()
    if row:
        row.value = value
    else:
        session.add(SystemSetting(key=key, value=value))


async def _verify_current_credentials(session: AsyncSession, username: str, password: str) -> bool:
    """Return True if username+password match the active admin credentials."""
    db_username = await _get_setting(session, "admin_username")
    db_hash = await _get_setting(session, "admin_password_hash")

    if db_username and db_hash:
        return username == db_username and _verify_password(password, db_hash)

    # Fall back to env vars when no DB override exists yet
    env_user = os.environ.get("DEV_USERNAME", "admin")
    env_pass = os.environ.get("DEV_PASSWORD", "admin")
    return username == env_user and password == env_pass


class AdminVerifyRequest(BaseModel):
    username: str
    password: str


class AdminCredentialsUpdate(BaseModel):
    current_password: str
    new_username: str
    new_password: str


@router.post("/admin/verify")
async def verify_admin_credentials(
    body: AdminVerifyRequest,
    session: AsyncSession = Depends(get_session),
):
    """Called by the NextAuth credentials provider to authenticate the admin login."""
    valid = await _verify_current_credentials(session, body.username, body.password)
    if not valid:
        raise HTTPException(status_code=401, detail="Invalid credentials")
    return {"valid": True}


@router.put("/admin-credentials")
async def update_admin_credentials(
    body: AdminCredentialsUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Update the admin username and password. Requires the current password."""
    if not body.new_username.strip():
        raise HTTPException(status_code=400, detail="New username cannot be blank")
    if len(body.new_password) < 8:
        raise HTTPException(status_code=400, detail="New password must be at least 8 characters")

    # Determine the current username to verify against
    db_username = await _get_setting(session, "admin_username")
    current_username = db_username or os.environ.get("DEV_USERNAME", "admin")

    valid = await _verify_current_credentials(session, current_username, body.current_password)
    if not valid:
        raise HTTPException(status_code=401, detail="Current password is incorrect")

    await _set_setting(session, "admin_username", body.new_username.strip())
    await _set_setting(session, "admin_password_hash", _hash_password(body.new_password))
    await session.flush()
    return {"status": "updated"}
