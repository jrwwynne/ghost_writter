"""Topic Strategist Agent — generates a structured blog outline."""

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
from backend.models.artifacts import Outline

logger = logging.getLogger(__name__)

_PROMPT_FILE = "topic_strategist_v1.txt"
_MODEL_ENV_KEY = "TOPIC_STRATEGIST_MODEL_ID"

# Mock fixture — used when MOCK_BEDROCK=true
_MOCK_OUTLINE = {
    "working_title": "Building a Serverless Blog Writing Pipeline with AWS Step Functions and Bedrock",
    "angle": "A practical walkthrough of orchestrating specialised AI agents to automate high-quality technical content generation at scale.",
    "audience_summary": (
        "You are an AWS solutions architect or senior developer interested in applying generative AI "
        "to real operational workflows. You already understand serverless patterns and want to see a "
        "concrete example of multi-agent orchestration with Step Functions and Amazon Bedrock."
    ),
    "keywords": [
        "AWS Step Functions",
        "Amazon Bedrock",
        "serverless AI",
        "multi-agent orchestration",
        "AWS Lambda",
        "generative AI",
        "content automation",
        "Strands Agents",
        "DynamoDB",
        "S3",
    ],
    "sections": [
        {
            "heading": "Why Automated Technical Content Generation Matters",
            "key_points": [
                "The growing demand for up-to-date AWS technical content",
                "Challenges of manual content production at scale",
                "Where AI-assisted writing adds the most value",
            ],
            "approximate_words": 200,
        },
        {
            "heading": "Architecture Overview: Agents, Orchestration, and Storage",
            "key_points": [
                "High-level system diagram",
                "Role of Step Functions as the orchestration backbone",
                "How Bedrock powers each specialised agent",
                "S3 and DynamoDB as the artefact and state stores",
            ],
            "approximate_words": 300,
        },
        {
            "heading": "Designing the Step Functions Workflow",
            "key_points": [
                "Mapping blog stages to state machine states",
                "Retry logic and error handling",
                "The human-approval WaitForTaskToken pattern",
            ],
            "approximate_words": 300,
        },
        {
            "heading": "Building Specialised Agents with AWS Strands",
            "key_points": [
                "What Strands Agents is and why it was chosen",
                "Topic Strategist, Research, Validation, Writer, Editor, and Metadata agents",
                "Typed input/output contracts per agent",
                "Versioned prompt management",
            ],
            "approximate_words": 350,
        },
        {
            "heading": "Research Without Public Web Access: A Mock Provider Pattern",
            "key_points": [
                "Why unrestricted browsing is risky for automated pipelines",
                "Defining a ResearchProvider interface",
                "Using a curated mock provider for demos and testing",
                "Future path to Bedrock Knowledge Bases",
            ],
            "approximate_words": 200,
        },
        {
            "heading": "Human-in-the-Loop Approval with Step Functions Callbacks",
            "key_points": [
                "How WaitForTaskToken pauses execution",
                "Exposing approve/reject REST endpoints",
                "Storing the task token safely in DynamoDB",
            ],
            "approximate_words": 200,
        },
        {
            "heading": "Deployment with Terraform",
            "key_points": [
                "Module-based Terraform structure",
                "Lambda packaging and layer strategy",
                "Least-privilege IAM policies",
                "Key Terraform outputs",
            ],
            "approximate_words": 200,
        },
        {
            "heading": "Conclusion and Next Steps",
            "key_points": [
                "What we built and what it demonstrates",
                "Known limitations of the MVP",
                "Future enhancements: real retrieval, Slack notifications, CMS publishing",
            ],
            "approximate_words": 150,
        },
    ],
    "estimated_total_words": 1900,
    "prompt_version": "topic_strategist_v1",
}


class TopicStrategistAgent:
    """
    Wraps the Strands Topic Strategist Agent.

    Responsible for generating a structured outline from raw job inputs.
    """

    def __init__(self) -> None:
        self._system_prompt = load_prompt(_PROMPT_FILE)
        self._model_id = get_model_id(_MODEL_ENV_KEY)

    def generate_outline(
        self,
        topic: str,
        audience: str,
        tone: str,
        target_word_count: int,
    ) -> Outline:
        """
        Generate a structured blog outline for the given topic parameters.

        Returns:
            Outline — validated Pydantic model.
        """
        if is_mock_mode():
            logger.info("MOCK_BEDROCK=true — returning fixture outline")
            return Outline.model_validate(_MOCK_OUTLINE)

        agent = build_strands_agent(
            system_prompt=self._system_prompt,
            model_id=self._model_id,
        )

        user_prompt = (
            f"Topic: {topic}\n"
            f"Audience: {audience}\n"
            f"Tone: {tone}\n"
            f"Target word count: {target_word_count}\n\n"
            "Generate a complete blog outline following your instructions exactly."
        )

        logger.info(
            "Invoking Topic Strategist Agent (model: %s)",
            self._model_id,
            extra={"topic": topic},
        )

        raw = invoke_agent(agent, user_prompt)
        data = parse_json_response(raw)
        return Outline.model_validate(data)
