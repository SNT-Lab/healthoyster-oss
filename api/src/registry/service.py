"""Agent Registry: maintains an index of registered agents.

Receives Agent Card registrations from the agent-runner,
stores them in memory + DB, exposes query API for the orchestrator.
"""

from __future__ import annotations

import logging
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..models.agent_config import AgentConfig

logger = logging.getLogger(__name__)

_REGISTRY: dict[str, dict[str, Any]] = {}


def get_in_memory_registry() -> dict[str, dict[str, Any]]:
    return _REGISTRY


async def register_agent_in_db(
    session: AsyncSession,
    name: str,
    description: str | None,
    version: str,
    a2a_endpoint: str,
    public_key: str | None,
    agent_card: dict[str, Any] | None,
    policy: dict[str, Any] | None,
) -> AgentConfig:
    result = await session.execute(select(AgentConfig).where(AgentConfig.name == name))
    existing = result.scalar_one_or_none()

    if existing:
        existing.description = description
        existing.version = version
        existing.a2a_endpoint = a2a_endpoint
        existing.public_key = public_key
        existing.agent_card = agent_card
        existing.policy = policy
        existing.is_active = True
        existing.last_heartbeat = datetime.now(timezone.utc)
        await session.flush()
        return existing

    agent = AgentConfig(
        name=name,
        description=description,
        version=version,
        a2a_endpoint=a2a_endpoint,
        public_key=public_key,
        agent_card=agent_card,
        policy=policy,
        is_active=True,
        last_heartbeat=datetime.now(timezone.utc),
    )
    session.add(agent)
    await session.flush()
    return agent


async def deactivate_agent_in_db(session: AsyncSession, name: str) -> bool:
    result = await session.execute(
        update(AgentConfig).where(AgentConfig.name == name).values(is_active=False)
    )
    return result.rowcount > 0


async def list_active_agents_from_db(
    session: AsyncSession,
    workspace_id: str | None = None,
) -> list[AgentConfig]:
    query = select(AgentConfig).where(AgentConfig.is_active.is_(True))
    if workspace_id:
        query = query.where(AgentConfig.workspace_id == workspace_id)
    result = await session.execute(query)
    return list(result.scalars().all())


async def get_agent_from_db(session: AsyncSession, name: str) -> AgentConfig | None:
    result = await session.execute(select(AgentConfig).where(AgentConfig.name == name))
    return result.scalar_one_or_none()


async def update_heartbeat(session: AsyncSession, name: str) -> None:
    await session.execute(
        update(AgentConfig)
        .where(AgentConfig.name == name)
        .values(last_heartbeat=datetime.now(timezone.utc))
    )


def register_agent_in_memory(name: str, data: dict[str, Any]) -> None:
    _REGISTRY[name] = {
        **data,
        "registered_at": datetime.now(timezone.utc).isoformat(),
    }
    logger.info(f"Agent registered in memory: {name}")


def deregister_agent_from_memory(name: str) -> bool:
    if name in _REGISTRY:
        del _REGISTRY[name]
        logger.info(f"Agent deregistered from memory: {name}")
        return True
    return False


def find_agent_by_skill(skill_name: str) -> list[str]:
    """Find agents that have a given skill."""
    matches = []
    for name, data in _REGISTRY.items():
        card = data.get("agent_card", {})
        skills = card.get("skills", [])
        for skill in skills:
            if skill.get("name") == skill_name or skill_name in skill.get("tags", []):
                matches.append(name)
                break
    return matches
