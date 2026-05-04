"""Policy engine: loads, merges, and evaluates YAML policies.

Global policy is the floor -- per-agent policies can only narrow, never relax.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)


@dataclass
class MergedPolicy:
    """Result of merging global + per-agent policies."""

    agent_name: str
    allowed_tools: list[str] = field(default_factory=list)
    allowed_data_fields: list[str] = field(default_factory=list)
    denied_data_fields: list[str] = field(default_factory=list)
    max_data_scope: str = "minimum_necessary"
    mcp_external_access: bool = False
    timeout_seconds: int = 30
    max_retries: int = 2
    on_failure: str = "escalate_to_human"


class PolicyEngine:
    def __init__(self, policies_dir: str = "/policies"):
        self.policies_dir = Path(policies_dir)
        self._global_policy: dict[str, Any] = {}
        self._agent_policies: dict[str, dict[str, Any]] = {}
        self._merged: dict[str, MergedPolicy] = {}

    def load_global_policy(self) -> dict[str, Any]:
        global_path = self.policies_dir / "hipaa_default.yaml"
        if not global_path.exists():
            logger.warning(f"Global policy not found at {global_path}")
            return {}

        with open(global_path) as f:
            self._global_policy = yaml.safe_load(f.read()) or {}

        logger.info("Loaded global HIPAA policy")
        return self._global_policy

    def load_agent_policy(self, agent_name: str, policy_data: dict[str, Any]) -> dict[str, Any]:
        self._agent_policies[agent_name] = policy_data
        self._merged.pop(agent_name, None)
        logger.info(f"Loaded policy for agent: {agent_name}")
        return policy_data

    def get_merged_policy(self, agent_name: str) -> MergedPolicy:
        if agent_name in self._merged:
            return self._merged[agent_name]

        agent_policy = self._agent_policies.get(agent_name, {}).get("agent", {})
        global_cfg = self._global_policy

        global_denied = set(global_cfg.get("global_denied_fields", []))
        agent_denied = set(agent_policy.get("denied_data_fields", []))
        all_denied = global_denied | agent_denied

        global_denied_tools = set(global_cfg.get("global_denied_tools", []))
        agent_allowed_tools = agent_policy.get("allowed_tools", [])
        allowed_tools = [t for t in agent_allowed_tools if t not in global_denied_tools]

        allowed_data_fields = [
            f for f in agent_policy.get("allowed_data_fields", []) if f not in all_denied
        ]

        global_max_timeout = global_cfg.get("max_timeout_seconds", 120)
        agent_timeout = agent_policy.get("timeout_seconds", 30)
        timeout = min(agent_timeout, global_max_timeout)

        global_max_retries = global_cfg.get("max_retries", 5)
        agent_retries = agent_policy.get("max_retries", 2)
        retries = min(agent_retries, global_max_retries)

        merged = MergedPolicy(
            agent_name=agent_name,
            allowed_tools=allowed_tools,
            allowed_data_fields=allowed_data_fields,
            denied_data_fields=list(all_denied),
            max_data_scope=agent_policy.get("max_data_scope", "minimum_necessary"),
            mcp_external_access=agent_policy.get("mcp_external_access", False),
            timeout_seconds=timeout,
            max_retries=retries,
            on_failure=agent_policy.get("on_failure", "escalate_to_human"),
        )

        self._merged[agent_name] = merged
        return merged

    def evaluate(
        self,
        agent_name: str,
        action: str,
        tool_name: str | None = None,
        data_fields: list[str] | None = None,
    ) -> tuple[bool, str]:
        """Evaluate whether an action is permitted. Returns (allowed, reason)."""
        policy = self.get_merged_policy(agent_name)

        if tool_name and tool_name not in policy.allowed_tools:
            return False, f"Tool '{tool_name}' not in allowed_tools for {agent_name}"

        if data_fields:
            for f in data_fields:
                if f in policy.denied_data_fields:
                    return False, f"Data field '{f}' is denied for {agent_name}"
                if policy.allowed_data_fields and f not in policy.allowed_data_fields:
                    return False, (f"Data field '{f}' not in allowed_data_fields for {agent_name}")

        return True, "allowed"
