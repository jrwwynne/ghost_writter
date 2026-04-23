"""
Lambda handler: CompleteJob

Final state — marks the job as COMPLETED in DynamoDB.
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def handler(event: dict, context) -> dict:  # noqa: ANN001
    job_id = event["jobId"]
    log = {"job_id": job_id, "stage": "CompleteJob"}
    logger.info("CompleteJob started", extra=log)

    from backend.models.job import JobStage, JobStatus
    from backend.repositories.dynamodb_repo import DynamoDBRepository

    db = DynamoDBRepository()
    job = db.get_job_or_raise(job_id)

    job.mark_stage_started(JobStage.COMPLETE_JOB)
    job.status = JobStatus.COMPLETED
    job.mark_stage_completed(JobStage.COMPLETE_JOB)
    db.put_job(job)

    logger.info("Job completed successfully", extra=log)

    return {
        "jobId": job_id,
        "status": "completed",
    }
