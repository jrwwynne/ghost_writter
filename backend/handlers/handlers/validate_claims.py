"""
Lambda handler: ValidateClaims

Runs the Validation Agent over the draft and research pack.
Also runs automated quality checks.
"""

from __future__ import annotations

import logging
import os

logger = logging.getLogger(__name__)
logger.setLevel(os.environ.get("LOG_LEVEL", "INFO"))


def handler(event: dict, context) -> dict:  # noqa: ANN001
    job_id = event["jobId"]
    log = {"job_id": job_id, "stage": "ValidateClaims"}
    logger.info("ValidateClaims started", extra=log)

    from backend.agents.validation_agent import ValidationAgent
    from backend.models.job import JobStage
    from backend.repositories.dynamodb_repo import DynamoDBRepository
    from backend.services.quality_checker import run_quality_checks
    from backend.services.storage_service import StorageService

    db = DynamoDBRepository()
    storage = StorageService()

    job = db.get_job_or_raise(job_id)
    job.mark_stage_started(JobStage.VALIDATE_CLAIMS)
    db.put_job(job)

    outline = storage.load_outline(job_id)
    research_pack = storage.load_research_pack(job_id)
    draft = storage.load_draft_v1(job_id)

    agent = ValidationAgent()
    report = agent.validate(draft=draft, research_pack=research_pack, outline=outline)

    # Augment with automated quality checks
    min_words = int(os.environ.get("MINIMUM_WORD_COUNT", "800"))
    extra_flags = run_quality_checks(
        content=draft,
        validation_report=report,
        min_word_count=min_words,
    )
    report.quality_flags = extra_flags

    validation_key = storage.save_validation_report(job_id, report)
    job.artifacts.validation_report_json = validation_key
    job.prompt_versions["validation_agent"] = report.prompt_version
    job.mark_stage_completed(JobStage.VALIDATE_CLAIMS)
    db.put_job(job)

    logger.info(
        "ValidateClaims completed (pass: %s, flags: %d)",
        report.overall_pass,
        len(report.quality_flags),
        extra=log,
    )

    return {
        **event,
        "validationKey": validation_key,
        "overallPass": report.overall_pass,
        "unsupportedCount": report.unsupported_count,
        "flagCount": len(report.quality_flags),
    }
