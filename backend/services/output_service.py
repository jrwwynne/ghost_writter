"""Output service — assembles and finalises the completed blog package."""

from __future__ import annotations

import logging

from backend.models.job import Job
from backend.repositories.dynamodb_repo import DynamoDBRepository
from backend.services.storage_service import StorageService

logger = logging.getLogger(__name__)


class OutputService:
    """
    Runs in the FinaliseOutputs Lambda stage.

    Copies the edited draft to the final/ prefix, marks the job complete,
    and ensures all artefact S3 keys are recorded in DynamoDB.
    """

    def __init__(
        self,
        db: DynamoDBRepository | None = None,
        storage: StorageService | None = None,
    ) -> None:
        self._db = db or DynamoDBRepository()
        self._storage = storage or StorageService()

    def finalise(self, job_id: str) -> None:
        """
        Copy the approved edited draft to final-blog.md and update the job record.

        Called from the FinaliseOutputs Lambda handler after approval.
        """
        job = self._db.get_job_or_raise(job_id)
        logger.info("Finalising outputs", extra={"job_id": job_id})

        # Read the edited draft and write it to the final/ prefix
        edited_content = self._storage.load_edited_draft(job_id)
        final_key = self._storage.save_final_blog(job_id, edited_content)
        job.artifacts.final_blog_md = final_key

        self._db.put_job(job)
        logger.info("Outputs finalised", extra={"job_id": job_id, "final_key": final_key})
