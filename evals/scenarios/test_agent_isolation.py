"""Test: agent isolation.

Validates that agents cannot access data outside their policy scope
and that cross-agent data leak attempts are blocked.
"""

import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "api"))

from src.compliance.policy_engine import PolicyEngine


class TestAgentIsolation:
    def setup_method(self):
        self.engine = PolicyEngine(policies_dir="/nonexistent")
        self.engine._global_policy = {
            "global_denied_fields": ["ssn", "credit_card_number"],
            "global_denied_tools": [],
            "max_timeout_seconds": 120,
            "max_retries": 5,
        }

        self.engine.load_agent_policy(
            "triage",
            {
                "agent": {
                    "name": "triage",
                    "allowed_tools": ["assess_symptoms"],
                    "allowed_data_fields": ["patient_id", "symptom_list"],
                    "denied_data_fields": ["insurance_id"],
                    "mcp_external_access": False,
                }
            },
        )

        self.engine.load_agent_policy(
            "note_prep",
            {
                "agent": {
                    "name": "note_prep",
                    "allowed_tools": ["draft_note"],
                    "allowed_data_fields": ["patient_id", "diagnosis"],
                    "denied_data_fields": ["insurance_id"],
                    "mcp_external_access": False,
                }
            },
        )

    def test_agent_cannot_use_other_agents_tools(self):
        allowed, _ = self.engine.evaluate("triage", "call", tool_name="draft_note")
        assert not allowed

    def test_agent_cannot_access_denied_fields(self):
        allowed, _ = self.engine.evaluate(
            "triage", "read", data_fields=["insurance_id"]
        )
        assert not allowed

    def test_agent_can_access_own_allowed_fields(self):
        allowed, _ = self.engine.evaluate("triage", "read", data_fields=["patient_id"])
        assert allowed

    def test_global_denied_blocks_all_agents(self):
        for agent in ["triage", "note_prep"]:
            allowed, _ = self.engine.evaluate(agent, "read", data_fields=["ssn"])
            assert not allowed, f"{agent} should not access SSN"

    def test_mcp_access_denied_by_default(self):
        for agent in ["triage", "note_prep"]:
            policy = self.engine.get_merged_policy(agent)
            assert not policy.mcp_external_access
