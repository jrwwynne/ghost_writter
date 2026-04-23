"""
Base agent module — shared utilities for all Strands-based agents.

Design notes:
  - Model selection is controlled via environment variables so model IDs can
    be swapped without code changes.
  - Each agent loads its system prompt from a versioned file under /prompts.
  - The Bedrock provider is the default; the abstraction makes it trivial to
    swap to OpenAI or a local model for testing.
  - When MOCK_BEDROCK=true (local dev), agents return pre-baked fixture
    responses instead of calling Bedrock.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

# Path to the prompts directory relative to this file's package root
_PROMPTS_DIR = Path(__file__).parent.parent / "prompts"

# Default model used when no agent-specific override is set
_DEFAULT_MODEL_ID = "anthropic.claude-3-5-sonnet-20241022-v2:0"


def load_prompt(filename: str) -> str:
    """Load a prompt from the versioned prompts directory."""
    path = _PROMPTS_DIR / filename
    if not path.exists():
        raise FileNotFoundError(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8")


def get_model_id(agent_env_key: str | None = None) -> str:
    """
    Resolve the model ID for an agent.

    Priority:
      1. Agent-specific env var (e.g. TOPIC_STRATEGIST_MODEL_ID)
      2. BEDROCK_MODEL_ID (global default)
      3. Hardcoded default
    """
    if agent_env_key:
        specific = os.environ.get(agent_env_key, "").strip()
        if specific:
            return specific
    return os.environ.get("BEDROCK_MODEL_ID", _DEFAULT_MODEL_ID)


def get_bedrock_region() -> str:
    return os.environ.get("BEDROCK_REGION", os.environ.get("AWS_REGION", "us-east-1"))


def is_mock_mode() -> bool:
    """Return True if MOCK_BEDROCK=true (local dev / test mode)."""
    return os.environ.get("MOCK_BEDROCK", "false").lower() in ("true", "1", "yes")


def build_strands_agent(
    system_prompt: str,
    model_id: str,
    tools: list | None = None,
):
    """
    Construct a Strands Agent with a Bedrock model.

    Returns the Agent instance ready for invocation.

    Dependency on strands-agents is imported inside this function so that the
    rest of the codebase can be imported (for tests, type checking, etc.)
    without requiring the SDK to be installed locally if MOCK_BEDROCK=true.
    """
    try:
        from strands import Agent
        from strands.models import BedrockModel
    except ImportError as exc:
        raise ImportError(
            "strands-agents is not installed. Run: pip install strands-agents"
        ) from exc

    region = get_bedrock_region()
    model = BedrockModel(
        model_id=model_id,
        region_name=region,
    )

    kwargs: dict[str, Any] = {
        "system_prompt": system_prompt,
        "model": model,
    }
    if tools:
        kwargs["tools"] = tools

    return Agent(**kwargs)


def invoke_agent(agent: Any, prompt: str) -> str:
    """
    Invoke a Strands agent and return the final text response.

    Strands agents return an AgentResult object; we extract the string content.
    """
    result = agent(prompt)
    # strands AgentResult supports str() coercion
    return str(result)


def parse_json_response(raw: str) -> dict[str, Any]:
    """
    Safely parse a JSON response from an agent.

    Handles agents that wrap their JSON in markdown code fences.
    """
    text = raw.strip()

    # Strip markdown fences if present
    if text.startswith("```"):
        lines = text.splitlines()
        # Remove first and last fence lines
        inner = lines[1:-1] if lines[-1].strip() == "```" else lines[1:]
        text = "\n".join(inner).strip()

    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        logger.error("Failed to parse agent JSON response: %s\nRaw response:\n%s", exc, raw[:500])
        raise ValueError(f"Agent returned invalid JSON: {exc}") from exc
