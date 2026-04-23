"""Writer Agent — produces a full Markdown draft from outline and research pack."""

from __future__ import annotations

import logging

from backend.agents.base import (
    build_strands_agent,
    get_model_id,
    invoke_agent,
    is_mock_mode,
    load_prompt,
)
from backend.models.artifacts import Outline, ResearchPack

logger = logging.getLogger(__name__)

_PROMPT_FILE = "writer_agent_v1.txt"
_MODEL_ENV_KEY = "WRITER_AGENT_MODEL_ID"

_MOCK_DRAFT = """\
# Building a Serverless Blog Writing Pipeline with AWS Step Functions and Bedrock

Generative AI is transforming how engineering teams create technical content. Rather than treating content production as a separate, manual process, teams can orchestrate specialised AI agents to research, draft, validate, and polish articles at scale — all within AWS, all without leaving the infrastructure you already know.

This article walks through the architecture of the **AWS Blog Writing Machine**: a serverless pipeline that uses AWS Step Functions to orchestrate a sequence of Amazon Bedrock-powered agents, from outline generation through to human-approved publication.

## Why Automated Technical Content Generation Matters

Technical blog content decays quickly. AWS releases hundreds of feature updates each year, and blog articles written even twelve months ago may reference deprecated APIs, outdated pricing tiers, or superseded architectural patterns. Keeping a library of accurate, well-structured technical articles up to date is genuinely difficult at scale.

AI-assisted writing doesn't eliminate human expertise — it extends it. The value isn't in replacing writers; it's in handling the structural scaffolding (research synthesis, claim validation, SEO metadata) so that human reviewers can focus on substance and accuracy.

## Architecture Overview: Agents, Orchestration, and Storage

The system uses a clear separation of concerns:

- **AWS Step Functions** controls stage progression, retries, and the human approval gate
- **Amazon Bedrock** powers six specialised Strands agents (Topic Strategist, Research, Validation, Writer, Editor, Metadata)
- **AWS Lambda** hosts each agent as an independently deployable function
- **Amazon S3** stores all artefacts (outlines, drafts, research packs, final outputs)
- **Amazon DynamoDB** holds job metadata, stage status, approval tokens, and artefact locations
- **Amazon API Gateway** exposes the REST API consumed by the React frontend

[Amazon S3](https://aws.amazon.com/s3/) provides 99.999999999% (eleven nines) of data durability by automatically replicating objects across multiple Availability Zones — a strong guarantee for storing content artefacts that may need to be retrieved months later.

## Designing the Step Functions Workflow

The workflow is a **Standard Workflow** (not Express), chosen because it can span hours — necessary for a human approval step that may sit pending for a working day.

Each stage maps to a single Lambda invocation:

1. `CreateJobContext` — initialises the DynamoDB record
2. `GenerateOutline` — Topic Strategist Agent
3. `ResearchSources` — Research Agent + provider lookup
4. `ValidateClaims` — Validation Agent cross-references draft claims
5. `DraftArticle` — Writer Agent produces markdown
6. `EditArticle` — Editor Agent refines the draft
7. `GenerateMetadata` — Metadata Agent creates SEO data and LinkedIn post
8. `AwaitHumanApproval` — pauses using `.waitForTaskToken`
9. `FinaliseOutputs` — copies approved draft to `final/` prefix
10. `CompleteJob` — marks the job complete in DynamoDB

The approval stage uses the [WaitForTaskToken](https://docs.aws.amazon.com/step-functions/latest/dg/connect-to-resource.html) pattern. The task token is stored in DynamoDB, and the REST API uses `SendTaskSuccess` or `SendTaskFailure` to resume or reject the execution.

## Building Specialised Agents with AWS Strands

[AWS Strands Agents](https://github.com/strands-agents/sdk-python) is an open-source Python SDK that takes a model-driven approach to agentic AI. Developers define a system prompt and optional tools; the SDK handles the agentic loop, tool execution, and Bedrock integration.

Each agent in this pipeline has:
- A versioned system prompt stored under `/prompts`
- A typed Pydantic input/output schema
- A thin Python wrapper class that manages model selection via environment variables

This design makes it straightforward to:
- Swap the underlying model without touching agent logic
- Version and audit prompts independently
- Test agents in isolation using mock mode (`MOCK_BEDROCK=true`)

[AWS Lambda](https://aws.amazon.com/lambda/) runs each agent on demand, scaling to zero between jobs and eliminating the need to manage long-running compute.

## Research Without Public Web Access

Unrestricted public web browsing in an automated pipeline introduces risks: hallucinated URLs, outdated pages, and content that violates licensing. Instead, this pipeline uses a **ResearchProvider abstraction** with a mock implementation that returns curated AWS documentation records for demo purposes.

The interface is simple:

```python
class ResearchProvider(ABC):
    @abstractmethod
    def search(self, topic: str, claims: list[str] | None = None) -> list[SourceRecord]:
        ...
```

Switching to a real provider — Brave Search, Tavily, or [Amazon Bedrock Knowledge Bases](https://aws.amazon.com/bedrock/knowledge-bases/) — requires implementing this interface and setting the `RESEARCH_PROVIDER` environment variable. No agent code changes required.

## Human-in-the-Loop Approval

After the Editor Agent completes, the workflow pauses at `AwaitHumanApproval`. The Step Functions runtime issues a task token, which the Lambda handler stores in [Amazon DynamoDB](https://aws.amazon.com/dynamodb/) alongside the job record.

DynamoDB delivers single-digit millisecond performance at any scale — reading back a task token for a given job ID is fast and consistent regardless of the number of concurrent jobs.

The React frontend polls the job status endpoint. When the status transitions to `awaiting_approval`, it renders the edited draft and surfaces Approve / Reject controls. The API then calls `SendTaskSuccess` or `SendTaskFailure` to resume or terminate the execution.

## Deployment with Terraform

All infrastructure is defined in Terraform with a module-based layout:

```
infra/
  modules/
    api/          # API Gateway
    lambda/       # Lambda functions and layer
    step_functions/
    s3/
    dynamodb/
    iam/
    eventbridge/
  environments/
    dev/          # dev-specific wiring
```

[Amazon API Gateway](https://aws.amazon.com/api-gateway/) handles up to hundreds of thousands of concurrent API calls, making it appropriate for the event-driven webhook and polling pattern used by the frontend.

IAM roles follow least-privilege principles: each Lambda function has its own execution role granting only the permissions it needs (e.g. the Writer Agent role has no S3 read access to research packs it doesn't need).

## Conclusion and Next Steps

The AWS Blog Writing Machine demonstrates how serverless AWS services can be composed into a coherent, production-minded AI pipeline with a genuine human-in-the-loop approval step. The MVP intentionally keeps scope tight: one research provider, one model, one environment.

The obvious next steps are:
- Integrating a real retrieval source (Brave Search or Bedrock Knowledge Bases)
- Adding Slack or email notifications when jobs await approval
- Publishing approved articles directly to a headless CMS
- Introducing model evaluation and prompt regression tests

The architecture is designed to grow. Each agent is independently deployable; each prompt is independently versioned; each infrastructure component is an isolated Terraform module.
"""


class WriterAgent:
    """
    Wraps the Strands Writer Agent.

    Produces a full Markdown draft given an outline and research pack.
    """

    def __init__(self) -> None:
        self._system_prompt = load_prompt(_PROMPT_FILE)
        self._model_id = get_model_id(_MODEL_ENV_KEY)

    def write_draft(
        self,
        outline: Outline,
        research_pack: ResearchPack,
        style_guide: dict | None = None,
    ) -> str:
        """
        Generate a full Markdown draft.

        Returns:
            Raw Markdown string (begins with # H1 title).
        """
        if is_mock_mode():
            logger.info("MOCK_BEDROCK=true — returning fixture draft")
            return _MOCK_DRAFT

        agent = build_strands_agent(
            system_prompt=self._system_prompt,
            model_id=self._model_id,
        )

        guide = style_guide or {}
        user_prompt = (
            f"Outline:\n{outline.model_dump_json(indent=2)}\n\n"
            f"Research Pack:\n{research_pack.model_dump_json(indent=2)}\n\n"
            f"Style Guide:\n{guide}\n\n"
            "Write the complete Markdown article following your instructions."
        )

        logger.info(
            "Invoking Writer Agent (model: %s, target_words: %d)",
            self._model_id,
            outline.estimated_total_words,
        )

        return invoke_agent(agent, user_prompt)
