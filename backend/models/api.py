"""API request and response schemas for the REST layer."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field, field_validator

from backend.models.job import ApprovalState, ArtifactLocations, JobStage, JobStatus, StageRecord


# ─── Requests ─────────────────────────────────────────────────────────────────


class CreateJobRequest(BaseModel):
    topic: str = Field(..., min_length=10, max_length=500, description="Blog topic or title idea")
    audience: str = Field(..., min_length=5, max_length=200, description="Target readership")
    tone: str = Field(
        default="technical",
        description="Writing tone, e.g. 'technical', 'conversational', 'executive'",
    )
    target_word_count: int = Field(
        default=1500,
        ge=500,
        le=10000,
        alias="targetWordCount",
        description="Desired word count for the finished article",
    )

    model_config = {"populate_by_name": True}

    @field_validator("topic")
    @classmethod
    def topic_not_placeholder(cls, v: str) -> str:
        placeholders = {"todo", "tbd", "placeholder", "test", "example topic"}
        if v.strip().lower() in placeholders:
            raise ValueError("Please provide a real topic rather than a placeholder.")
        return v.strip()


class ApproveJobRequest(BaseModel):
    comment: str | None = Field(
        default=None, max_length=2000, description="Optional reviewer comment on approval"
    )


class RejectJobRequest(BaseModel):
    feedback: str = Field(
        ..., min_length=10, max_length=2000, description="Reason for rejection / requested changes"
    )


# ─── Responses ────────────────────────────────────────────────────────────────


class CreateJobResponse(BaseModel):
    job_id: str
    status: JobStatus
    message: str


class GetJobResponse(BaseModel):
    job_id: str
    status: JobStatus
    current_stage: JobStage | None
    topic: str
    audience: str
    tone: str
    target_word_count: int
    approval_state: ApprovalState
    reviewer_feedback: str | None
    artifacts: ArtifactLocations
    stage_history: list[StageRecord]
    error_message: str | None
    created_at: str
    updated_at: str


class GetJobOutputsResponse(BaseModel):
    job_id: str
    status: JobStatus
    # Pre-signed S3 URLs for each artefact (valid for 1 hour)
    final_blog_url: str | None = None
    seo_metadata_url: str | None = None
    linkedin_post_url: str | None = None
    outline_url: str | None = None
    research_pack_url: str | None = None
    validation_report_url: str | None = None
    draft_v1_url: str | None = None
    edited_draft_url: str | None = None


class ErrorResponse(BaseModel):
    detail: str
    job_id: str | None = None
    stage: str | None = None
