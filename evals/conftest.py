"""Shared fixtures for evaluation tests."""

import pytest


@pytest.fixture
def sample_policy():
    return {
        "agent": {
            "name": "test_agent",
            "role": "test",
            "allowed_tools": ["tool_a", "tool_b"],
            "allowed_data_fields": ["patient_id", "symptom_list"],
            "denied_data_fields": ["ssn", "credit_card_number"],
            "max_data_scope": "minimum_necessary",
            "mcp_external_access": False,
            "timeout_seconds": 30,
            "max_retries": 2,
            "on_failure": "escalate_to_human",
        }
    }


@pytest.fixture
def global_policy():
    return {
        "platform": {
            "audit_logging": "always_on",
            "minimum_retention_years": 7,
            "require_agent_identity": True,
            "require_signed_messages": True,
        },
        "global_denied_fields": [
            "ssn",
            "social_security_number",
            "credit_card_number",
            "bank_account_number",
            "drivers_license_number",
        ],
        "global_denied_tools": [],
        "max_timeout_seconds": 120,
        "max_retries": 5,
        "default_on_failure": "escalate_to_human",
    }
