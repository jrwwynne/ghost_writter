"""
Lambda handler: MarkJobFailed

Catch-all failure handler — called from Step Functions Catch blocks when
any stage exceeds its retry budget or encounters an unrecoverable error.

Also handles the ReviewRejected path from AwaitHumanApproval.
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def handler(event: dict, context) -> dict:  # noqa: ANN001
    """
    Mark the job as failed and record the error details.

    Step Functions passes error information in the event when invoked from
    a Catch block:
      event.Error   — the error name (e.g. "States.TaskFailed")
      event.Cause   — the error message or reviewer feedback
    """
    job_id = event.get("jobId", "unknown")
    error = event.get("Error", "UnknownError")
    cause = event.get("Cause", "No cause provided")
    log = {"job_id": job_id, "stage": "MarkJobFailed"}

    logger.error("Job failed: %s — %s", error, cause[:200], extra=log)

    if job_id == "unknown":
        logger.error("No jobId in event — cannot update DynamoDB")
        return {"status": "failed", "error": error}

    from backend.models.job import ApprovalState, JobStage, JobStatus
    from backend.repositories.dynamodb_repo import DynamoDBRepository

    db = DynamoDBRepository()

    try:
        job = db.get_job_or_raise(job_id)
    except ValueError:
        logger.error("Job %s not found in DynamoDB", job_id)
        return {"status": "failed", "jobId": job_id, "error": error}

    # If the failure is a rejection, record reviewer feedback
    if error == "ReviewRejected":
        job.approval_state = ApprovalState.REJECTED
        job.reviewer_feedback = cause
        job.status = JobStatus.REJECTED
    else:
        job.status = JobStatus.FAILED
        job.error_message = f"{error}: {cause}"

    job._touch()
    db.put_job(job)

    logger.info("Job marked as %s", job.status, extra=log)

    return {
        "jobId": job_id,
        "status": job.status.value,
        "error": error,
    }
