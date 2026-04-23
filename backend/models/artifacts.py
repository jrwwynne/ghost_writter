"""Typed schemas for all workflow artefacts produced by Strands agents."""

from __future__ import annotations

from enum import Enum
from typing import Annotated

from pydantic import BaseModel, Field, HttpUrl


# ─── Topic Strategist Output ─────────────────────────────────────────────────


class OutlineSection(BaseModel):
    heading: str
    key_points: list[str]
    approximate_words: int | None = None


class Outline(BaseModel):
    """Output of the Topic Strategist Agent."""

    working_title: str
    angle: str
    audience_summary: str
    keywords: list[str]
    sections: list[OutlineSection]
    estimated_total_words: int
    prompt_version: str = "topic_strategist_v1"


# ─── Research Agent Output ────────────────────────────────────────────────────


class ResearchClaim(BaseModel):
    """A single claim with supporting evidence, matching the specified research pack format."""

    claim_id: str
    claim_text: str
    source_title: str
    source_url: str  # plain str — Lambda env may not have httpx for URL validation
    evidence_summary: str
    confidence_score: Annotated[float, Field(ge=0.0, le=1.0)]
    ambiguity_notes: str | None = None


class ResearchPack(BaseModel):
    """Output of the Research Agent."""

    topic: str
    claims: list[ResearchClaim]
    total_sources: int
    prompt_version: str = "research_agent_v1"


# ─── Validation Agent Output ──────────────────────────────────────────────────


class ClaimStatus(str, Enum):
    SUPPORTED = "supported"
    WEAKLY_SUPPORTED = "weakly_supported"
    UNSUPPORTED = "unsupported"
    OUTDATED = "outdated"


class ClaimValidation(BaseModel):
    claim_id: str
    claim_text: str
    status: ClaimStatus
    rationale: str
    suggested_fix: str | None = None


class QualityFlag(BaseModel):
    flag_type: str  # e.g. "unsupported_superlative" | "missing_conclusion" | "below_word_count"
    description: str
    severity: str  # "warning" | "error"


class ValidationReport(BaseModel):
    """Output of the Validation Agent."""

    overall_pass: bool
    claim_validations: list[ClaimValidation]
    quality_flags: list[QualityFlag]
    supported_count: int
    weakly_supported_count: int
    unsupported_count: int
    outdated_count: int
    notes: str | None = None
    prompt_version: str = "validation_agent_v1"


# ─── Writer / Editor Output ───────────────────────────────────────────────────


class DraftArtifact(BaseModel):
    """Metadata envelope around a markdown draft."""

    version: str  # e.g. "v1" | "edited"
    word_count: int
    section_count: int
    has_conclusion: bool
    s3_key: str
    prompt_version: str


# ─── Metadata Agent Output ────────────────────────────────────────────────────


class SeoMetadata(BaseModel):
    """Output of the Metadata Agent."""

    title_primary: str
    title_alternatives: list[str]
    meta_description: str
    og_title: str
    og_description: str
    slug: str
    keywords: list[str]
    excerpt: str
    estimated_read_time_minutes: int
    prompt_version: str = "metadata_agent_v1"


# ─── Final Job Outputs ────────────────────────────────────────────────────────


class JobOutputs(BaseModel):
    """Aggregated view of all downloadable artefacts for a completed job."""

    job_id: str
    final_blog_url: str | None = None      # Pre-signed S3 URL
    seo_metadata_url: str | None = None
    linkedin_post_url: str | None = None
    outline_url: str | None = None
    research_pack_url: str | None = None
    validation_report_url: str | None = None
    draft_v1_url: str | None = None
    edited_draft_url: str | None = None
    seo_metadata: SeoMetadata | None = None
    word_count: int | None = None
    expires_in_seconds: int = 3600
