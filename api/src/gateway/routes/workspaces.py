"""Workspace CRUD routes for multi-tenancy."""

from __future__ import annotations

import re
import uuid

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...db.session import get_session
from ...models.workspace import Workspace
from ...models.workspace_member import WorkspaceMember

router = APIRouter(prefix="/api/v1/workspaces", tags=["workspaces"])


class WorkspaceCreate(BaseModel):
    name: str
    slug: str | None = None


class WorkspaceResponse(BaseModel):
    id: str
    name: str
    slug: str
    owner_id: str
    created_at: str


def _slugify(name: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    return slug or "workspace"


@router.post("", response_model=WorkspaceResponse)
async def create_workspace(
    body: WorkspaceCreate,
    owner_id: str = Query(description="Owner user ID (will come from JWT in production)"),
    session: AsyncSession = Depends(get_session),
):
    """Create a new workspace."""
    slug = body.slug or _slugify(body.name)

    existing = await session.execute(select(Workspace).where(Workspace.slug == slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Workspace slug '{slug}' already exists")

    workspace = Workspace(
        name=body.name,
        slug=slug,
        owner_id=uuid.UUID(owner_id),
    )
    session.add(workspace)
    await session.flush()

    member = WorkspaceMember(
        workspace_id=workspace.id,
        user_id=uuid.UUID(owner_id),
        role="owner",
    )
    session.add(member)
    await session.flush()

    return WorkspaceResponse(
        id=str(workspace.id),
        name=workspace.name,
        slug=workspace.slug,
        owner_id=str(workspace.owner_id),
        created_at=workspace.created_at.isoformat(),
    )


@router.get("", response_model=list[WorkspaceResponse])
async def list_workspaces(
    user_id: str | None = Query(None, description="Filter by user membership"),
    session: AsyncSession = Depends(get_session),
):
    """List workspaces, optionally filtered by user membership."""
    if user_id:
        query = (
            select(Workspace)
            .join(WorkspaceMember, WorkspaceMember.workspace_id == Workspace.id)
            .where(WorkspaceMember.user_id == uuid.UUID(user_id))
        )
    else:
        query = select(Workspace)

    result = await session.execute(query)
    workspaces = result.scalars().all()

    return [
        WorkspaceResponse(
            id=str(ws.id),
            name=ws.name,
            slug=ws.slug,
            owner_id=str(ws.owner_id),
            created_at=ws.created_at.isoformat(),
        )
        for ws in workspaces
    ]


@router.get("/{workspace_id}")
async def get_workspace(
    workspace_id: str,
    session: AsyncSession = Depends(get_session),
):
    """Get workspace details."""
    result = await session.execute(select(Workspace).where(Workspace.id == uuid.UUID(workspace_id)))
    ws = result.scalar_one_or_none()
    if not ws:
        raise HTTPException(status_code=404, detail="Workspace not found")

    members_result = await session.execute(
        select(WorkspaceMember).where(WorkspaceMember.workspace_id == ws.id)
    )
    members = members_result.scalars().all()

    return {
        "id": str(ws.id),
        "name": ws.name,
        "slug": ws.slug,
        "owner_id": str(ws.owner_id),
        "created_at": ws.created_at.isoformat(),
        "members": [{"user_id": str(m.user_id), "role": m.role} for m in members],
    }
