"""Registers discovered agents with the central registry via REST API."""

from __future__ import annotations

import logging
from typing import Any

import httpx

from .base_agent import AgentCard
from .crypto import get_public_key_pem, load_private_key

logger = logging.getLogger(__name__)


async def register_agent(
    registry_url: str,
    agent_name: str,
    card: AgentCard,
    a2a_endpoint: str,
    keys_dir: str = "/keys",
    policy: dict[str, Any] | None = None,
) -> bool:
    """Register an agent with the central registry."""
    try:
        private_key = load_private_key(f"{keys_dir}/{agent_name}/private.pem")
        public_key_pem = get_public_key_pem(private_key)
    except FileNotFoundError:
        logger.warning(f"No keys found for {agent_name}, registering without crypto")
        public_key_pem = None

    payload = {
        "name": agent_name,
        "description": card.description,
        "version": card.version,
        "a2a_endpoint": a2a_endpoint,
        "public_key": public_key_pem,
        "agent_card": card.to_dict(),
        "policy": policy,
    }

    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"{registry_url}/register",
                json=payload,
                timeout=10.0,
            )
            if response.status_code in (200, 201):
                logger.info(f"Registered agent: {agent_name}")
                return True
            else:
                logger.error(
                    f"Registry rejected {agent_name}: {response.status_code} {response.text}"
                )
                return False
        except httpx.RequestError as e:
            logger.error(f"Failed to register {agent_name}: {e}")
            return False


async def deregister_agent(registry_url: str, agent_name: str) -> bool:
    async with httpx.AsyncClient() as client:
        try:
            response = await client.delete(
                f"{registry_url}/agents/{agent_name}",
                timeout=10.0,
            )
            return response.status_code in (200, 204)
        except httpx.RequestError as e:
            logger.error(f"Failed to deregister {agent_name}: {e}")
            return False
