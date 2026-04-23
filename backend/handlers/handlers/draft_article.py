"""
Lambda handler: DraftArticle

Invokes the Writer Agent to produce the first Markdown draft.
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def handler(event: dict, context) -> dict:  # noqa: ANN001
    job_id = event["jobId"]
    log = {"job_id": job_id, "stage": "DraftArticle"}
    logger.info("DraftArticle started", extra=log)

    from backend.agents.writer_agent import WriterAgent
    from backend.models.job import JobStage
    from backend.repositories.dynamodb_repo import DynamoDBRepository
    from backend.services.storage_service import StorageService

    db = DynamoDBRepository()
    storage = StorageService()

    job = db.get_job_or_raise(job_id)
    job.mark_stage_started(JobStage.DRAFT_ARTICLE)
    db.put_job(job)

    outline = storage.load_outline(job_id)
    research_pack = storage.load_research_pack(job_id)

    style_guide = {
        "audience": event["audience"],
        "tone": event["tone"],
        "target_word_count": event["targetWordCount"],
    }

    agent = WriterAgent()
    draft = agent.write_draft(
        outline=outline,
        research_pack=research_pack,
        style_guide=style_guide,
    )

    draft_key = storage.save_draft_v1(job_id, draft)
    job.artifacts.draft_v1_md = draft_key
    job.prompt_versions["writer_agent"] = "writer_agent_v1"
    job.mark_stage_completed(JobStage.DRAFT_ARTICLE)
    db.put_job(job)

    word_count = len(draft.split())
    logger.info("DraftArticle completed (words: %d)", word_count, extra=log)

    return {
        **event,
        "draftKey": draft_key,
        "draftWordCount": word_count,
    }
