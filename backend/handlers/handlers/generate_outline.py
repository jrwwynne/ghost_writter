"""
Lambda handler: GenerateOutline

Invokes the Topic Strategist Agent to produce a structured blog outline
and saves the result to S3.

Input (from Step Functions — passed through from CreateJobContext output):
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
    "outlineKey": "jobs/{jobId}/input/outline.json"
  }
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def handler(event: dict, context) -> dict:  # noqa: ANN001
    job_id = event["jobId"]
    log = {"job_id": job_id, "stage": "GenerateOutline"}
    logger.info("GenerateOutline started", extra=log)

    from backend.agents.topic_strategist import TopicStrategistAgent
    from backend.models.job import JobStage
    from backend.repositories.dynamodb_repo import DynamoDBRepository
    from backend.services.storage_service import StorageService

    db = DynamoDBRepository()
    storage = StorageService()

    job = db.get_job_or_raise(job_id)
    job.mark_stage_started(JobStage.GENERATE_OUTLINE)
    db.put_job(job)

    agent = TopicStrategistAgent()
    outline = agent.generate_outline(
        topic=event["topic"],
        audience=event["audience"],
        tone=event["tone"],
        target_word_count=int(event["targetWordCount"]),
    )

    outline_key = storage.save_outline(job_id, outline)
    job.artifacts.outline_json = outline_key
    job.prompt_versions["topic_strategist"] = outline.prompt_version
    job.mark_stage_completed(JobStage.GENERATE_OUTLINE)
    db.put_job(job)

    logger.info("GenerateOutline completed", extra=log)

    return {
        **event,
        "outlineKey": outline_key,
    }
