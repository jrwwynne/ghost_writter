"""
Lambda handler: CreateJobContext

Called as the first state in the Step Functions workflow.
Initialises the DynamoDB job record and uploads the job input to S3.

Input (from Step Functions):
  {
    "jobId": "uuid",
    "topic": "...",
    "audience": "...",
    "tone": "...",
    "targetWordCount": 1500
  }

Output:
  {
    "jobId": "uuid",
    "status": "running",
    "inputKey": "jobs/{jobId}/input/input.json"
  }
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime, timezone

import boto3

# Structured logging
logger = logging.getLogger(__name__)
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def handler(event: dict, context) -> dict:  # noqa: ANN001
    """
    Initialise job context at the start of the Step Functions workflow.

    The job record was already created by the API service when the job was
    submitted. This Lambda confirms the record is ready and records the
    workflow start timestamp.
    """
    job_id = event["jobId"]
    log = {"job_id": job_id, "stage": "CreateJobContext"}

    logger.info("CreateJobContext started", extra=log)

    from backend.models.job import Job, JobStage, JobStatus
    from backend.repositories.dynamodb_repo import DynamoDBRepository
    from backend.repositories.s3_repo import S3Repository

    db = DynamoDBRepository()
    s3 = S3Repository()

    job = db.get_job_or_raise(job_id)
    job.mark_stage_started(JobStage.CREATE_JOB_CONTEXT)
    db.put_job(job)

    # Store a canonical input record
    input_data = {
        "jobId": job_id,
        "topic": event["topic"],
        "audience": event["audience"],
        "tone": event["tone"],
        "targetWordCount": event["targetWordCount"],
        "startedAt": datetime.now(timezone.utc).isoformat(),
    }
    input_key = s3.input_key(job_id, "input.json")
    s3.put_json(input_key, input_data)

    job.artifacts.input_json = input_key
    job.mark_stage_completed(JobStage.CREATE_JOB_CONTEXT)
    db.put_job(job)

    logger.info("CreateJobContext completed", extra=log)

    return {
        "jobId": job_id,
        "topic": event["topic"],
        "audience": event["audience"],
        "tone": event["tone"],
        "targetWordCount": event["targetWordCount"],
        "inputKey": input_key,
    }
