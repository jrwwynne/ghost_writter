"""Unit tests for domain models and Pydantic schemas."""

from __future__ import annotations

import pytest

from backend.models.api import CreateJobRequest, RejectJobRequest
from backend.models.artifacts import (
    ClaimStatus,
    ClaimValidation,
    Outline,
    OutlineSection,
    ResearchClaim,
    ResearchPack,
    ValidationReport,
)
from backend.models.job import ApprovalState, Job, JobStage, JobStatus


class TestJob:
    def test_default_status_is_pending(self):
        job = Job(topic="AWS Lambda", audience="devs", tone="technical", target_word_count=1000)
        assert job.status == JobStatus.PENDING

    def test_mark_stage_started_updates_status(self):
        job = Job(topic="AWS Lambda", audience="devs", tone="technical", target_word_count=1000)
        job.mark_stage_started(JobStage.GENERATE_OUTLINE)
        assert job.status == JobStatus.RUNNING
        assert job.current_stage == JobStage.GENERATE_OUTLINE
        assert len(job.stage_history) == 1
        assert job.stage_history[0].status == "in_progress"

    def test_mark_stage_completed(self):
        job = Job(topic="AWS Lambda", audience="devs", tone="technical", target_word_count=1000)
        job.mark_stage_started(JobStage.GENERATE_OUTLINE)
        job.mark_stage_completed(JobStage.GENERATE_OUTLINE)
        assert job.stage_history[0].status == "completed"
        assert job.stage_history[0].completed_at is not None

    def test_mark_stage_failed(self):
        job = Job(topic="AWS Lambda", audience="devs", tone="technical", target_word_count=1000)
        job.mark_stage_started(JobStage.RESEARCH_SOURCES)
        job.mark_stage_failed(JobStage.RESEARCH_SOURCES, "Network timeout")
        assert job.status == JobStatus.FAILED
        assert job.error_message == "Network timeout"
        assert job.error_stage == JobStage.RESEARCH_SOURCES

    def test_to_dynamo_item_includes_pk(self):
        job = Job(topic="AWS Lambda", audience="devs", tone="technical", target_word_count=1000)
        item = job.to_dynamo_item()
        assert "pk" in item
        assert item["pk"] == job.job_id

    def test_from_dynamo_item_roundtrip(self):
        job = Job(topic="AWS Lambda", audience="devs", tone="technical", target_word_count=1000)
        item = job.to_dynamo_item()
        restored = Job.from_dynamo_item(item)
        assert restored.job_id == job.job_id
        assert restored.topic == job.topic


class TestCreateJobRequest:
    def test_valid_request(self):
        req = CreateJobRequest(
            topic="Building cost-optimised serverless pipelines on AWS",
            audience="AWS architects",
            tone="technical",
            targetWordCount=1200,
        )
        assert req.topic == "Building cost-optimised serverless pipelines on AWS"
        assert req.target_word_count == 1200

    def test_topic_too_short_raises(self):
        with pytest.raises(Exception):
            CreateJobRequest(
                topic="AWS",  # < 10 chars
                audience="developers",
                targetWordCount=1000,
            )

    def test_placeholder_topic_raises(self):
        with pytest.raises(Exception):
            CreateJobRequest(
                topic="placeholder",
                audience="developers",
                targetWordCount=1000,
            )

    def test_word_count_below_minimum_raises(self):
        with pytest.raises(Exception):
            CreateJobRequest(
                topic="A real topic about AWS S3 performance tuning",
                audience="developers",
                targetWordCount=100,  # below 500
            )


class TestRejectJobRequest:
    def test_requires_feedback(self):
        with pytest.raises(Exception):
            RejectJobRequest(feedback="short")  # < 10 chars

    def test_valid_feedback(self):
        req = RejectJobRequest(feedback="Please add more detail about IAM permissions.")
        assert len(req.feedback) > 10


class TestValidationReport:
    def test_overall_pass_true(self):
        report = ValidationReport(
            overall_pass=True,
            claim_validations=[
                ClaimValidation(
                    claim_id="c1",
                    claim_text="Lambda is serverless.",
                    status=ClaimStatus.SUPPORTED,
                    rationale="AWS docs confirm.",
                    suggested_fix=None,
                )
            ],
            quality_flags=[],
            supported_count=1,
            weakly_supported_count=0,
            unsupported_count=0,
            outdated_count=0,
        )
        assert report.overall_pass is True

    def test_claim_status_enum(self):
        assert ClaimStatus.SUPPORTED == "supported"
        assert ClaimStatus.UNSUPPORTED == "unsupported"


class TestResearchPack:
    def test_valid_pack(self):
        pack = ResearchPack(
            topic="AWS Step Functions",
            claims=[
                ResearchClaim(
                    claim_id="claim_001",
                    claim_text="Step Functions orchestrates distributed apps.",
                    source_title="AWS Step Functions docs",
                    source_url="https://aws.amazon.com/step-functions/",
                    evidence_summary="Step Functions is a serverless orchestration service.",
                    confidence_score=0.95,
                )
            ],
            total_sources=1,
        )
        assert pack.total_sources == 1
        assert pack.claims[0].confidence_score == 0.95

    def test_confidence_score_out_of_range_raises(self):
        with pytest.raises(Exception):
            ResearchClaim(
                claim_id="c1",
                claim_text="Some claim.",
                source_title="Test",
                source_url="https://example.com",
                evidence_summary="Some evidence.",
                confidence_score=1.5,  # > 1.0
            )
