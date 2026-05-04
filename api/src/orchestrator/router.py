"""Dynamic agent router: resolves which agent should handle a task.

Supports three routing strategies:
1. Explicit routing (by agent name)
2. LLM-based intelligent routing (reads Agent Cards, picks best agent)
3. Skill-based matching (fallback)
"""

from __future__ import annotations

import json
import logging
import os
from typing import Any

from ..registry.service import find_agent_by_skill, get_in_memory_registry

logger = logging.getLogger(__name__)


def resolve_agent(
    target_agent: str | None,
    task_input: dict[str, Any],
) -> str | None:
    """Resolve which agent should handle this task.

    1. If target_agent is specified and exists in registry, use it.
    2. If LLM routing is enabled, use LLM to select best agent.
    3. If task_input contains 'skill', match against Agent Card skills.
    4. If task_input contains 'task', try to match as a skill name.
    """
    registry = get_in_memory_registry()

    if target_agent:
        if target_agent in registry:
            logger.info(f"Explicit route to agent: {target_agent}")
            return target_agent
        logger.warning(f"Requested agent '{target_agent}' not in registry")

    llm_enabled = os.environ.get("LLM_ROUTING_ENABLED", "").lower() in ("1", "true", "yes")
    if llm_enabled and len(registry) > 1:
        llm_result = _llm_route(task_input, registry)
        if llm_result:
            return llm_result

    skill = task_input.get("skill") or task_input.get("task")
    if skill:
        matches = find_agent_by_skill(skill)
        if matches:
            selected = matches[0]
            logger.info(f"Skill-based route: '{skill}' -> {selected}")
            return selected

    if registry:
        first = next(iter(registry))
        logger.info(f"Default route to first agent: {first}")
        return first

    logger.error("No agents available in registry")
    return None


def resolve_agent_with_reasoning(
    target_agent: str | None,
    task_input: dict[str, Any],
) -> tuple[str | None, dict[str, Any]]:
    """Resolve agent with full reasoning trail for audit logging."""
    registry = get_in_memory_registry()
    reasoning: dict[str, Any] = {
        "strategy": "unknown",
        "candidates_considered": list(registry.keys()),
        "target_requested": target_agent,
    }

    if target_agent:
        if target_agent in registry:
            reasoning["strategy"] = "explicit"
            reasoning["selected"] = target_agent
            reasoning["reason"] = f"Explicitly requested agent '{target_agent}'"
            return target_agent, reasoning
        reasoning["strategy"] = "explicit_failed"
        reasoning["reason"] = f"Requested agent '{target_agent}' not in registry"

    llm_enabled = os.environ.get("LLM_ROUTING_ENABLED", "").lower() in ("1", "true", "yes")
    if llm_enabled and len(registry) > 1:
        llm_result, llm_reasoning = _llm_route_with_reasoning(task_input, registry)
        if llm_result:
            reasoning["strategy"] = "llm"
            reasoning["selected"] = llm_result
            reasoning["llm_reasoning"] = llm_reasoning
            return llm_result, reasoning

    skill = task_input.get("skill") or task_input.get("task")
    if skill:
        matches = find_agent_by_skill(skill)
        if matches:
            selected = matches[0]
            reasoning["strategy"] = "skill_match"
            reasoning["selected"] = selected
            reasoning["matched_skill"] = skill
            reasoning["reason"] = f"Skill '{skill}' matched agent '{selected}'"
            return selected, reasoning

    if registry:
        first = next(iter(registry))
        reasoning["strategy"] = "default_first"
        reasoning["selected"] = first
        reasoning["reason"] = "No match found, using first registered agent"
        return first, reasoning

    reasoning["strategy"] = "none"
    reasoning["reason"] = "No agents available"
    return None, reasoning


def _llm_route(task_input: dict[str, Any], registry: dict[str, Any]) -> str | None:
    """Use LLM to select the best agent for the task."""
    result, _ = _llm_route_with_reasoning(task_input, registry)
    return result


def _llm_route_with_reasoning(
    task_input: dict[str, Any],
    registry: dict[str, Any],
) -> tuple[str | None, dict[str, Any]]:
    """Use LLM to pick the best agent and explain why."""
    reasoning: dict[str, Any] = {"model": "unknown", "prompt_tokens": 0}

    agent_descriptions = []
    for name, data in registry.items():
        card = data.get("agent_card", {})
        desc = card.get("description", "No description")
        skills = [s.get("name", str(s)) for s in card.get("skills", [])]
        agent_descriptions.append(
            f"- {name}: {desc} (skills: {', '.join(skills) if skills else 'none'})"
        )

    task_desc = task_input.get("task", "") or json.dumps(task_input, default=str)

    prompt = (
        "You are an agent router for a HIPAA-compliant healthcare AI platform.\n"
        "Given the task below, select the single best agent to handle it.\n"
        'Respond with ONLY a JSON object: {"agent": "<name>", "reason": "<explanation>"}\n\n'
        f"Task: {task_desc}\n\n"
        f"Available agents:\n" + "\n".join(agent_descriptions)
    )

    provider = os.environ.get("LLM_ROUTING_PROVIDER", "openai")

    try:
        if provider == "google":
            return _llm_route_google(prompt, registry, reasoning)
        else:
            return _llm_route_openai(prompt, registry, reasoning)
    except Exception as e:
        logger.warning(f"LLM routing failed, falling back to skill-based: {e}")
        reasoning["error"] = str(e)
        return None, reasoning


def _llm_route_openai(
    prompt: str,
    registry: dict[str, Any],
    reasoning: dict[str, Any],
) -> tuple[str | None, dict[str, Any]]:
    """Route using OpenAI API (synchronous for simplicity in the routing step)."""
    try:
        from openai import OpenAI
    except ImportError:
        reasoning["error"] = "openai package not installed"
        return None, reasoning

    api_key = os.environ.get("OPENAI_API_KEY", "")
    if not api_key:
        reasoning["error"] = "OPENAI_API_KEY not set"
        return None, reasoning

    client = OpenAI(api_key=api_key)
    model = os.environ.get("LLM_ROUTING_MODEL", "gpt-4o-mini")
    reasoning["model"] = model

    response = client.chat.completions.create(
        model=model,
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0,
        max_tokens=200,
    )

    content = response.choices[0].message.content or "{}"
    reasoning["raw_response"] = content
    reasoning["prompt_tokens"] = response.usage.prompt_tokens if response.usage else 0
    reasoning["completion_tokens"] = response.usage.completion_tokens if response.usage else 0

    parsed = json.loads(content)
    agent_name = parsed.get("agent", "")
    reasoning["llm_reason"] = parsed.get("reason", "")

    if agent_name in registry:
        logger.info(f"LLM route: '{agent_name}' -- {parsed.get('reason', '')}")
        return agent_name, reasoning

    reasoning["error"] = f"LLM selected '{agent_name}' which is not in registry"
    return None, reasoning


def _llm_route_google(
    prompt: str,
    registry: dict[str, Any],
    reasoning: dict[str, Any],
) -> tuple[str | None, dict[str, Any]]:
    """Route using Google Gemini API."""
    try:
        import google.generativeai as genai
    except ImportError:
        reasoning["error"] = "google-generativeai package not installed"
        return None, reasoning

    api_key = os.environ.get("GEMINI_API_KEY", "")
    if not api_key:
        reasoning["error"] = "GEMINI_API_KEY not set"
        return None, reasoning

    genai.configure(api_key=api_key)
    model_name = os.environ.get("LLM_ROUTING_MODEL", "gemini-2.0-flash")
    reasoning["model"] = model_name

    model = genai.GenerativeModel(model_name)
    response = model.generate_content(prompt)

    content = response.text or "{}"
    reasoning["raw_response"] = content

    content = content.strip()
    if content.startswith("```"):
        content = content.split("\n", 1)[-1].rsplit("```", 1)[0]

    parsed = json.loads(content)
    agent_name = parsed.get("agent", "")
    reasoning["llm_reason"] = parsed.get("reason", "")

    if agent_name in registry:
        logger.info(f"LLM route (Gemini): '{agent_name}' -- {parsed.get('reason', '')}")
        return agent_name, reasoning

    reasoning["error"] = f"LLM selected '{agent_name}' which is not in registry"
    return None, reasoning
