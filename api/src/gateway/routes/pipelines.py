"""Pipeline CRUD and execution routes."""

from __future__ import annotations

import uuid
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from ...db.session import get_session
from ...models.pipeline import Pipeline
from ...orchestrator.graph import orchestrator_graph

router = APIRouter(prefix="/api/v1/pipelines", tags=["pipelines"])


class PipelineStepSchema(BaseModel):
    id: str
    agent_name: str
    label: str
    position_x: float
    position_y: float


class PipelineEdgeSchema(BaseModel):
    id: str
    source_step_id: str
    target_step_id: str


class PipelineCreateRequest(BaseModel):
    name: str
    description: str = ""
    workspace_id: str | None = None
    steps: list[PipelineStepSchema] = []
    edges: list[PipelineEdgeSchema] = []


class PipelineResponse(BaseModel):
    id: str
    name: str
    description: str | None
    workspace_id: str | None
    steps: list[dict]
    edges: list[dict]
    is_active: bool
    created_at: str
    updated_at: str


def _to_response(p: Pipeline) -> PipelineResponse:
    return PipelineResponse(
        id=str(p.id),
        name=p.name,
        description=p.description,
        workspace_id=str(p.workspace_id) if p.workspace_id else None,
        steps=p.steps or [],
        edges=p.edges or [],
        is_active=p.is_active,
        created_at=p.created_at.isoformat(),
        updated_at=p.updated_at.isoformat(),
    )


@router.get("", response_model=list[PipelineResponse])
async def list_pipelines(
    workspace_id: str | None = Query(None),
    session: AsyncSession = Depends(get_session),
):
    query = select(Pipeline).where(Pipeline.is_active == True)  # noqa: E712
    if workspace_id:
        query = query.where(Pipeline.workspace_id == uuid.UUID(workspace_id))
    result = await session.execute(query)
    return [_to_response(p) for p in result.scalars().all()]


@router.post("", response_model=PipelineResponse)
async def create_pipeline(
    body: PipelineCreateRequest,
    session: AsyncSession = Depends(get_session),
):
    pipeline = Pipeline(
        name=body.name,
        description=body.description or None,
        workspace_id=uuid.UUID(body.workspace_id) if body.workspace_id else None,
        steps=[s.model_dump() for s in body.steps],
        edges=[e.model_dump() for e in body.edges],
    )
    session.add(pipeline)
    await session.flush()
    return _to_response(pipeline)


@router.get("/{pipeline_id}", response_model=PipelineResponse)
async def get_pipeline(pipeline_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Pipeline).where(Pipeline.id == uuid.UUID(pipeline_id)))
    pipeline = result.scalar_one_or_none()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    return _to_response(pipeline)


@router.put("/{pipeline_id}", response_model=PipelineResponse)
async def update_pipeline(
    pipeline_id: str,
    body: PipelineCreateRequest,
    session: AsyncSession = Depends(get_session),
):
    result = await session.execute(select(Pipeline).where(Pipeline.id == uuid.UUID(pipeline_id)))
    pipeline = result.scalar_one_or_none()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    pipeline.name = body.name
    pipeline.description = body.description or None
    pipeline.workspace_id = uuid.UUID(body.workspace_id) if body.workspace_id else None
    pipeline.steps = [s.model_dump() for s in body.steps]
    pipeline.edges = [e.model_dump() for e in body.edges]
    flag_modified(pipeline, "steps")
    flag_modified(pipeline, "edges")
    await session.flush()
    await session.refresh(pipeline)
    return _to_response(pipeline)


@router.delete("/{pipeline_id}")
async def delete_pipeline(pipeline_id: str, session: AsyncSession = Depends(get_session)):
    result = await session.execute(select(Pipeline).where(Pipeline.id == uuid.UUID(pipeline_id)))
    pipeline = result.scalar_one_or_none()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")
    pipeline.is_active = False
    await session.flush()
    return {"status": "deleted"}


class RunPipelineRequest(BaseModel):
    task: str = ""


@router.post("/{pipeline_id}/run")
async def run_pipeline(
    pipeline_id: str,
    body: RunPipelineRequest = RunPipelineRequest(),
    session: AsyncSession = Depends(get_session),
):
    """Execute a pipeline by running each step in topological order."""
    result = await session.execute(select(Pipeline).where(Pipeline.id == uuid.UUID(pipeline_id)))
    pipeline = result.scalar_one_or_none()
    if not pipeline:
        raise HTTPException(status_code=404, detail="Pipeline not found")

    steps = pipeline.steps or []
    edges = pipeline.edges or []

    if not steps:
        return {"results": []}

    # Topological sort via Kahn's algorithm
    incoming: dict[str, int] = {s["id"]: 0 for s in steps}
    adjacency: dict[str, list[str]] = {s["id"]: [] for s in steps}
    for edge in edges:
        src = edge["source_step_id"]
        tgt = edge["target_step_id"]
        if src in adjacency:
            adjacency[src].append(tgt)
        if tgt in incoming:
            incoming[tgt] += 1

    queue = [sid for sid, cnt in incoming.items() if cnt == 0]
    ordered_ids: list[str] = []
    while queue:
        node = queue.pop(0)
        ordered_ids.append(node)
        for neighbor in adjacency.get(node, []):
            incoming[neighbor] -= 1
            if incoming[neighbor] == 0:
                queue.append(neighbor)

    step_map = {s["id"]: s for s in steps}
    results: list[dict[str, Any]] = []
    previous_output: dict[str, Any] | None = None

    for step_id in ordered_ids:
        step = step_map.get(step_id)
        if not step:
            continue

        task_input: dict[str, Any] = {"task": body.task}
        if previous_output:
            task_input["context"] = previous_output

        initial_state = {
            "task_id": str(uuid.uuid4()),
            "input": task_input,
            "target_agent": step["agent_name"],
            "compliance_verdict": "pending",
            "compliance_reason": "",
            "agent_output": None,
            "agent_signature": None,
            "agent_content_hash": None,
            "error": None,
            "status": "received",
            "audit_log_ids": [],
            "trace_context": {},
            "workspace_id": str(pipeline.workspace_id) if pipeline.workspace_id else None,
        }

        try:
            state = await orchestrator_graph.ainvoke(initial_state)
            step_result = {
                "step_id": step_id,
                "agent_name": step["agent_name"],
                "label": step.get("label", step["agent_name"]),
                "status": state.get("status", "unknown"),
                "output": state.get("agent_output"),
                "error": state.get("error"),
            }
            previous_output = state.get("agent_output")
        except Exception as e:
            step_result = {
                "step_id": step_id,
                "agent_name": step["agent_name"],
                "label": step.get("label", step["agent_name"]),
                "status": "error",
                "output": None,
                "error": str(e),
            }
            previous_output = None

        results.append(step_result)

    return {"results": results}
