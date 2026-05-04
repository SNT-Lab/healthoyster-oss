"""Google OAuth + JWT authentication routes."""

from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from jose import JWTError, jwt
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...config.settings import settings
from ...db.session import get_session
from ...models.allowed_email import AllowedEmail
from ...models.user import User

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])


class GoogleLoginRequest(BaseModel):
    credential: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: dict[str, Any]


def create_jwt_token(data: dict[str, Any]) -> str:
    expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_expiration_minutes)
    to_encode = {**data, "exp": expire}
    return jwt.encode(to_encode, settings.jwt_secret, algorithm=settings.jwt_algorithm)


def decode_jwt_token(token: str) -> dict[str, Any]:
    try:
        payload = jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")


async def get_current_user(
    request: Request,
    session: AsyncSession = Depends(get_session),
) -> User:
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Missing authorization header")

    token = auth_header.split(" ", 1)[1]
    payload = decode_jwt_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    result = await session.execute(select(User).where(User.email == user_id))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise HTTPException(status_code=401, detail="User not found or inactive")

    return user


@router.post("/google", response_model=TokenResponse)
async def google_login(
    body: GoogleLoginRequest,
    session: AsyncSession = Depends(get_session),
):
    """Exchange a Google OAuth credential for a HealthOyster JWT."""
    async with httpx.AsyncClient() as client:
        resp = await client.get(
            f"https://oauth2.googleapis.com/tokeninfo?id_token={body.credential}"
        )
        if resp.status_code != 200:
            raise HTTPException(status_code=401, detail="Invalid Google credential")

        google_info = resp.json()

    email = google_info.get("email")
    if not email:
        raise HTTPException(status_code=401, detail="Email not available")

    # Enforce allowlist: if any entries exist, only listed emails may log in.
    # Wrapped in try/except so that if the table doesn't exist yet (pending migration),
    # we skip enforcement rather than breaking all Google logins.
    try:
        allowlist_count = await session.execute(select(AllowedEmail).limit(1))
        if allowlist_count.scalar_one_or_none() is not None:
            allowed = await session.execute(select(AllowedEmail).where(AllowedEmail.email == email))
            if allowed.scalar_one_or_none() is None:
                raise HTTPException(
                    status_code=403,
                    detail="Your Google account is not authorized. Contact the workspace admin.",
                )
    except HTTPException:
        raise
    except Exception:
        logger.warning("allowed_emails table unavailable — skipping allowlist check")

    result = await session.execute(select(User).where(User.email == email))
    user = result.scalar_one_or_none()

    if not user:
        user = User(
            email=email,
            name=google_info.get("name"),
            picture_url=google_info.get("picture"),
            google_id=google_info.get("sub"),
        )
        session.add(user)
        await session.flush()

    token = create_jwt_token({"sub": user.email, "name": user.name})

    return TokenResponse(
        access_token=token,
        user={
            "email": user.email,
            "name": user.name,
            "picture_url": user.picture_url,
            "is_admin": user.is_admin,
        },
    )


@router.get("/me")
async def get_me(user: User = Depends(get_current_user)):
    return {
        "email": user.email,
        "name": user.name,
        "picture_url": user.picture_url,
        "is_admin": user.is_admin,
    }
