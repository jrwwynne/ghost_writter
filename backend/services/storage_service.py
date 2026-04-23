"""High-level storage service — artefact read/write with typed helpers."""

from __future__ import annotations

import logging
from typing import Any

from backend.models.artifacts import (
    Outline,
    ResearchPack,
    SeoMetadata,
    ValidationReport,
)
from backend.repositories.s3_repo import S3Repository

logger = logging.getLogger(__name__)


class StorageService:
    """
    Typed façade over S3Repository.

    Lambda handlers and agents call this service instead of S3Repository
    directly so that serialisation/deserialisation logic stays centralised.
    """

    def __init__(self, s3: S3Repository | None = None) -> None:
        self._s3 = s3 or S3Repository()

    # ─── Outline ──────────────────────────────────────────────────────────────

    def save_outline(self, job_id: str, outline: Outline) -> str:
        key = self._s3.outline_key(job_id)
        self._s3.put_json(key, outline.model_dump())
        logger.info("Outline saved", extra={"job_id": job_id, "key": key})
        return key

    def load_outline(self, job_id: str) -> Outline:
        key = self._s3.outline_key(job_id)
        data = self._s3.get_json(key)
        return Outline.model_validate(data)

    # ─── Research Pack ────────────────────────────────────────────────────────

    def save_research_pack(self, job_id: str, pack: ResearchPack) -> str:
        key = self._s3.research_key(job_id, "research-pack.json")
        self._s3.put_json(key, pack.model_dump())
        logger.info("Research pack saved", extra={"job_id": job_id, "key": key})
        return key

    def load_research_pack(self, job_id: str) -> ResearchPack:
        key = self._s3.research_key(job_id, "research-pack.json")
        data = self._s3.get_json(key)
        return ResearchPack.model_validate(data)

    # ─── Validation Report ────────────────────────────────────────────────────

    def save_validation_report(self, job_id: str, report: ValidationReport) -> str:
        key = self._s3.validation_key(job_id)
        self._s3.put_json(key, report.model_dump())
        logger.info("Validation report saved", extra={"job_id": job_id, "key": key})
        return key

    def load_validation_report(self, job_id: str) -> ValidationReport:
        key = self._s3.validation_key(job_id)
        data = self._s3.get_json(key)
        return ValidationReport.model_validate(data)

    # ─── Drafts ───────────────────────────────────────────────────────────────

    def save_draft_v1(self, job_id: str, content: str) -> str:
        key = self._s3.draft_key(job_id, "draft-v1.md")
        self._s3.put_text(key, content)
        logger.info("Draft v1 saved", extra={"job_id": job_id, "key": key})
        return key

    def load_draft_v1(self, job_id: str) -> str:
        key = self._s3.draft_key(job_id, "draft-v1.md")
        return self._s3.get_text(key)

    def save_edited_draft(self, job_id: str, content: str) -> str:
        key = self._s3.draft_key(job_id, "edited-draft.md")
        self._s3.put_text(key, content)
        logger.info("Edited draft saved", extra={"job_id": job_id, "key": key})
        return key

    def load_edited_draft(self, job_id: str) -> str:
        key = self._s3.draft_key(job_id, "edited-draft.md")
        return self._s3.get_text(key)

    # ─── Final Outputs ────────────────────────────────────────────────────────

    def save_final_blog(self, job_id: str, content: str) -> str:
        key = self._s3.final_key(job_id, "final-blog.md")
        self._s3.put_text(key, content)
        logger.info("Final blog saved", extra={"job_id": job_id, "key": key})
        return key

    def save_seo_metadata(self, job_id: str, metadata: SeoMetadata) -> str:
        key = self._s3.metadata_key(job_id, "seo-metadata.json")
        self._s3.put_json(key, metadata.model_dump())
        logger.info("SEO metadata saved", extra={"job_id": job_id, "key": key})
        return key

    def save_linkedin_post(self, job_id: str, content: str) -> str:
        key = self._s3.linkedin_key(job_id)
        self._s3.put_text(key, content)
        logger.info("LinkedIn post saved", extra={"job_id": job_id, "key": key})
        return key

    # ─── Generic ──────────────────────────────────────────────────────────────

    def presign(self, key: str | None, expires_in: int = 3600) -> str | None:
        return self._s3.presign_url(key, expires_in) if key else None
