"""Scans the agents/ directory and loads agent plugins dynamically."""

from __future__ import annotations

import importlib
import importlib.util
import logging
import sys
from pathlib import Path
from typing import Any

import yaml

from .base_agent import AgentCard

logger = logging.getLogger(__name__)


def discover_agents(agents_dir: str = "/agents") -> list[dict[str, Any]]:
    """Scan the agents directory and return metadata for each valid agent."""
    agents_path = Path(agents_dir)
    discovered = []

    if not agents_path.exists():
        logger.warning(f"Agents directory not found: {agents_dir}")
        return discovered

    for agent_dir in sorted(agents_path.iterdir()):
        if not agent_dir.is_dir():
            continue
        if agent_dir.name.startswith("_"):
            continue

        agent_card_path = agent_dir / "agent_card.json"
        agent_py_path = agent_dir / "agent.py"
        policy_path = agent_dir / "policy.yaml"

        if not agent_card_path.exists():
            logger.warning(f"Skipping {agent_dir.name}: missing agent_card.json")
            continue
        if not agent_py_path.exists():
            logger.warning(f"Skipping {agent_dir.name}: missing agent.py")
            continue

        try:
            card = AgentCard.from_json(str(agent_card_path))
        except Exception as e:
            logger.error(f"Failed to load agent card for {agent_dir.name}: {e}")
            continue

        policy = None
        if policy_path.exists():
            with open(policy_path) as f:
                policy = yaml.safe_load(f)

        discovered.append(
            {
                "name": agent_dir.name,
                "card": card,
                "agent_py_path": str(agent_py_path),
                "policy": policy,
                "directory": str(agent_dir),
            }
        )
        logger.info(f"Discovered agent: {agent_dir.name}")

    logger.info(f"Total agents discovered: {len(discovered)}")
    return discovered


def load_agent_graph(agent_py_path: str):
    """Import an agent module and return its compiled graph.

    Each agent's directory is temporarily added to sys.path so its
    `from tools import ...` resolves to the correct tools.py.
    We use unique module names per agent to avoid collisions.
    """
    agent_dir = str(Path(agent_py_path).parent)
    agent_name = Path(agent_py_path).parent.name

    old_path = sys.path.copy()
    old_modules = {}

    for key in list(sys.modules.keys()):
        if key == "tools" or key.startswith("tools."):
            old_modules[key] = sys.modules.pop(key)

    try:
        sys.path.insert(0, agent_dir)

        module_name = f"_agent_{agent_name}"
        spec = importlib.util.spec_from_file_location(module_name, agent_py_path)
        if spec is None or spec.loader is None:
            raise ImportError(f"Cannot load agent from {agent_py_path}")

        module = importlib.util.module_from_spec(spec)
        sys.modules[module_name] = module
        spec.loader.exec_module(module)

        if hasattr(module, "graph"):
            return module.graph
        if hasattr(module, "create_graph"):
            return module.create_graph()

        raise AttributeError(
            f"Agent module {agent_py_path} must export 'graph' or 'create_graph()'"
        )

    finally:
        sys.path = old_path
        for key in list(sys.modules.keys()):
            if key == "tools" or key.startswith("tools."):
                del sys.modules[key]
        sys.modules.update(old_modules)
