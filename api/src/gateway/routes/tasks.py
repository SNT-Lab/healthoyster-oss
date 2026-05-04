"""Task submission and tracking routes."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from ...db.session import get_session
from ...models.task_record import TaskRecord
from ...orchestrator.graph import orchestrator_graph

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])


class TaskSubmission(BaseModel):
    task: str | None = None
    agent: str | None = None
    input: dict[str, Any] = Field(default_factory=dict)
    workspace_id: str | None = None
    pipeline_id: str | None = None
    pipeline_name: str | None = None


class TaskResult(BaseModel):
    task_id: str
    status: str
    agent: str | None = None
    output: dict[str, Any] | None = None
    error: str | None = None
    audit_log_ids: list[str] = Field(default_factory=list)


class TaskRecordOut(BaseModel):
    id: str
    task_id: str
    agent_name: str
    status: str
    input_summary: str | None
    output: dict[str, Any] | None
    error: str | None
    audit_log_ids: list[str]
    pipeline_id: str | None
    pipeline_name: str | None
    created_at: str

    model_config = {"from_attributes": True}


@router.post("", response_model=TaskResult)
async def submit_task(body: TaskSubmission, db: AsyncSession = Depends(get_session)):
    """Submit a task for agent processing via the orchestrator."""
    task_id = str(uuid.uuid4())

    task_input = body.input.copy()
    if body.task:
        task_input["task"] = body.task

    initial_state = {
        "task_id": task_id,
        "input": task_input,
        "target_agent": body.agent,
        "compliance_verdict": "pending",
        "compliance_reason": "",
        "agent_output": None,
        "agent_signature": None,
        "agent_content_hash": None,
        "error": None,
        "status": "received",
        "audit_log_ids": [],
        "trace_context": {},
        "workspace_id": body.workspace_id,
    }

    error_msg: str | None = None
    result: dict[str, Any] = {}
    try:
        result = await orchestrator_graph.ainvoke(initial_state)
    except Exception as e:
        error_msg = f"Orchestration error: {e}"
        result = {
            "status": "error",
            "resolved_agent": body.agent,
            "agent_output": None,
            "audit_log_ids": [],
        }

    # Build a short human-readable summary of the input
    study_id = task_input.get("study_id", "")
    task_label = body.task or (body.agent or "unknown")
    input_summary = f"{task_label}" + (f" | study: {study_id}" if study_id else "")

    record = TaskRecord(
        task_id=task_id,
        agent_name=result.get("resolved_agent") or body.agent or "unknown",
        status=result.get("status", "error") if not error_msg else "error",
        input_summary=input_summary,
        output=result.get("agent_output"),
        error=error_msg or result.get("error"),
        audit_log_ids=result.get("audit_log_ids", []),
        pipeline_id=uuid.UUID(body.pipeline_id) if body.pipeline_id else None,
        pipeline_name=body.pipeline_name,
        workspace_id=uuid.UUID(body.workspace_id) if body.workspace_id else None,
    )
    db.add(record)
    await db.commit()

    if error_msg:
        raise HTTPException(status_code=500, detail=error_msg)

    return TaskResult(
        task_id=task_id,
        status=result.get("status", "unknown"),
        agent=result.get("resolved_agent"),
        output=result.get("agent_output"),
        error=result.get("error"),
        audit_log_ids=result.get("audit_log_ids", []),
    )


@router.get("", response_model=list[TaskRecordOut])
async def list_tasks(
    limit: int = Query(50, ge=1, le=200),
    pipeline_id: str | None = Query(None),
    db: AsyncSession = Depends(get_session),
):
    """Return recent task records, newest first. Optionally filter by pipeline_id."""
    stmt = select(TaskRecord).order_by(desc(TaskRecord.created_at)).limit(limit)
    if pipeline_id:
        try:
            pid = uuid.UUID(pipeline_id)
            stmt = stmt.where(TaskRecord.pipeline_id == pid)
        except ValueError:
            pass
    rows = (await db.execute(stmt)).scalars().all()
    return [
        TaskRecordOut(
            id=str(r.id),
            task_id=r.task_id,
            agent_name=r.agent_name,
            status=r.status,
            input_summary=r.input_summary,
            output=r.output,
            error=r.error,
            audit_log_ids=r.audit_log_ids or [],
            pipeline_id=str(r.pipeline_id) if r.pipeline_id else None,
            pipeline_name=r.pipeline_name,
            created_at=r.created_at.isoformat(),
        )
        for r in rows
    ]
