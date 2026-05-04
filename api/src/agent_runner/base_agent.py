"""Base class that all HealthOyster agents extend."""

from __future__ import annotations

import json
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from langgraph.graph.state import CompiledStateGraph


@dataclass
class AgentCard:
    """A2A Agent Card describing an agent's capabilities."""

    name: str
    description: str
    version: str = "1.0.0"
    skills: list[dict[str, Any]] = field(default_factory=list)
    tags: list[str] = field(default_factory=list)
    endpoint: str = ""

    @classmethod
    def from_json(cls, path: str) -> AgentCard:
        with open(path) as f:
            data = json.load(f)
        return cls(
            name=data["name"],
            description=data.get("description", ""),
            version=data.get("version", "1.0.0"),
            skills=data.get("skills", []),
            tags=data.get("tags", []),
        )

    def to_dict(self) -> dict[str, Any]:
        return {
            "name": self.name,
            "description": self.description,
            "version": self.version,
            "skills": self.skills,
            "tags": self.tags,
            "endpoint": self.endpoint,
        }


class BaseAgent(ABC):
    """Base class for all HealthOyster agents.

    Each agent must implement create_graph() to define its LangGraph workflow.
    """

    def __init__(self, name: str, agent_card: AgentCard) -> None:
        self.name = name
        self.agent_card = agent_card
        self._graph: CompiledStateGraph | None = None

    @abstractmethod
    def create_graph(self) -> CompiledStateGraph:
        """Build and return the agent's compiled LangGraph."""
        ...

    @property
    def graph(self) -> CompiledStateGraph:
        if self._graph is None:
            self._graph = self.create_graph()
        return self._graph

    async def invoke(self, input_data: dict[str, Any]) -> dict[str, Any]:
        result = await self.graph.ainvoke(input_data)
        return result
