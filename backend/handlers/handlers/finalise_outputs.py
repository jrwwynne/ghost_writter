"""
Lambda handler: FinaliseOutputs

Runs after human approval. Copies the edited draft to the final/ S3 prefix
and updates the job record.
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def handler(event: dict, context) -> dict:  # noqa: ANN001
    job_id = event["jobId"]
    log = {"job_id": job_id, "stage": "FinaliseOutputs"}
    logger.info("FinaliseOutputs started", extra=log)

    from backend.models.job import JobStage
    from backend.repositories.dynamodb_repo import DynamoDBRepository
    from backend.services.output_service import OutputService

    db = DynamoDBRepository()
    output_service = OutputService(db=db)

    job = db.get_job_or_raise(job_id)
    job.mark_stage_started(JobStage.FINALISE_OUTPUTS)
    db.put_job(job)

    output_service.finalise(job_id)

    job = db.get_job_or_raise(job_id)
    job.mark_stage_completed(JobStage.FINALISE_OUTPUTS)
    db.put_job(job)

    logger.info("FinaliseOutputs completed", extra=log)

    return {
        **event,
        "finalBlogKey": job.artifacts.final_blog_md,
    }
