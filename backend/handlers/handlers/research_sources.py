"""
Lambda handler: ResearchSources

Invokes the Research Agent to build a research pack from the approved outline.
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def handler(event: dict, context) -> dict:  # noqa: ANN001
    job_id = event["jobId"]
    log = {"job_id": job_id, "stage": "ResearchSources"}
    logger.info("ResearchSources started", extra=log)

    from backend.agents.research_agent import ResearchAgent
    from backend.models.job import JobStage
    from backend.repositories.dynamodb_repo import DynamoDBRepository
    from backend.services.storage_service import StorageService

    db = DynamoDBRepository()
    storage = StorageService()

    job = db.get_job_or_raise(job_id)
    job.mark_stage_started(JobStage.RESEARCH_SOURCES)
    db.put_job(job)

    outline = storage.load_outline(job_id)

    agent = ResearchAgent()
    research_pack = agent.build_research_pack(topic=event["topic"], outline=outline)

    research_key = storage.save_research_pack(job_id, research_pack)
    job.artifacts.research_pack_json = research_key
    job.prompt_versions["research_agent"] = research_pack.prompt_version
    job.mark_stage_completed(JobStage.RESEARCH_SOURCES)
    db.put_job(job)

    logger.info("ResearchSources completed (claims: %d)", len(research_pack.claims), extra=log)

    return {
        **event,
        "researchKey": research_key,
        "claimCount": len(research_pack.claims),
    }
