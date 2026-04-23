"""
Job Service — coordinates job lifecycle operations.

This is the primary business-logic layer. It orchestrates DynamoDB reads/writes
and delegates to WorkflowService for Step Functions interactions.
"""

from __future__ import annotations

import logging
import os
from datetime import datetime, timezone

from backend.models.api import (
    ApproveJobRequest,
    CreateJobRequest,
    CreateJobResponse,
    GetJobOutputsResponse,
    GetJobResponse,
    RejectJobRequest,
)
from backend.models.job import ApprovalState, Job, JobStatus
from backend.repositories.dynamodb_repo import DynamoDBRepository
from backend.repositories.s3_repo import S3Repository
from backend.services.workflow_service import WorkflowService

logger = logging.getLogger(__name__)


class JobService:
    """
    Orchestrates the job lifecycle from submission to completion.

    All state mutations go through this service. Lambda handlers and API routes
    both use JobService — never bypass it to call repositories directly.
    """

    def __init__(
        self,
        db: DynamoDBRepository | None = None,
        s3: S3Repository | None = None,
        workflow: WorkflowService | None = None,
    ) -> None:
        self._db = db or DynamoDBRepository()
        self._s3 = s3 or S3Repository()
        self._workflow = workflow or WorkflowService()

    # ─── Create ───────────────────────────────────────────────────────────────

    def create_job(self, request: CreateJobRequest) -> CreateJobResponse:
        """
        Create a new job record and start the Step Functions execution.

        Returns immediately — the workflow runs asynchronously.
        """
        job = Job(
            topic=request.topic,
            audience=request.audience,
            tone=request.tone,
            target_word_count=request.target_word_count,
        )

        # Persist initial state
        self._db.put_job(job)
        logger.info("Job created", extra={"job_id": job.job_id})

        # Upload job input to S3
        input_key = self._s3.input_key(job.job_id)
        self._s3.put_json(input_key, request.model_dump())
        job.artifacts.input_json = input_key

        # Start Step Functions execution
        execution_arn = self._workflow.start_execution(
            job_id=job.job_id,
            topic=job.topic,
            audience=job.audience,
            tone=job.tone,
            target_word_count=job.target_word_count,
        )
        job.step_functions_execution_arn = execution_arn
        job.status = JobStatus.RUNNING

        self._db.put_job(job)

        return CreateJobResponse(
            job_id=job.job_id,
            status=job.status,
            message="Job submitted. The blog will be generated asynchronously.",
        )

    # ─── Read ─────────────────────────────────────────────────────────────────

    def get_job(self, job_id: str) -> GetJobResponse:
        """Return the current state of a job."""
        job = self._db.get_job_or_raise(job_id)
        return GetJobResponse(
            job_id=job.job_id,
            status=job.status,
            current_stage=job.current_stage,
            topic=job.topic,
            audience=job.audience,
            tone=job.tone,
            target_word_count=job.target_word_count,
            approval_state=job.approval_state,
            reviewer_feedback=job.reviewer_feedback,
            artifacts=job.artifacts,
            stage_history=job.stage_history,
            error_message=job.error_message,
            created_at=job.created_at,
            updated_at=job.updated_at,
        )

    def get_job_outputs(self, job_id: str) -> GetJobOutputsResponse:
        """Return pre-signed URLs for all artefacts of a completed job."""
        job = self._db.get_job_or_raise(job_id)
        arts = job.artifacts

        def presign(key: str | None) -> str | None:
            return self._s3.presign_url(key) if key else None

        return GetJobOutputsResponse(
            job_id=job.job_id,
            status=job.status,
            final_blog_url=presign(arts.final_blog_md),
            seo_metadata_url=presign(arts.seo_metadata_json),
            linkedin_post_url=presign(arts.linkedin_post_md),
            outline_url=presign(arts.outline_json),
            research_pack_url=presign(arts.research_pack_json),
            validation_report_url=presign(arts.validation_report_json),
            draft_v1_url=presign(arts.draft_v1_md),
            edited_draft_url=presign(arts.edited_draft_md),
        )

    # ─── Approval ─────────────────────────────────────────────────────────────

    def approve_job(self, job_id: str, request: ApproveJobRequest) -> GetJobResponse:
        """
        Approve a job that is awaiting human review.

        Sends SendTaskSuccess to Step Functions using the stored task token,
        which resumes the execution and moves it to FinaliseOutputs.
        """
        job = self._db.get_job_or_raise(job_id)

        if job.approval_state != ApprovalState.PENDING:
            raise ValueError(
                f"Job {job_id!r} is not awaiting approval (current state: {job.approval_state})"
            )

        if not job.approval_token:
            raise ValueError(f"Job {job_id!r} has no approval token — cannot resume execution")

        # Resume the Step Functions execution
        self._workflow.send_task_success(
            task_token=job.approval_token,
            output={"approved": True, "comment": request.comment or ""},
        )

        # Update DynamoDB
        job.approval_state = ApprovalState.APPROVED
        job.status = JobStatus.APPROVED
        job._touch()
        self._db.put_job(job)

        logger.info("Job approved", extra={"job_id": job_id})
        return self.get_job(job_id)

    def reject_job(self, job_id: str, request: RejectJobRequest) -> GetJobResponse:
        """
        Reject a job, storing reviewer feedback and failing the execution.

        The Step Functions execution will transition to the rejection catch state.
        """
        job = self._db.get_job_or_raise(job_id)

        if job.approval_state != ApprovalState.PENDING:
            raise ValueError(
                f"Job {job_id!r} is not awaiting approval (current state: {job.approval_state})"
            )

        if not job.approval_token:
            raise ValueError(f"Job {job_id!r} has no approval token — cannot signal rejection")

        # Signal failure to Step Functions (triggers the Catch branch)
        self._workflow.send_task_failure(
            task_token=job.approval_token,
            error="ReviewRejected",
            cause=request.feedback,
        )

        # Update DynamoDB
        job.approval_state = ApprovalState.REJECTED
        job.status = JobStatus.REJECTED
        job.reviewer_feedback = request.feedback
        job._touch()
        self._db.put_job(job)

        logger.info("Job rejected", extra={"job_id": job_id})
        return self.get_job(job_id)
