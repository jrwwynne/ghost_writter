"""
Lambda handler: GenerateMetadata

Invokes the Metadata Agent to produce SEO data and a LinkedIn post.
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def handler(event: dict, context) -> dict:  # noqa: ANN001
    job_id = event["jobId"]
    log = {"job_id": job_id, "stage": "GenerateMetadata"}
    logger.info("GenerateMetadata started", extra=log)

    from backend.agents.metadata_agent import MetadataAgent
    from backend.models.job import JobStage
    from backend.repositories.dynamodb_repo import DynamoDBRepository
    from backend.services.storage_service import StorageService

    db = DynamoDBRepository()
    storage = StorageService()

    job = db.get_job_or_raise(job_id)
    job.mark_stage_started(JobStage.GENERATE_METADATA)
    db.put_job(job)

    edited_draft = storage.load_edited_draft(job_id)

    agent = MetadataAgent()
    seo_metadata, linkedin_post = agent.generate_metadata(edited_draft)

    seo_key = storage.save_seo_metadata(job_id, seo_metadata)
    linkedin_key = storage.save_linkedin_post(job_id, linkedin_post)

    job.artifacts.seo_metadata_json = seo_key
    job.artifacts.linkedin_post_md = linkedin_key
    job.prompt_versions["metadata_agent"] = seo_metadata.prompt_version
    job.mark_stage_completed(JobStage.GENERATE_METADATA)
    db.put_job(job)

    logger.info("GenerateMetadata completed", extra=log)

    return {
        **event,
        "seoMetadataKey": seo_key,
        "linkedinPostKey": linkedin_key,
    }
