"""Internal registry endpoints (called by the agent-runner, not end users)."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from ...db.session import get_session
from ...registry.service import (
    deactivate_agent_in_db,
    deregister_agent_from_memory,
    register_agent_in_db,
    register_agent_in_memory,
)

router = APIRouter(prefix="/api/v1/registry", tags=["registry"])


class AgentRegistration(BaseModel):
    name: str
    description: str | None = None
    version: str = "1.0.0"
    a2a_endpoint: str
    public_key: str | None = None
    agent_card: dict[str, Any] | None = None
    policy: dict[str, Any] | None = None


@router.post("/register")
async def register_agent(
    body: AgentRegistration,
    session: AsyncSession = Depends(get_session),
):
    """Register an agent (called by agent-runner on startup)."""
    agent = await register_agent_in_db(
        session=session,
        name=body.name,
        description=body.description,
        version=body.version,
        a2a_endpoint=body.a2a_endpoint,
        public_key=body.public_key,
        agent_card=body.agent_card,
        policy=body.policy,
    )

    register_agent_in_memory(
        body.name,
        {
            "a2a_endpoint": body.a2a_endpoint,
            "agent_card": body.agent_card or {},
            "policy": body.policy,
            "public_key": body.public_key,
        },
    )

    return {"status": "registered", "name": body.name, "id": str(agent.id)}


@router.delete("/agents/{agent_name}")
async def deregister_agent(
    agent_name: str,
    session: AsyncSession = Depends(get_session),
):
    """Deregister an agent."""
    await deactivate_agent_in_db(session, agent_name)
    deregister_agent_from_memory(agent_name)
    return {"status": "deregistered", "name": agent_name}
