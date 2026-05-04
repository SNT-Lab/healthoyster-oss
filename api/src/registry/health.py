"""Health-check pings to agent A2A endpoints."""

from __future__ import annotations

import logging

import httpx

from .service import get_in_memory_registry

logger = logging.getLogger(__name__)


async def check_agent_health(name: str, endpoint: str) -> bool:
    health_url = endpoint.rsplit("/", 1)[0] + "/health"
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(health_url, timeout=5.0)
            return resp.status_code == 200
        except httpx.RequestError:
            logger.warning(f"Agent {name} health check failed: {health_url}")
            return False


async def run_health_checks() -> dict[str, bool]:
    registry = get_in_memory_registry()
    results = {}

    tasks = []
    for name, data in registry.items():
        endpoint = data.get("a2a_endpoint", "")
        if endpoint:
            tasks.append((name, check_agent_health(name, endpoint)))

    for name, coro in tasks:
        results[name] = await coro

    return results
