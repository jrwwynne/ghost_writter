"""Research Agent — synthesises source records into a structured research pack."""

from __future__ import annotations

import json
import logging

from backend.agents.base import (
    build_strands_agent,
    get_model_id,
    invoke_agent,
    is_mock_mode,
    load_prompt,
    parse_json_response,
)
from backend.models.artifacts import Outline, ResearchPack
from backend.services.research import ResearchProvider, SourceRecord, get_research_provider

logger = logging.getLogger(__name__)

_PROMPT_FILE = "research_agent_v1.txt"
_MODEL_ENV_KEY = "RESEARCH_AGENT_MODEL_ID"


def _sources_to_json(sources: list[SourceRecord]) -> str:
    return json.dumps(
        [
            {
                "claim_id": s.claim_id,
                "claim_text": s.claim_text,
                "source_title": s.source_title,
                "source_url": s.source_url,
                "evidence_summary": s.evidence_summary,
                "confidence_score": s.confidence_score,
                "ambiguity_notes": s.ambiguity_notes,
            }
            for s in sources
        ],
        indent=2,
    )


class ResearchAgent:
    """
    Wraps the Strands Research Agent.

    First retrieves source records via the configured ResearchProvider,
    then asks the LLM to synthesise them into a structured research pack.
    """

    def __init__(self, research_provider: ResearchProvider | None = None) -> None:
        self._system_prompt = load_prompt(_PROMPT_FILE)
        self._model_id = get_model_id(_MODEL_ENV_KEY)
        self._provider = research_provider or get_research_provider()

    def build_research_pack(self, topic: str, outline: Outline) -> ResearchPack:
        """
        Retrieve sources via the provider, then synthesise into a ResearchPack.

        In mock mode, uses the provider's pre-built records and skips LLM synthesis
        to produce a fast, deterministic fixture pack.
        """
        # Always retrieve sources — the provider handles mock/real
        sources = self._provider.search(topic)
        logger.info(
            "Research provider '%s' returned %d sources",
            self._provider.name,
            len(sources),
            extra={"topic": topic},
        )

        if is_mock_mode():
            logger.info("MOCK_BEDROCK=true — building research pack from raw source records")
            return ResearchPack(
                topic=topic,
                claims=[
                    {
                        "claim_id": s.claim_id,
                        "claim_text": s.claim_text,
                        "source_title": s.source_title,
                        "source_url": s.source_url,
                        "evidence_summary": s.evidence_summary,
                        "confidence_score": s.confidence_score,
                        "ambiguity_notes": s.ambiguity_notes,
                    }
                    for s in sources
                ],
                total_sources=len(sources),
                prompt_version="research_agent_v1",
            )

        agent = build_strands_agent(
            system_prompt=self._system_prompt,
            model_id=self._model_id,
        )

        user_prompt = (
            f"Topic: {topic}\n\n"
            f"Outline:\n{outline.model_dump_json(indent=2)}\n\n"
            f"Sources:\n{_sources_to_json(sources)}\n\n"
            "Synthesise the sources into a structured research pack following your instructions."
        )

        logger.info(
            "Invoking Research Agent (model: %s, sources: %d)",
            self._model_id,
            len(sources),
            extra={"topic": topic},
        )

        raw = invoke_agent(agent, user_prompt)
        data = parse_json_response(raw)
        return ResearchPack.model_validate(data)
