"""MCP Gateway: evaluates policy before forwarding external tool calls.

Any agent that wants to use external tools via MCP must go through this gateway.
The gateway checks the agent's policy, logs the request, and either proxies
or denies the call.
"""

from __future__ import annotations

import logging
from typing import Any

from .policy_engine import PolicyEngine

logger = logging.getLogger(__name__)


class MCPGateway:
    def __init__(self, policy_engine: PolicyEngine):
        self.policy_engine = policy_engine

    async def evaluate_and_proxy(
        self,
        agent_name: str,
        tool_name: str,
        tool_input: dict[str, Any],
        task_id: str,
    ) -> tuple[bool, dict[str, Any]]:
        """Evaluate whether an MCP tool call is permitted, then proxy if allowed.

        Returns (allowed, result_or_reason).
        """
        policy = self.policy_engine.get_merged_policy(agent_name)

        if not policy.mcp_external_access:
            reason = f"Agent {agent_name} does not have mcp_external_access"
            logger.warning(f"MCP Gateway denied: {reason}")
            return False, {"error": reason}

        allowed, reason = self.policy_engine.evaluate(
            agent_name=agent_name,
            action="mcp_tool_call",
            tool_name=tool_name,
        )

        if not allowed:
            logger.warning(f"MCP Gateway denied tool {tool_name} for {agent_name}: {reason}")
            return False, {"error": reason}

        # TODO: Implement actual MCP protocol forwarding to external servers
        # For now, return a placeholder indicating the call would be forwarded
        logger.info(f"MCP Gateway would forward: {agent_name} -> {tool_name} (task={task_id})")
        return True, {
            "status": "forwarded",
            "tool": tool_name,
            "note": "MCP forwarding not yet implemented",
        }
