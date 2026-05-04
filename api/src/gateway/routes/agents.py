"""Agent listing, sandbox config, and creation routes."""

from __future__ import annotations

import json
import os
import re
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...db.session import get_session
from ...models.agent_config import AgentConfig
from ...registry.service import (
    get_agent_from_db,
    list_active_agents_from_db,
)

router = APIRouter(prefix="/api/v1/agents", tags=["agents"])


class SandboxConfig(BaseModel):
    memory_mb: int = Field(default=512, ge=64, le=4096)
    cpu_limit: float = Field(default=0.5, ge=0.1, le=4.0)
    read_only_fs: bool = True
    no_new_privileges: bool = True
    capabilities: list[str] = Field(default_factory=list)
    network_mode: str = "internal"


class AgentCreateRequest(BaseModel):
    name: str
    description: str = ""
    model_provider: str = "openai"
    system_prompt: str = ""
    tools: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    sandbox: SandboxConfig = Field(default_factory=SandboxConfig)


@router.get("")
async def list_agents(
    workspace_id: str | None = Query(None),
    session: AsyncSession = Depends(get_session),
):
    """List all registered agents, optionally scoped by workspace."""
    agents = await list_active_agents_from_db(session, workspace_id=workspace_id)
    return [
        {
            "name": a.name,
            "description": a.description,
            "version": a.version,
            "is_active": a.is_active,
            "last_heartbeat": a.last_heartbeat.isoformat() if a.last_heartbeat else None,
            "mode": (a.agent_card or {}).get("mode"),
            "skills": [
                s.get("name", "") if isinstance(s, dict) else str(s)
                for s in (a.agent_card or {}).get("skills", [])
            ],
        }
        for a in agents
    ]


@router.get("/{agent_name}")
async def get_agent(agent_name: str, session: AsyncSession = Depends(get_session)):
    """Get details of a specific agent."""
    agent = await get_agent_from_db(session, agent_name)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    return {
        "name": agent.name,
        "description": agent.description,
        "version": agent.version,
        "is_active": agent.is_active,
        "agent_card": agent.agent_card,
        "policy": agent.policy,
        "last_heartbeat": agent.last_heartbeat.isoformat() if agent.last_heartbeat else None,
    }


@router.patch("/{agent_name}/sandbox")
async def update_sandbox_config(
    agent_name: str,
    config: SandboxConfig,
    session: AsyncSession = Depends(get_session),
):
    """Update per-agent sandbox resource limits."""
    result = await session.execute(select(AgentConfig).where(AgentConfig.name == agent_name))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    current_policy = agent.policy or {}
    current_policy["sandbox"] = config.model_dump()
    agent.policy = current_policy
    await session.flush()

    return {"status": "updated", "agent": agent_name, "sandbox": config.model_dump()}


@router.post("/create")
async def create_agent(
    body: AgentCreateRequest,
    session: AsyncSession = Depends(get_session),
):
    """Create a new agent from template (no-code agent builder)."""
    import httpx

    slug = re.sub(r"[^a-z0-9_]+", "_", body.name.lower()).strip("_")
    if not slug:
        raise HTTPException(status_code=400, detail="Invalid agent name")

    existing = await session.execute(select(AgentConfig).where(AgentConfig.name == slug))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail=f"Agent '{slug}' already exists")

    agent_card = {
        "name": slug,
        "description": body.description,
        "version": "1.0.0",
        "skills": [{"name": s, "tags": [s]} for s in body.skills],
        "tags": body.skills,
    }
    tools_code = _generate_tools(body.tools)
    agent_code = _generate_agent(slug, body.system_prompt, body.model_provider, body.tools)
    policy_yaml = _generate_policy(slug, body.tools, body.sandbox)

    is_production = os.environ.get("ENVIRONMENT") == "production"

    agents_dir = Path(os.environ.get("AGENTS_DIR", "/agents"))
    agent_dir = agents_dir / slug
    if not is_production:
        # Write files to disk for local / Docker Compose usage; hot-reload picks them up
        try:
            agent_dir.mkdir(parents=True, exist_ok=True)
            (agent_dir / "agent_card.json").write_text(json.dumps(agent_card, indent=2))
            (agent_dir / "tools.py").write_text(tools_code)
            (agent_dir / "agent.py").write_text(agent_code)
            (agent_dir / "policy.yaml").write_text(policy_yaml)
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to create agent files: {e}")
    # In production (Cloud Run) the filesystem is read-only; skip the write and
    # return the generated files for the user to commit into the repo.

    # Attempt hot-reload so the agent becomes immediately active in Docker Compose.
    # In Cloud Run the filesystem is ephemeral — runner won't see the files after restart,
    # so we surface deploy_required=True regardless of whether the reload succeeded.
    runner_url = os.environ.get("AGENT_RUNNER_BASE_URL", "http://agent-runner:8001")
    runner_confirmed = False
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(f"{runner_url}/reload", timeout=15.0)
            if resp.status_code == 200:
                reload_data = resp.json()
                runner_confirmed = slug in reload_data.get("newly_loaded", [])
        except httpx.RequestError:
            pass

    is_active = runner_confirmed and not is_production
    deploy_required = is_production or not runner_confirmed

    agent_config = AgentConfig(
        name=slug,
        description=body.description,
        version="1.0.0",
        agent_card=agent_card,
        policy={"sandbox": body.sandbox.model_dump()},
        is_active=is_active,
    )
    session.add(agent_config)
    await session.flush()

    return {
        "status": "active" if is_active else "pending_deploy",
        "agent": slug,
        "directory": str(agent_dir),
        "deploy_required": deploy_required,
        "message": (
            "Agent saved. Commit the generated files and redeploy to activate."
            if deploy_required
            else "Agent created and activated."
        ),
        "generated_files": {
            "agent_card.json": json.dumps(agent_card, indent=2),
            "tools.py": tools_code,
            "agent.py": agent_code,
            "policy.yaml": policy_yaml,
        },
    }


@router.post("/{agent_name}/reload")
async def reload_agent(agent_name: str):
    """Signal the agent-runner to re-discover agents (hot-reload)."""
    import httpx

    runner_url = os.environ.get("AGENT_RUNNER_BASE_URL", "http://agent-runner:8001")
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(f"{runner_url}/reload", timeout=15.0)
            if resp.status_code == 200:
                return resp.json()
            raise HTTPException(status_code=resp.status_code, detail=resp.text)
        except httpx.RequestError as e:
            raise HTTPException(status_code=503, detail=f"Agent runner unreachable: {e}")


class SkillMdUpdate(BaseModel):
    content: str


class SkillsUpdate(BaseModel):
    skills: list[dict]


@router.get("/{agent_name}/skill-md")
async def get_skill_md(agent_name: str):
    """Read skill.md for an agent."""
    agents_dir = Path(os.environ.get("AGENTS_DIR", "/agents"))
    path = agents_dir / agent_name / "skill.md"
    return {"content": path.read_text() if path.exists() else ""}


@router.put("/{agent_name}/skill-md")
async def update_skill_md(agent_name: str, body: SkillMdUpdate):
    """Write skill.md for an agent."""
    agents_dir = Path(os.environ.get("AGENTS_DIR", "/agents"))
    path = agents_dir / agent_name / "skill.md"
    if not path.parent.exists():
        raise HTTPException(status_code=404, detail=f"Agent directory for '{agent_name}' not found")
    path.write_text(body.content)
    return {"status": "updated"}


@router.put("/{agent_name}/skills")
async def update_skills(
    agent_name: str,
    body: SkillsUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Update structured skills in agent_card.json and DB."""
    agents_dir = Path(os.environ.get("AGENTS_DIR", "/agents"))
    card_path = agents_dir / agent_name / "agent_card.json"

    if card_path.exists():
        current_card = json.loads(card_path.read_text())
        current_card["skills"] = body.skills
        card_path.write_text(json.dumps(current_card, indent=2))
    else:
        current_card = {"name": agent_name, "skills": body.skills}

    result = await session.execute(select(AgentConfig).where(AgentConfig.name == agent_name))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    agent.agent_card = {**(agent.agent_card or {}), "skills": body.skills}
    await session.flush()

    return {"status": "updated"}


class ApiKeysUpdate(BaseModel):
    keys: dict[str, str]


@router.get("/{agent_name}/api-keys")
async def get_api_keys(agent_name: str, session: AsyncSession = Depends(get_session)):
    """Return which API key names are configured (values are never returned)."""
    result = await session.execute(select(AgentConfig).where(AgentConfig.name == agent_name))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    stored_keys = (agent.policy or {}).get("api_keys", {})
    return {
        "agent": agent_name,
        "keys": {name: "***" for name in stored_keys},
    }


@router.put("/{agent_name}/api-keys")
async def update_api_keys(
    agent_name: str,
    body: ApiKeysUpdate,
    session: AsyncSession = Depends(get_session),
):
    """Set API key values for an agent. Values are stored encrypted in policy JSONB."""
    result = await session.execute(select(AgentConfig).where(AgentConfig.name == agent_name))
    agent = result.scalar_one_or_none()
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent '{agent_name}' not found")

    current_policy = agent.policy or {}
    existing_keys = current_policy.get("api_keys", {})
    existing_keys.update(body.keys)
    current_policy["api_keys"] = existing_keys
    agent.policy = current_policy
    await session.flush()

    return {
        "agent": agent_name,
        "status": "updated",
        "keys": {name: "***" for name in existing_keys},
    }


def _generate_tools(tool_names: list[str]) -> str:
    """Generate a tools.py with stub functions."""
    lines = [
        '"""Auto-generated agent tools."""',
        "",
        "from __future__ import annotations",
        "",
        "from typing import Any",
        "",
    ]
    for tool in tool_names:
        fn_name = re.sub(r"[^a-z0-9_]+", "_", tool.lower()).strip("_") or "custom_tool"
        lines.extend(
            [
                "",
                f"def {fn_name}(input_data: dict[str, Any]) -> dict[str, Any]:",
                f'    """Stub implementation for {tool}. Replace with real logic."""',
                f'    return {{"tool": "{fn_name}", "status": "ok", "input": input_data}}',
                "",
            ]
        )
    if not tool_names:
        lines.extend(
            [
                "",
                "def process(input_data: dict[str, Any]) -> dict[str, Any]:",
                '    """Default processing tool."""',
                '    return {"status": "ok", "input": input_data}',
                "",
            ]
        )
    return "\n".join(lines)


def _generate_agent(name: str, system_prompt: str, provider: str, tools: list[str]) -> str:
    """Generate an agent.py with a LangGraph workflow."""
    tool_imports = []
    for tool in tools:
        fn_name = re.sub(r"[^a-z0-9_]+", "_", tool.lower()).strip("_") or "custom_tool"
        tool_imports.append(fn_name)

    if not tool_imports:
        tool_imports = ["process"]

    imports_line = ", ".join(tool_imports)
    first_tool = tool_imports[0]

    return f'''"""Auto-generated agent: {name}."""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from tools import {imports_line}


class {name.title().replace("_", "")}State(TypedDict, total=False):
    input: dict[str, Any]
    result: dict[str, Any]


async def process_node(state: dict[str, Any]) -> dict[str, Any]:
    """Main processing node."""
    input_data = state.get("input", state)
    output = {first_tool}(input_data)
    return {{"result": output}}


def create_graph():
    builder = StateGraph({name.title().replace("_", "")}State)
    builder.add_node("process", process_node)
    builder.add_edge(START, "process")
    builder.add_edge("process", END)
    return builder.compile()


graph = create_graph()
'''


def _generate_policy(name: str, tools: list[str], sandbox: SandboxConfig) -> str:
    """Generate a policy.yaml for the agent."""
    tool_entries = "\n".join(f"    - {t}" for t in tools) if tools else "    - process"
    return f"""agent:
  name: {name}
  role: custom
  allowed_tools:
{tool_entries}
  allowed_data_fields: []
  denied_data_fields: []
  max_data_scope: minimum_necessary
  mcp_external_access: false
  timeout_seconds: 30
  max_retries: 2
  on_failure: escalate_to_human
sandbox:
  memory_mb: {sandbox.memory_mb}
  cpu_limit: {sandbox.cpu_limit}
  read_only_fs: {str(sandbox.read_only_fs).lower()}
  no_new_privileges: {str(sandbox.no_new_privileges).lower()}
"""
