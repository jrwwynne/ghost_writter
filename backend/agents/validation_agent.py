"""Validation Agent — fact-checks draft claims against the research pack."""

from __future__ import annotations

import logging

from backend.agents.base import (
    build_strands_agent,
    get_model_id,
    invoke_agent,
    is_mock_mode,
    load_prompt,
    parse_json_response,
)
from backend.models.artifacts import (
    ClaimStatus,
    ClaimValidation,
    Outline,
    QualityFlag,
    ResearchPack,
    ValidationReport,
)

logger = logging.getLogger(__name__)

_PROMPT_FILE = "validation_agent_v1.txt"
_MODEL_ENV_KEY = "VALIDATION_AGENT_MODEL_ID"

_MOCK_REPORT = ValidationReport(
    overall_pass=True,
    claim_validations=[
        ClaimValidation(
            claim_id="claim_001",
            claim_text="Amazon S3 provides 99.999999999% data durability.",
            status=ClaimStatus.SUPPORTED,
            rationale="Directly stated in AWS S3 documentation (confidence: 0.99).",
            suggested_fix=None,
        ),
        ClaimValidation(
            claim_id="claim_002",
            claim_text="AWS Lambda runs code without provisioning servers.",
            status=ClaimStatus.SUPPORTED,
            rationale="AWS Lambda documentation confirms serverless compute model (confidence: 0.98).",
            suggested_fix=None,
        ),
        ClaimValidation(
            claim_id="claim_003",
            claim_text="Amazon Bedrock provides a unified API for foundation models.",
            status=ClaimStatus.SUPPORTED,
            rationale="AWS Bedrock product page confirms multi-provider FM access (confidence: 0.97).",
            suggested_fix=None,
        ),
    ],
    quality_flags=[],
    supported_count=3,
    weakly_supported_count=0,
    unsupported_count=0,
    outdated_count=0,
    notes="Mock validation report — all claims pass in demo mode.",
    prompt_version="validation_agent_v1",
)


class ValidationAgent:
    """
    Wraps the Strands Validation Agent.

    Extracts claims from the draft and cross-references them with the
    research pack to produce a structured validation report.
    """

    def __init__(self) -> None:
        self._system_prompt = load_prompt(_PROMPT_FILE)
        self._model_id = get_model_id(_MODEL_ENV_KEY)

    def validate(
        self,
        draft: str,
        research_pack: ResearchPack,
        outline: Outline,
    ) -> ValidationReport:
        """
        Validate the draft against the research pack and return a ValidationReport.
        """
        if is_mock_mode():
            logger.info("MOCK_BEDROCK=true — returning fixture validation report")
            return _MOCK_REPORT

        agent = build_strands_agent(
            system_prompt=self._system_prompt,
            model_id=self._model_id,
        )

        user_prompt = (
            f"Draft:\n{draft}\n\n"
            f"Research Pack:\n{research_pack.model_dump_json(indent=2)}\n\n"
            f"Outline:\n{outline.model_dump_json(indent=2)}\n\n"
            "Validate all major technical claims and return a validation report."
        )

        logger.info(
            "Invoking Validation Agent (model: %s)", self._model_id
        )

        raw = invoke_agent(agent, user_prompt)
        data = parse_json_response(raw)
        return ValidationReport.model_validate(data)
