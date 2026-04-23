"""
Lambda handler: EditArticle

Invokes the Editor Agent to produce a polished, validated draft.
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def handler(event: dict, context) -> dict:  # noqa: ANN001
    job_id = event["jobId"]
    log = {"job_id": job_id, "stage": "EditArticle"}
    logger.info("EditArticle started", extra=log)

    from backend.agents.editor_agent import EditorAgent
    from backend.models.job import JobStage
    from backend.repositories.dynamodb_repo import DynamoDBRepository
    from backend.services.storage_service import StorageService

    db = DynamoDBRepository()
    storage = StorageService()

    job = db.get_job_or_raise(job_id)
    job.mark_stage_started(JobStage.EDIT_ARTICLE)
    db.put_job(job)

    draft = storage.load_draft_v1(job_id)
    validation_report = storage.load_validation_report(job_id)

    style_guide = {
        "audience": event["audience"],
        "tone": event["tone"],
    }

    agent = EditorAgent()
    edited = agent.edit_draft(
        draft=draft,
        validation_report=validation_report,
        style_guide=style_guide,
    )

    edited_key = storage.save_edited_draft(job_id, edited)
    job.artifacts.edited_draft_md = edited_key
    job.prompt_versions["editor_agent"] = "editor_agent_v1"
    job.mark_stage_completed(JobStage.EDIT_ARTICLE)
    db.put_job(job)

    word_count = len(edited.split())
    logger.info("EditArticle completed (words: %d)", word_count, extra=log)

    return {
        **event,
        "editedDraftKey": edited_key,
        "editedWordCount": word_count,
    }
