"""Orchestrator state definition for the LangGraph graph."""

from __future__ import annotations

import operator
from typing import Annotated, Any, TypedDict


class TaskState(TypedDict, total=False):
    """State flowing through the orchestration graph.

    Uses TypedDict so LangGraph knows how to merge partial updates from nodes.
    The audit_log_ids field uses operator.add to accumulate IDs across nodes.
    """

    task_id: str
    input: dict[str, Any]
    target_agent: str | None
    resolved_agent: str | None
    compliance_verdict: str
    compliance_reason: str
    agent_output: dict[str, Any] | None
    agent_signature: str | None
    agent_content_hash: str | None
    error: str | None
    status: str
    audit_log_ids: Annotated[list[str], operator.add]
    trace_context: dict[str, str]
    workspace_id: str | None
