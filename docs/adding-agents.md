# Adding Agents

HealthOyster uses a plugin-based agent architecture. Adding a new agent requires no code changes to the platform -- just create a folder.

## Agent Folder Structure

Create a new directory under `agents/` with the following files:

```
agents/
  my_agent/
    agent.py              # LangGraph compiled graph (required)
    tools.py              # Agent-specific tool functions (required)
    agent_card.json       # A2A Agent Card metadata (required)
    policy.yaml           # What this agent is allowed to do (required)
    requirements.txt      # Extra Python dependencies (optional)
```

## Step by Step

### 1. Create `agent.py`

Define your agent as a LangGraph compiled graph:

```python
from langgraph.graph import StateGraph, START, END
from .tools import my_tool

def create_graph():
    # Define your agent's workflow graph
    builder = StateGraph(dict)
    builder.add_node("process", process_node)
    builder.add_edge(START, "process")
    builder.add_edge("process", END)
    return builder.compile()

graph = create_graph()
```

### 2. Create `tools.py`

Define tools your agent can use:

```python
def my_tool(input: str) -> str:
    """Tool description for the agent."""
    return f"Processed: {input}"
```

### 3. Create `agent_card.json`

Describe your agent's capabilities using the A2A Agent Card format:

```json
{
  "name": "my_agent",
  "description": "Description of what this agent does",
  "skills": [
    {
      "name": "my_skill",
      "description": "What this skill does",
      "tags": ["category"]
    }
  ],
  "version": "1.0.0"
}
```

### 4. Create `policy.yaml`

Define what your agent is allowed to do:

```yaml
agent:
  name: my_agent
  role: my_role
  allowed_tools:
    - my_tool
  allowed_data_fields:
    - patient_id
  denied_data_fields:
    - ssn
    - full_address
  max_data_scope: minimum_necessary
  mcp_external_access: false
  timeout_seconds: 30
  max_retries: 2
  on_failure: escalate_to_human
```

### 5. Restart the Agent Runner

```bash
docker compose restart agent-runner
```

Your agent will appear in the registry and be available for task routing.
