"""MCP inbound route: the ONLY external entry point for MCP tool calls.

Implements JSON-RPC 2.0 per the Model Context Protocol specification.
All external MCP traffic must enter here. This route:
1. Authenticates the caller (API key)
2. Validates JSON-RPC 2.0 envelope
3. Checks caller's per-tool permissions
4. Routes through the compliance agent for policy check + audit
5. Returns JSON-RPC 2.0 response
"""

from __future__ import annotations

import hashlib
import logging
import os
import secrets
import uuid
from typing import Any

import httpx
from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ...config.settings import settings
from ...db.session import get_session
from ...models.mcp_caller import MCPCaller

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/mcp", tags=["mcp"])

MCP_API_KEYS: set[str] = set()


def _load_mcp_keys():
    """Load allowed MCP API keys from environment."""
    raw = os.environ.get("MCP_API_KEYS", "")
    if raw:
        MCP_API_KEYS.update(k.strip() for k in raw.split(",") if k.strip())


class JSONRPCRequest(BaseModel):
    """JSON-RPC 2.0 request envelope."""

    jsonrpc: str = "2.0"
    method: str
    params: dict[str, Any] = Field(default_factory=dict)
    id: str | int | None = None


class JSONRPCError(BaseModel):
    code: int
    message: str
    data: dict[str, Any] | None = None


class JSONRPCResponse(BaseModel):
    """JSON-RPC 2.0 response envelope."""

    jsonrpc: str = "2.0"
    result: dict[str, Any] | None = None
    error: JSONRPCError | None = None
    id: str | int | None = None


class MCPCallerRegisterRequest(BaseModel):
    """Register a new MCP caller with tool scopes."""

    name: str
    allowed_tools: list[str] = Field(default_factory=list)
    denied_tools: list[str] = Field(default_factory=list)
    allowed_data_fields: list[str] = Field(default_factory=list)
    metadata: dict[str, Any] = Field(default_factory=dict)


class MCPCallerRegisterResponse(BaseModel):
    caller_id: str
    api_key: str
    status: str


class MCPInboundRequest(BaseModel):
    """Legacy REST MCP tool call request (kept for backward compatibility)."""

    tool_name: str
    tool_input: dict[str, Any] = Field(default_factory=dict)
    caller_id: str
    request_signature: str | None = None


class MCPInboundResponse(BaseModel):
    request_id: str
    status: str
    result: dict[str, Any] | None = None
    error: str | None = None
    audit_log_id: str | None = None


def _verify_api_key(request: Request) -> str:
    """Verify the caller's API key from the X-MCP-API-Key header."""
    api_key = request.headers.get("X-MCP-API-Key")
    if not api_key:
        raise HTTPException(status_code=401, detail="Missing X-MCP-API-Key header")

    if not MCP_API_KEYS:
        _load_mcp_keys()

    if not MCP_API_KEYS:
        raise HTTPException(status_code=503, detail="MCP gateway not configured (no API keys set)")

    if api_key not in MCP_API_KEYS:
        raise HTTPException(status_code=403, detail="Invalid MCP API key")

    return api_key


async def _get_caller_permissions(caller_id: str, session: AsyncSession) -> dict[str, Any] | None:
    """Look up per-caller tool permissions from the database."""
    result = await session.execute(
        select(MCPCaller).where(
            MCPCaller.caller_id == caller_id,
            MCPCaller.is_active.is_(True),
        )
    )
    caller = result.scalar_one_or_none()
    if not caller:
        return None

    return {
        "allowed_tools": caller.allowed_tools or [],
        "denied_tools": caller.denied_tools or [],
        "allowed_data_fields": caller.allowed_data_fields or [],
    }


def _check_caller_tool_permission(permissions: dict[str, Any], tool_name: str) -> tuple[bool, str]:
    """Check if a specific caller is allowed to invoke a tool."""
    denied = permissions.get("denied_tools", [])
    if tool_name in denied:
        return False, f"Tool '{tool_name}' is denied for this caller"

    allowed = permissions.get("allowed_tools", [])
    if allowed and tool_name not in allowed:
        return False, f"Tool '{tool_name}' is not in caller's allowed_tools"

    return True, "allowed"


@router.post("/register", response_model=MCPCallerRegisterResponse)
async def register_mcp_caller(
    body: MCPCallerRegisterRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    """Register a new external MCP caller with tool scopes.

    Returns a caller_id and API key that the caller must use for subsequent requests.
    Requires admin authentication via X-MCP-API-Key header.
    """
    _verify_api_key(request)

    caller_id = f"mcp_{secrets.token_hex(8)}"
    api_key = f"hcmcp_{secrets.token_urlsafe(32)}"
    key_hash = hashlib.sha256(api_key.encode()).hexdigest()

    existing = await session.execute(select(MCPCaller).where(MCPCaller.caller_id == caller_id))
    if existing.scalar_one_or_none():
        raise HTTPException(status_code=409, detail="Caller ID collision, retry")

    caller = MCPCaller(
        caller_id=caller_id,
        name=body.name,
        api_key_hash=key_hash,
        allowed_tools=body.allowed_tools or None,
        denied_tools=body.denied_tools or None,
        allowed_data_fields=body.allowed_data_fields or None,
        metadata_=body.metadata or None,
    )
    session.add(caller)
    await session.flush()

    MCP_API_KEYS.add(api_key)

    return MCPCallerRegisterResponse(
        caller_id=caller_id,
        api_key=api_key,
        status="registered",
    )


@router.post("/jsonrpc", response_model=JSONRPCResponse)
async def mcp_jsonrpc(
    body: JSONRPCRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    """JSON-RPC 2.0 endpoint for MCP tool calls.

    Methods:
    - tools/call: Invoke a tool
    - tools/list: List available tools
    - ping: Health check
    """
    _verify_api_key(request)
    caller_id = request.headers.get("X-MCP-Caller-ID", "anonymous")

    if body.jsonrpc != "2.0":
        return JSONRPCResponse(
            id=body.id,
            error=JSONRPCError(
                code=-32600,
                message="Invalid Request: jsonrpc must be '2.0'",
            ),
        )

    if body.method == "ping":
        return JSONRPCResponse(id=body.id, result={"status": "pong"})

    if body.method == "tools/list":
        return await _handle_tools_list(body, caller_id, session)

    if body.method == "tools/call":
        return await _handle_tools_call(body, caller_id, session)

    return JSONRPCResponse(
        id=body.id,
        error=JSONRPCError(
            code=-32601,
            message=f"Method not found: {body.method}",
        ),
    )


async def _handle_tools_list(
    body: JSONRPCRequest,
    caller_id: str,
    session: AsyncSession,
) -> JSONRPCResponse:
    """Handle tools/list JSON-RPC method."""
    permissions = await _get_caller_permissions(caller_id, session)

    compliance_url = settings.compliance_agent_base_url
    async with httpx.AsyncClient() as client:
        try:
            resp = await client.get(f"{compliance_url}/health", timeout=5.0)
            available = resp.status_code == 200
        except httpx.RequestError:
            available = False

    tools = [
        {
            "name": "mcp_proxy",
            "description": "Proxy tool calls through the compliance gateway",
            "inputSchema": {
                "type": "object",
                "properties": {
                    "tool_name": {"type": "string"},
                    "tool_input": {"type": "object"},
                },
                "required": ["tool_name"],
            },
        }
    ]

    if permissions and permissions.get("allowed_tools"):
        tools = [t for t in tools if t["name"] in permissions["allowed_tools"]]

    return JSONRPCResponse(
        id=body.id,
        result={
            "tools": tools,
            "compliance_gateway_available": available,
        },
    )


async def _handle_tools_call(
    body: JSONRPCRequest,
    caller_id: str,
    session: AsyncSession,
) -> JSONRPCResponse:
    """Handle tools/call JSON-RPC method."""
    tool_name = body.params.get("name", "")
    tool_input = body.params.get("arguments", {})
    request_id = str(uuid.uuid4())

    if not tool_name:
        return JSONRPCResponse(
            id=body.id,
            error=JSONRPCError(
                code=-32602,
                message="Invalid params: 'name' is required in params",
            ),
        )

    permissions = await _get_caller_permissions(caller_id, session)
    if permissions:
        allowed, reason = _check_caller_tool_permission(permissions, tool_name)
        if not allowed:
            return JSONRPCResponse(
                id=body.id,
                error=JSONRPCError(
                    code=-32003,
                    message=reason,
                    data={"caller_id": caller_id, "tool_name": tool_name},
                ),
            )

    compliance_url = settings.compliance_agent_base_url

    async with httpx.AsyncClient() as client:
        try:
            check_resp = await client.post(
                f"{compliance_url}/check",
                json={
                    "agent_name": f"mcp_external:{caller_id}",
                    "task_id": request_id,
                    "action": f"mcp_jsonrpc:{tool_name}",
                    "tool_name": tool_name,
                    "data_fields": list(tool_input.keys()),
                },
                timeout=10.0,
            )

            if check_resp.status_code != 200:
                return JSONRPCResponse(
                    id=body.id,
                    error=JSONRPCError(
                        code=-32003,
                        message=f"Compliance check failed: {check_resp.status_code}",
                    ),
                )

            check_result = check_resp.json()
            if not check_result.get("allowed"):
                return JSONRPCResponse(
                    id=body.id,
                    error=JSONRPCError(
                        code=-32003,
                        message=check_result.get("reason", "Policy violation"),
                        data={"audit_log_id": check_result.get("audit_log_id")},
                    ),
                )

        except httpx.RequestError as e:
            return JSONRPCResponse(
                id=body.id,
                error=JSONRPCError(
                    code=-32000,
                    message=f"Compliance agent unreachable: {e}",
                ),
            )

        try:
            proxy_resp = await client.post(
                f"{compliance_url}/mcp/proxy",
                json={
                    "agent_name": f"mcp_external:{caller_id}",
                    "tool_name": tool_name,
                    "tool_input": tool_input,
                    "task_id": request_id,
                },
                timeout=30.0,
            )

            if proxy_resp.status_code == 403:
                return JSONRPCResponse(
                    id=body.id,
                    error=JSONRPCError(
                        code=-32003,
                        message=proxy_resp.json().get("detail", "Denied by MCP gateway"),
                    ),
                )

            if proxy_resp.status_code != 200:
                return JSONRPCResponse(
                    id=body.id,
                    error=JSONRPCError(
                        code=-32000,
                        message=f"MCP proxy error: {proxy_resp.status_code}",
                    ),
                )

            result = proxy_resp.json()
            return JSONRPCResponse(
                id=body.id,
                result={
                    "content": [{"type": "text", "text": str(result)}],
                    "audit_log_id": check_result.get("audit_log_id"),
                },
            )

        except httpx.RequestError as e:
            return JSONRPCResponse(
                id=body.id,
                error=JSONRPCError(
                    code=-32000,
                    message=f"MCP proxy unreachable: {e}",
                ),
            )


@router.post("/invoke", response_model=MCPInboundResponse)
async def mcp_invoke(
    body: MCPInboundRequest,
    request: Request,
    session: AsyncSession = Depends(get_session),
):
    """Legacy REST MCP tool call entry point (backward compatible).

    This is the ONLY way external systems can invoke tools through HealthOyster.
    Prefer /api/v1/mcp/jsonrpc for new integrations.
    """
    _verify_api_key(request)
    request_id = str(uuid.uuid4())

    logger.info(
        f"MCP inbound (REST): caller={body.caller_id} tool={body.tool_name} request_id={request_id}"
    )

    permissions = await _get_caller_permissions(body.caller_id, session)
    if permissions:
        allowed, reason = _check_caller_tool_permission(permissions, body.tool_name)
        if not allowed:
            return MCPInboundResponse(
                request_id=request_id,
                status="denied",
                error=reason,
            )

    compliance_url = settings.compliance_agent_base_url

    async with httpx.AsyncClient() as client:
        try:
            check_resp = await client.post(
                f"{compliance_url}/check",
                json={
                    "agent_name": f"mcp_external:{body.caller_id}",
                    "task_id": request_id,
                    "action": f"mcp_inbound:{body.tool_name}",
                    "tool_name": body.tool_name,
                    "data_fields": list(body.tool_input.keys()),
                },
                timeout=10.0,
            )

            if check_resp.status_code != 200:
                return MCPInboundResponse(
                    request_id=request_id,
                    status="error",
                    error=f"Compliance check failed: {check_resp.status_code}",
                )

            check_result = check_resp.json()
            if not check_result.get("allowed"):
                return MCPInboundResponse(
                    request_id=request_id,
                    status="denied",
                    error=check_result.get("reason", "Policy violation"),
                    audit_log_id=check_result.get("audit_log_id"),
                )

        except httpx.RequestError as e:
            logger.error(f"Cannot reach compliance agent: {e}")
            return MCPInboundResponse(
                request_id=request_id,
                status="error",
                error="Compliance agent unreachable",
            )

        try:
            proxy_resp = await client.post(
                f"{compliance_url}/mcp/proxy",
                json={
                    "agent_name": f"mcp_external:{body.caller_id}",
                    "tool_name": body.tool_name,
                    "tool_input": body.tool_input,
                    "task_id": request_id,
                },
                timeout=30.0,
            )

            if proxy_resp.status_code == 403:
                return MCPInboundResponse(
                    request_id=request_id,
                    status="denied",
                    error=proxy_resp.json().get("detail", "Denied by MCP gateway"),
                )

            if proxy_resp.status_code != 200:
                return MCPInboundResponse(
                    request_id=request_id,
                    status="error",
                    error=f"MCP proxy error: {proxy_resp.status_code}",
                )

            result = proxy_resp.json()
            return MCPInboundResponse(
                request_id=request_id,
                status="completed",
                result=result,
                audit_log_id=check_result.get("audit_log_id"),
            )

        except httpx.RequestError as e:
            logger.error(f"MCP proxy failed: {e}")
            return MCPInboundResponse(
                request_id=request_id,
                status="error",
                error="MCP proxy unreachable",
            )
