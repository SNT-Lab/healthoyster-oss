"""Main LangGraph orchestration graph.

Fixed structure:
  receive_task -> resolve_agent -> compliance_check -> dispatch ->
  collect_result -> compliance_log -> return

All inter-agent communication is mediated by this orchestrator.
"""

from __future__ import annotations

import logging
import os
from typing import Any

import httpx
from langgraph.graph import END, START, StateGraph
from sqlalchemy import select

from ..db.session import _get_session_factory
from ..models.agent_config import AgentConfig
from .router import resolve_agent_with_reasoning
from .state import TaskState

# re-export for type checking
__all__ = ["orchestrator_graph", "build_orchestrator_graph"]

logger = logging.getLogger(__name__)


async def receive_task(state: dict[str, Any]) -> dict[str, Any]:
    """Entry node: validate and normalize the incoming task."""
    logger.info(f"Received task: {state.get('task_id', 'unknown')}")
    return {"status": "received"}


async def resolve_agent_node(state: dict[str, Any]) -> dict[str, Any]:
    """Resolve which agent should handle the task, with full audit trail."""
    target = state.get("target_agent")
    task_input = state.get("input", {})

    agent, reasoning = resolve_agent_with_reasoning(target, task_input)

    logger.info(
        f"Routing decision: strategy={reasoning.get('strategy')} "
        f"selected={agent} reason={reasoning.get('reason', reasoning.get('llm_reason', ''))}"
    )

    if agent is None:
        return {
            "status": "failed",
            "error": "No suitable agent found for this task",
        }

    return {"resolved_agent": agent, "status": "resolved"}


async def compliance_check_node(state: dict[str, Any]) -> dict[str, Any]:
    """Pre-flight compliance check before dispatching to agent."""
    agent_name = state.get("resolved_agent")
    task_id = state.get("task_id")

    if not agent_name:
        return {"compliance_verdict": "denied", "compliance_reason": "No agent resolved"}

    compliance_url = os.environ.get("COMPLIANCE_AGENT_BASE_URL", "http://compliance-agent:8002")

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(
                f"{compliance_url}/check",
                json={
                    "agent_name": agent_name,
                    "task_id": task_id,
                    "action": "task_dispatch",
                    "data_fields": list(state.get("input", {}).keys()),
                    "workspace_id": state.get("workspace_id"),
                },
                timeout=10.0,
            )

            if resp.status_code == 200:
                result = resp.json()
                verdict = "allowed" if result["allowed"] else "denied"
                new_ids = [result["audit_log_id"]] if result.get("audit_log_id") else []
                return {
                    "compliance_verdict": verdict,
                    "compliance_reason": result["reason"],
                    "status": "checking",
                    "audit_log_ids": new_ids,
                }
            else:
                logger.error(f"Compliance check failed: {resp.status_code}")
                return {
                    "compliance_verdict": "denied",
                    "compliance_reason": f"Compliance service error: {resp.status_code}",
                }
        except httpx.RequestError as e:
            logger.error(f"Cannot reach compliance agent: {e}")
            return {
                "compliance_verdict": "denied",
                "compliance_reason": f"Compliance agent unreachable: {e}",
            }


def should_dispatch(state: dict[str, Any]) -> str:
    """Conditional edge: dispatch or deny based on compliance verdict."""
    if state.get("compliance_verdict") == "allowed":
        return "dispatch"
    return "denied"


async def dispatch_node(state: dict[str, Any]) -> dict[str, Any]:
    """Dispatch the task to the resolved agent via the agent-runner."""
    agent_name = state.get("resolved_agent")
    task_id = state.get("task_id")
    task_input = state.get("input", {}).copy()

    # Inject per-agent API keys so tools.py can read state["__api_keys__"]
    try:
        async with _get_session_factory()() as session:
            result = await session.execute(
                select(AgentConfig).where(AgentConfig.name == agent_name)
            )
            agent_cfg = result.scalar_one_or_none()
            if agent_cfg and agent_cfg.policy:
                api_keys = agent_cfg.policy.get("api_keys", {})
                if api_keys:
                    task_input["__api_keys__"] = api_keys
    except Exception as e:
        logger.warning(f"Could not inject api_keys for {agent_name}: {e}")

    runner_url = os.environ.get("AGENT_RUNNER_BASE_URL", "http://agent-runner:8001")

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(
                f"{runner_url}/invoke",
                json={
                    "task_id": task_id,
                    "agent_name": agent_name,
                    "input": task_input,
                },
                timeout=120.0,
            )

            if resp.status_code == 200:
                result = resp.json()
                return {
                    "agent_output": result.get("output"),
                    "agent_signature": result.get("signature"),
                    "agent_content_hash": result.get("content_hash"),
                    "status": "dispatched",
                }
            else:
                return {
                    "status": "failed",
                    "error": f"Agent runner error: {resp.status_code} - {resp.text}",
                }
        except httpx.RequestError as e:
            return {
                "status": "failed",
                "error": f"Agent runner unreachable: {e}",
            }


async def collect_result_node(state: dict[str, Any]) -> dict[str, Any]:
    """Collect and validate the agent's result."""
    if state.get("status") == "failed":
        return {}

    return {"status": "completed"}


async def compliance_log_node(state: dict[str, Any]) -> dict[str, Any]:
    """Post-execution compliance log."""
    compliance_url = os.environ.get("COMPLIANCE_AGENT_BASE_URL", "http://compliance-agent:8002")

    verdict = "allowed" if state.get("status") == "completed" else "error"

    async with httpx.AsyncClient() as client:
        try:
            resp = await client.post(
                f"{compliance_url}/audit",
                json={
                    "source_agent": state.get("resolved_agent", "unknown"),
                    "task_id": state.get("task_id"),
                    "action": "task_completed",
                    "verdict": verdict,
                    "workspace_id": state.get("workspace_id"),
                    "details": {
                        "content_hash": state.get("agent_content_hash"),
                        "has_output": state.get("agent_output") is not None,
                        "error": state.get("error"),
                    },
                },
                timeout=10.0,
            )
            if resp.status_code == 200:
                result = resp.json()
                new_ids = [result["audit_log_id"]] if result.get("audit_log_id") else []
                return {"audit_log_ids": new_ids}
        except httpx.RequestError as e:
            logger.error(f"Failed to log completion: {e}")
            return {"status": "completed_no_audit"}

    return {}


async def denied_node(state: dict[str, Any]) -> dict[str, Any]:
    """Handle denied tasks."""
    return {
        "status": "denied",
        "error": state.get("compliance_reason", "Policy violation"),
    }


def build_orchestrator_graph() -> StateGraph:
    """Build the main orchestration graph."""
    builder = StateGraph(TaskState)

    builder.add_node("receive_task", receive_task)
    builder.add_node("resolve_agent", resolve_agent_node)
    builder.add_node("compliance_check", compliance_check_node)
    builder.add_node("dispatch", dispatch_node)
    builder.add_node("collect_result", collect_result_node)
    builder.add_node("compliance_log", compliance_log_node)
    builder.add_node("denied", denied_node)

    builder.add_edge(START, "receive_task")
    builder.add_edge("receive_task", "resolve_agent")
    builder.add_edge("resolve_agent", "compliance_check")
    builder.add_conditional_edges(
        "compliance_check",
        should_dispatch,
        {"dispatch": "dispatch", "denied": "denied"},
    )
    builder.add_edge("dispatch", "collect_result")
    builder.add_edge("collect_result", "compliance_log")
    builder.add_edge("compliance_log", END)
    builder.add_edge("denied", "compliance_log")

    return builder


orchestrator_graph = build_orchestrator_graph().compile()
