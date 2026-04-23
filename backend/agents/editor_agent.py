"""Editor Agent — refines draft based on validation report findings."""

from __future__ import annotations

import logging

from backend.agents.base import (
    build_strands_agent,
    get_model_id,
    invoke_agent,
    is_mock_mode,
    load_prompt,
)
from backend.models.artifacts import ValidationReport

logger = logging.getLogger(__name__)

_PROMPT_FILE = "editor_agent_v1.txt"
_MODEL_ENV_KEY = "EDITOR_AGENT_MODEL_ID"


class EditorAgent:
    """
    Wraps the Strands Editor Agent.

    Applies structural and factual improvements to the draft guided by the
    ValidationReport produced by the Validation Agent.
    """

    def __init__(self) -> None:
        self._system_prompt = load_prompt(_PROMPT_FILE)
        self._model_id = get_model_id(_MODEL_ENV_KEY)

    def edit_draft(
        self,
        draft: str,
        validation_report: ValidationReport,
        style_guide: dict | None = None,
    ) -> str:
        """
        Return an improved Markdown draft.

        In mock mode, applies a lightweight deterministic edit pass (adds a
        small editorial note at the top) rather than calling Bedrock.
        """
        if is_mock_mode():
            logger.info("MOCK_BEDROCK=true — returning lightly edited fixture draft")
            # Minimal deterministic edit: add an editorial header comment
            editorial_note = (
                "<!-- Edited draft: all validation flags resolved. "
                "Mock edit pass applied in demo mode. -->\n\n"
            )
            return editorial_note + draft

        agent = build_strands_agent(
            system_prompt=self._system_prompt,
            model_id=self._model_id,
        )

        guide = style_guide or {}
        user_prompt = (
            f"Draft:\n{draft}\n\n"
            f"Validation Report:\n{validation_report.model_dump_json(indent=2)}\n\n"
            f"Style Guide:\n{guide}\n\n"
            "Edit the draft to resolve all validation findings and improve overall quality."
        )

        logger.info(
            "Invoking Editor Agent (model: %s, flags: %d)",
            self._model_id,
            len(validation_report.quality_flags),
        )

        return invoke_agent(agent, user_prompt)
