"""Test: policy enforcement correctness.

Validates that the policy engine correctly merges global + per-agent policies,
and that denied fields/tools are properly blocked.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "api"))

from src.compliance.policy_engine import PolicyEngine


class TestPolicyMerging:
    def setup_method(self):
        self.engine = PolicyEngine(policies_dir="/nonexistent")
        self.engine._global_policy = {
            "global_denied_fields": ["ssn", "credit_card_number"],
            "global_denied_tools": ["dangerous_tool"],
            "max_timeout_seconds": 120,
            "max_retries": 5,
        }

    def test_global_denied_fields_always_denied(self):
        self.engine.load_agent_policy(
            "test",
            {
                "agent": {
                    "name": "test",
                    "allowed_data_fields": ["ssn", "patient_id"],
                    "denied_data_fields": [],
                    "allowed_tools": ["tool_a"],
                }
            },
        )

        policy = self.engine.get_merged_policy("test")
        assert "ssn" in policy.denied_data_fields
        assert "ssn" not in policy.allowed_data_fields

    def test_agent_cannot_relax_global_denied(self):
        self.engine.load_agent_policy(
            "test",
            {
                "agent": {
                    "name": "test",
                    "allowed_data_fields": ["patient_id"],
                    "denied_data_fields": [],
                    "allowed_tools": ["tool_a"],
                }
            },
        )

        allowed, reason = self.engine.evaluate("test", "read", data_fields=["ssn"])
        assert not allowed
        assert "denied" in reason.lower()

    def test_denied_tools_blocked(self):
        self.engine.load_agent_policy(
            "test",
            {
                "agent": {
                    "name": "test",
                    "allowed_tools": ["dangerous_tool", "safe_tool"],
                    "allowed_data_fields": [],
                    "denied_data_fields": [],
                }
            },
        )

        policy = self.engine.get_merged_policy("test")
        assert "dangerous_tool" not in policy.allowed_tools
        assert "safe_tool" in policy.allowed_tools

    def test_timeout_capped_by_global_max(self):
        self.engine.load_agent_policy(
            "test",
            {
                "agent": {
                    "name": "test",
                    "timeout_seconds": 300,
                    "max_retries": 10,
                    "allowed_tools": [],
                    "allowed_data_fields": [],
                    "denied_data_fields": [],
                }
            },
        )

        policy = self.engine.get_merged_policy("test")
        assert policy.timeout_seconds <= 120
        assert policy.max_retries <= 5

    def test_allowed_tool_passes(self):
        self.engine.load_agent_policy(
            "test",
            {
                "agent": {
                    "name": "test",
                    "allowed_tools": ["safe_tool"],
                    "allowed_data_fields": ["patient_id"],
                    "denied_data_fields": [],
                }
            },
        )

        allowed, reason = self.engine.evaluate("test", "call", tool_name="safe_tool")
        assert allowed

    def test_unlisted_tool_blocked(self):
        self.engine.load_agent_policy(
            "test",
            {
                "agent": {
                    "name": "test",
                    "allowed_tools": ["safe_tool"],
                    "allowed_data_fields": [],
                    "denied_data_fields": [],
                }
            },
        )

        allowed, reason = self.engine.evaluate("test", "call", tool_name="other_tool")
        assert not allowed
