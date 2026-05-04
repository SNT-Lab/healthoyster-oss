"""Example agent tools.

Each function here becomes a tool the agent can call. In production, these would
connect to real systems — EHR APIs, scheduling services, imaging archives, etc. —
via the MCP gateway. For local development the stubs return hardcoded responses.
"""

from __future__ import annotations


def example_tool(input_text: str) -> dict:
    """A stub tool that echoes its input back.

    Replace this with a real integration — e.g. an EHR query, a lab-results
    lookup, or a scheduling API call — to wire the agent to actual systems.
    """
    return {
        "received": input_text,
        "status": "ok",
        "note": "This is a stub — replace with real logic.",
    }
