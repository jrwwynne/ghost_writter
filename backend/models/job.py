"""Core job domain model and status enumerations."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class JobStatus(str, Enum):
    """Top-level lifecycle status of a blog generation job."""

    PENDING = "pending"
    RUNNING = "running"
    AWAITING_APPROVAL = "awaiting_approval"
    APPROVED = "approved"
    REJECTED = "rejected"
    COMPLETED = "completed"
    FAILED = "failed"


class JobStage(str, Enum):
    """Granular workflow stage, maps 1-to-1 with Step Functions states."""

    CREATE_JOB_CONTEXT = "CreateJobContext"
    GENERATE_OUTLINE = "GenerateOutline"
    RESEARCH_SOURCES = "ResearchSources"
    VALIDATE_CLAIMS = "ValidateClaims"
    DRAFT_ARTICLE = "DraftArticle"
    EDIT_ARTICLE = "EditArticle"
    GENERATE_METADATA = "GenerateMetadata"
    AWAIT_HUMAN_APPROVAL = "AwaitHumanApproval"
    FINALISE_OUTPUTS = "FinaliseOutputs"
    COMPLETE_JOB = "CompleteJob"
    FAILED = "Failed"


class ApprovalState(str, Enum):
    """State of the human approval gate."""

    NOT_REQUIRED = "not_required"
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"


class ArtifactLocations(BaseModel):
    """S3 keys for all generated artefacts. Keys are populated as each stage completes."""

    input_json: str | None = None
    outline_json: str | None = None
    research_pack_json: str | None = None
    validation_report_json: str | None = None
    draft_v1_md: str | None = None
    edited_draft_md: str | None = None
    final_blog_md: str | None = None
    seo_metadata_json: str | None = None
    linkedin_post_md: str | None = None


class StageRecord(BaseModel):
    """Audit record for a single workflow stage execution."""

    stage: JobStage
    status: str  # "in_progress" | "completed" | "failed"
    started_at: str
    completed_at: str | None = None
    error: str | None = None


class Job(BaseModel):
    """
    Central job record stored in DynamoDB.

    All mutable state lives here. Step Functions tracks execution state
    separately; DynamoDB is the source of truth for the application layer.
    """

    job_id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    status: JobStatus = JobStatus.PENDING
    current_stage: JobStage | None = None

    # Input parameters
    topic: str
    audience: str
    tone: str
    target_word_count: int

    # Approval
    approval_state: ApprovalState = ApprovalState.NOT_REQUIRED
    approval_token: str | None = None  # Step Functions task token
    reviewer_feedback: str | None = None

    # Execution
    step_functions_execution_arn: str | None = None
    stage_history: list[StageRecord] = Field(default_factory=list)

    # Artefact locations (S3 keys)
    artifacts: ArtifactLocations = Field(default_factory=ArtifactLocations)

    # Error tracking
    error_message: str | None = None
    error_stage: JobStage | None = None

    # Prompt versions used (for reproducibility)
    prompt_versions: dict[str, str] = Field(default_factory=dict)

    # Timestamps (ISO-8601 UTC)
    created_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )
    updated_at: str = Field(
        default_factory=lambda: datetime.now(timezone.utc).isoformat()
    )

    def mark_stage_started(self, stage: JobStage) -> None:
        self.current_stage = stage
        self.status = JobStatus.RUNNING
        self.stage_history.append(
            StageRecord(
                stage=stage,
                status="in_progress",
                started_at=datetime.now(timezone.utc).isoformat(),
            )
        )
        self._touch()

    def mark_stage_completed(self, stage: JobStage) -> None:
        for record in reversed(self.stage_history):
            if record.stage == stage and record.status == "in_progress":
                record.status = "completed"
                record.completed_at = datetime.now(timezone.utc).isoformat()
                break
        self._touch()

    def mark_stage_failed(self, stage: JobStage, error: str) -> None:
        self.status = JobStatus.FAILED
        self.error_message = error
        self.error_stage = stage
        for record in reversed(self.stage_history):
            if record.stage == stage and record.status == "in_progress":
                record.status = "failed"
                record.completed_at = datetime.now(timezone.utc).isoformat()
                record.error = error
                break
        self._touch()

    def _touch(self) -> None:
        self.updated_at = datetime.now(timezone.utc).isoformat()

    def to_dynamo_item(self) -> dict[str, Any]:
        """Serialise to a DynamoDB-compatible dict."""
        data = self.model_dump(mode="json")
        # DynamoDB primary key
        data["pk"] = self.job_id
        return data

    @classmethod
    def from_dynamo_item(cls, item: dict[str, Any]) -> "Job":
        """Deserialise from a DynamoDB item."""
        item.pop("pk", None)
        return cls.model_validate(item)
