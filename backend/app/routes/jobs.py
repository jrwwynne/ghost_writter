"""
Job routes — all REST endpoints for the Blog Writing Machine.

Endpoints:
  POST   /jobs                  — Submit a new blog generation job
  GET    /jobs/{jobId}          — Get job status and metadata
  GET    /jobs/{jobId}/outputs  — Get pre-signed download URLs for all artefacts
  POST   /jobs/{jobId}/approve  — Approve a job awaiting human review
  POST   /jobs/{jobId}/reject   — Reject a job with reviewer feedback
"""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, status

from backend.models.api import (
    ApproveJobRequest,
    CreateJobRequest,
    CreateJobResponse,
    ErrorResponse,
    GetJobOutputsResponse,
    GetJobResponse,
    RejectJobRequest,
)
from backend.services.job_service import JobService

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/jobs", tags=["jobs"])

# JobService is intentionally constructed per-request to keep Lambda cold-start
# overhead minimal. In a long-running server, this could be a singleton.
def _svc() -> JobService:
    return JobService()


@router.post(
    "",
    response_model=CreateJobResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Submit a new blog generation job",
    responses={422: {"model": ErrorResponse, "description": "Validation error"}},
)
def create_job(request: CreateJobRequest) -> CreateJobResponse:
    """
    Submit a new blog generation job.

    The job is created immediately and processing begins asynchronously via
    Step Functions. Poll `GET /jobs/{jobId}` to track progress.
    """
    logger.info("POST /jobs  topic=%r", request.topic)
    try:
        return _svc().create_job(request)
    except Exception as exc:
        logger.exception("Failed to create job")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create job: {exc}",
        ) from exc


@router.get(
    "/{job_id}",
    response_model=GetJobResponse,
    summary="Get job status",
    responses={404: {"model": ErrorResponse, "description": "Job not found"}},
)
def get_job(job_id: str) -> GetJobResponse:
    """Return the current state of a job, including stage history and artefact locations."""
    logger.info("GET /jobs/%s", job_id)
    try:
        return _svc().get_job(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("get_job failed for %s", job_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.get(
    "/{job_id}/outputs",
    response_model=GetJobOutputsResponse,
    summary="Get downloadable output artefacts",
    responses={404: {"model": ErrorResponse, "description": "Job not found"}},
)
def get_job_outputs(job_id: str) -> GetJobOutputsResponse:
    """
    Return pre-signed S3 URLs for all generated artefacts.

    URLs are valid for 1 hour. Returns empty URLs for artefacts not yet produced.
    """
    logger.info("GET /jobs/%s/outputs", job_id)
    try:
        return _svc().get_job_outputs(job_id)
    except ValueError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("get_job_outputs failed for %s", job_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.post(
    "/{job_id}/approve",
    response_model=GetJobResponse,
    summary="Approve a job awaiting human review",
    responses={
        404: {"model": ErrorResponse, "description": "Job not found"},
        409: {"model": ErrorResponse, "description": "Job is not awaiting approval"},
    },
)
def approve_job(job_id: str, request: ApproveJobRequest) -> GetJobResponse:
    """
    Approve the edited draft and continue the workflow to FinaliseOutputs.

    The job must be in AWAITING_APPROVAL status. On approval, Step Functions
    resumes the execution using SendTaskSuccess.
    """
    logger.info("POST /jobs/%s/approve", job_id)
    try:
        return _svc().approve_job(job_id, request)
    except ValueError as exc:
        err = str(exc)
        if "not found" in err:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=err) from exc
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err) from exc
    except Exception as exc:
        logger.exception("approve_job failed for %s", job_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc


@router.post(
    "/{job_id}/reject",
    response_model=GetJobResponse,
    summary="Reject a job with reviewer feedback",
    responses={
        404: {"model": ErrorResponse, "description": "Job not found"},
        409: {"model": ErrorResponse, "description": "Job is not awaiting approval"},
    },
)
def reject_job(job_id: str, request: RejectJobRequest) -> GetJobResponse:
    """
    Reject the draft and store reviewer feedback.

    The job must be in AWAITING_APPROVAL status. On rejection, Step Functions
    receives a SendTaskFailure signal and transitions to the MarkJobFailed state.
    """
    logger.info("POST /jobs/%s/reject", job_id)
    try:
        return _svc().reject_job(job_id, request)
    except ValueError as exc:
        err = str(exc)
        if "not found" in err:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=err) from exc
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=err) from exc
    except Exception as exc:
        logger.exception("reject_job failed for %s", job_id)
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=str(exc),
        ) from exc
