"""Example agent — minimal LangGraph implementation.

This is the entry point the agent-runner looks for. It must expose a module-level
`graph` object that is a compiled LangGraph graph. The runner calls
`graph.ainvoke(state)` where `state["input"]` carries the task payload.

Steps to turn this into a real agent:
1. Define your state fields in ExampleState.
2. Add processing nodes (each is an async function).
3. Wire them together with add_edge / add_conditional_edges.
4. Replace the stub tools in tools.py with real integrations.
5. Update agent_card.json to reflect the new name, description, and skills.
6. Update policy.yaml to declare the tools and data fields your agent uses.
"""

from __future__ import annotations

from typing import Any, TypedDict

from langgraph.graph import END, START, StateGraph

from tools import example_tool


class ExampleState(TypedDict, total=False):
    input: dict[str, Any]   # raw task payload from the orchestrator
    result: dict[str, Any]  # final output returned to the orchestrator


async def process_node(state: dict[str, Any]) -> dict[str, Any]:
    """Main processing step — replace with your domain logic."""
    task_input = state.get("input", {})
    description = task_input.get("context", str(task_input))

    tool_result = example_tool(description)

    return {
        "result": {
            "status": "completed",
            "agent": "example_agent",
            "output": tool_result,
        }
    }


def create_graph():
    builder = StateGraph(ExampleState)
    builder.add_node("process", process_node)
    builder.add_edge(START, "process")
    builder.add_edge("process", END)
    return builder.compile()


graph = create_graph()
