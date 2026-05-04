"""Agent Runner: scans agents/ dir, loads graphs, serves A2A endpoints.

This service runs in its own container, isolated from the database.
"""

from __future__ import annotations

import argparse
import asyncio
import logging
import os
from typing import Any

import uvicorn
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel

from .crypto import content_hash, load_private_key, sign_message
from .discovery import discover_agents, load_agent_graph
from .registrar import register_agent

logger = logging.getLogger(__name__)

app = FastAPI(title="HealthOyster Agent Runner", docs_url=None, redoc_url=None)

LOADED_AGENTS: dict[str, dict[str, Any]] = {}


class TaskRequest(BaseModel):
    task_id: str
    agent_name: str
    input: dict[str, Any]
    trace_context: dict[str, str] | None = None


class TaskResponse(BaseModel):
    task_id: str
    agent_name: str
    output: dict[str, Any]
    content_hash: str
    signature: str


@app.get("/health")
async def health():
    return {
        "status": "healthy",
        "agents_loaded": list(LOADED_AGENTS.keys()),
    }


@app.get("/agents")
async def list_agents():
    return {name: info["card"].to_dict() for name, info in LOADED_AGENTS.items()}


@app.post("/reload")
async def reload_agents():
    """Hot-reload: re-scan agents directory and load new/updated agents."""
    agents_dir = os.environ.get("AGENTS_DIR", "/agents")
    registry_url = os.environ.get("REGISTRY_API_URL", "http://api:8000/api/v1/registry")
    keys_dir = os.environ.get("KEYS_DIR", "/keys")
    runner_host = os.environ.get("RUNNER_HOST", "agent-runner")
    runner_port = os.environ.get("RUNNER_PORT", "8001")

    discovered = discover_agents(agents_dir)
    newly_loaded = []

    for agent_info in discovered:
        name = agent_info["name"]
        if name in LOADED_AGENTS:
            continue
        try:
            graph = load_agent_graph(agent_info["agent_py_path"])
            agent_info["graph"] = graph
            LOADED_AGENTS[name] = agent_info
            newly_loaded.append(name)
            logger.info(f"Hot-loaded agent graph: {name}")
        except Exception as e:
            logger.error(f"Failed to hot-load graph for {name}: {e}")

    for name in newly_loaded:
        info = LOADED_AGENTS[name]
        a2a_endpoint = f"http://{runner_host}:{runner_port}/invoke"
        info["card"].endpoint = a2a_endpoint
        try:
            await register_agent(
                registry_url=registry_url,
                agent_name=name,
                card=info["card"],
                a2a_endpoint=a2a_endpoint,
                keys_dir=keys_dir,
                policy=info.get("policy"),
            )
        except Exception as e:
            logger.error(f"Failed to register hot-loaded {name}: {e}")

    return {
        "status": "reloaded",
        "newly_loaded": newly_loaded,
        "total_agents": list(LOADED_AGENTS.keys()),
    }


@app.post("/invoke", response_model=TaskResponse)
async def invoke_agent(request: TaskRequest):
    if request.agent_name not in LOADED_AGENTS:
        raise HTTPException(
            status_code=404,
            detail=f"Agent '{request.agent_name}' not found",
        )

    agent_info = LOADED_AGENTS[request.agent_name]
    graph = agent_info["graph"]

    try:
        result = await graph.ainvoke(request.input)
    except Exception as e:
        logger.error(f"Agent {request.agent_name} failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))

    result_hash = content_hash(result)

    keys_dir = os.environ.get("KEYS_DIR", "/keys")
    try:
        private_key = load_private_key(f"{keys_dir}/{request.agent_name}/private.pem")
        signature = sign_message(private_key, result)
    except FileNotFoundError:
        signature = "unsigned"
        logger.warning(f"No private key for {request.agent_name}, result unsigned")

    return TaskResponse(
        task_id=request.task_id,
        agent_name=request.agent_name,
        output=result,
        content_hash=result_hash,
        signature=signature,
    )


async def startup():
    agents_dir = os.environ.get("AGENTS_DIR", "/agents")
    registry_url = os.environ.get("REGISTRY_API_URL", "http://api:8000/api/v1/registry")
    keys_dir = os.environ.get("KEYS_DIR", "/keys")
    runner_host = os.environ.get("RUNNER_HOST", "agent-runner")
    runner_port = os.environ.get("RUNNER_PORT", "8001")

    discovered = discover_agents(agents_dir)

    for agent_info in discovered:
        name = agent_info["name"]
        try:
            graph = load_agent_graph(agent_info["agent_py_path"])
            agent_info["graph"] = graph
            LOADED_AGENTS[name] = agent_info
            logger.info(f"Loaded agent graph: {name}")
        except Exception as e:
            logger.error(f"Failed to load graph for {name}: {e}")
            continue

    await asyncio.sleep(2)

    for name, info in LOADED_AGENTS.items():
        a2a_endpoint = f"http://{runner_host}:{runner_port}/invoke"
        info["card"].endpoint = a2a_endpoint
        try:
            await register_agent(
                registry_url=registry_url,
                agent_name=name,
                card=info["card"],
                a2a_endpoint=a2a_endpoint,
                keys_dir=keys_dir,
                policy=info.get("policy"),
            )
        except Exception as e:
            logger.error(f"Failed to register {name}: {e}")


@app.on_event("startup")
async def on_startup():
    await startup()


def main():
    parser = argparse.ArgumentParser(description="HealthOyster Agent Runner")
    parser.add_argument("--host", default="0.0.0.0", help="Host to bind")
    parser.add_argument("--port", type=int, default=8001, help="Port to bind")
    args = parser.parse_args()

    logging.basicConfig(
        level=os.environ.get("LOG_LEVEL", "INFO"),
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    uvicorn.run(app, host=args.host, port=args.port)


if __name__ == "__main__":
    main()
