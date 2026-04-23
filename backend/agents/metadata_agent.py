"""Metadata Agent — generates SEO metadata and LinkedIn post from the final draft."""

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
from backend.models.artifacts import SeoMetadata

logger = logging.getLogger(__name__)

_PROMPT_FILE = "metadata_agent_v1.txt"
_MODEL_ENV_KEY = "METADATA_AGENT_MODEL_ID"

_MOCK_METADATA = {
    "title_primary": "Building a Serverless Blog Writing Pipeline with AWS Step Functions and Bedrock",
    "title_alternatives": [
        "How to Orchestrate AI Writing Agents on AWS",
        "AWS Blog Automation: Step Functions, Bedrock, and Strands Agents",
        "Multi-Agent Content Pipelines on AWS: A Practical Guide",
    ],
    "meta_description": (
        "Learn how to build a serverless, multi-agent blog writing pipeline on AWS using "
        "Step Functions, Bedrock, and Strands Agents."
    ),
    "og_title": "Build an AI Blog Writing Machine on AWS",
    "og_description": (
        "A step-by-step guide to orchestrating specialised AI agents on AWS "
        "to automate high-quality technical blog production."
    ),
    "slug": "serverless-blog-writing-pipeline-aws-step-functions-bedrock",
    "keywords": [
        "AWS Step Functions",
        "Amazon Bedrock",
        "Strands Agents",
        "serverless AI",
        "multi-agent orchestration",
        "AWS Lambda",
        "generative AI",
        "content automation",
        "DynamoDB",
        "S3",
    ],
    "excerpt": (
        "Discover how to build a fully automated blog writing pipeline on AWS. "
        "This article walks through a serverless architecture that uses specialised AI agents "
        "to research, draft, validate, and publish technical content — with a human approval step built in."
    ),
    "estimated_read_time_minutes": 8,
    "linkedin_post": (
        "Automating technical blog writing without sacrificing quality is genuinely hard. "
        "Here's how we built an AWS-native pipeline that does it.\n\n"
        "The AWS Blog Writing Machine uses Step Functions to orchestrate six specialised "
        "Bedrock-powered agents: a Topic Strategist, Research Agent, Validation Agent, "
        "Writer, Editor, and Metadata Agent — all deployed via Terraform, all with a "
        "human-in-the-loop approval gate before anything goes public.\n\n"
        "Key design decisions:\n"
        "• Research runs through an abstracted provider interface (no raw web browsing)\n"
        "• Validation checks every major claim against the research pack\n"
        "• Human approval uses Step Functions WaitForTaskToken — the execution literally pauses\n"
        "• Prompts are versioned files, making A/B testing and rollback trivial\n\n"
        "Full code, Terraform, and docs are in the repository — link in the comments. "
        "Happy to answer questions about the architecture.\n\n"
        "#AWS #AmazonBedrock #GenerativeAI #Serverless #StepFunctions"
    ),
    "prompt_version": "metadata_agent_v1",
}


class MetadataAgent:
    """
    Wraps the Strands Metadata Agent.

    Produces SEO metadata and a LinkedIn post from the final approved draft.
    """

    def __init__(self) -> None:
        self._system_prompt = load_prompt(_PROMPT_FILE)
        self._model_id = get_model_id(_MODEL_ENV_KEY)

    def generate_metadata(self, final_draft: str) -> tuple[SeoMetadata, str]:
        """
        Generate SEO metadata and a LinkedIn post.

        Returns:
            Tuple of (SeoMetadata, linkedin_post_text)
        """
        if is_mock_mode():
            logger.info("MOCK_BEDROCK=true — returning fixture metadata")
            data = dict(_MOCK_METADATA)
            linkedin = data.pop("linkedin_post")
            return SeoMetadata.model_validate(data), linkedin

        agent = build_strands_agent(
            system_prompt=self._system_prompt,
            model_id=self._model_id,
        )

        user_prompt = (
            f"Final Draft:\n{final_draft}\n\n"
            "Generate complete SEO metadata and a LinkedIn post following your instructions."
        )

        logger.info("Invoking Metadata Agent (model: %s)", self._model_id)

        raw = invoke_agent(agent, user_prompt)
        data = parse_json_response(raw)

        linkedin_post = data.pop("linkedin_post", "")
        metadata = SeoMetadata.model_validate(data)
        return metadata, linkedin_post
