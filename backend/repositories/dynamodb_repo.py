"""DynamoDB access layer for job persistence."""

from __future__ import annotations

import logging
import os
from typing import Any

import boto3
from boto3.dynamodb.conditions import Key
from botocore.exceptions import ClientError

from backend.models.job import Job

logger = logging.getLogger(__name__)


class DynamoDBRepository:
    """
    Thin wrapper around DynamoDB for job CRUD operations.

    The table uses a simple single-table design:
      PK (partition key): job_id (String)

    All job fields are stored as top-level attributes (no sort key needed
    for this schema — jobs are always accessed by job_id).
    """

    def __init__(
        self,
        table_name: str | None = None,
        endpoint_url: str | None = None,
        region: str | None = None,
    ) -> None:
        self._table_name = table_name or os.environ["DYNAMODB_TABLE_NAME"]
        _endpoint = endpoint_url or os.environ.get("DYNAMODB_ENDPOINT_URL") or None
        _region = region or os.environ.get("AWS_REGION", "us-east-1")

        session = boto3.session.Session()
        self._dynamodb = session.resource(
            "dynamodb",
            region_name=_region,
            endpoint_url=_endpoint or None,
        )
        self._table = self._dynamodb.Table(self._table_name)

    # ─── Write ────────────────────────────────────────────────────────────────

    def put_job(self, job: Job) -> None:
        """Persist a full job record (create or replace)."""
        item = job.to_dynamo_item()
        try:
            self._table.put_item(Item=item)
            logger.info("put_job succeeded", extra={"job_id": job.job_id})
        except ClientError as exc:
            logger.error(
                "put_job failed: %s",
                exc.response["Error"]["Message"],
                extra={"job_id": job.job_id},
            )
            raise

    def update_job_fields(self, job_id: str, fields: dict[str, Any]) -> None:
        """
        Partially update specific job fields without overwriting the whole record.

        Pass a flat dict of {attribute_name: new_value}.
        Reserved DynamoDB words in attribute names are handled via ExpressionAttributeNames.
        """
        if not fields:
            return

        set_parts: list[str] = []
        expr_attr_names: dict[str, str] = {}
        expr_attr_values: dict[str, Any] = {}

        for idx, (key, value) in enumerate(fields.items()):
            placeholder_name = f"#attr{idx}"
            placeholder_value = f":val{idx}"
            expr_attr_names[placeholder_name] = key
            expr_attr_values[placeholder_value] = value
            set_parts.append(f"{placeholder_name} = {placeholder_value}")

        update_expression = "SET " + ", ".join(set_parts)

        try:
            self._table.update_item(
                Key={"pk": job_id},
                UpdateExpression=update_expression,
                ExpressionAttributeNames=expr_attr_names,
                ExpressionAttributeValues=expr_attr_values,
            )
            logger.debug(
                "update_job_fields succeeded for fields: %s",
                list(fields.keys()),
                extra={"job_id": job_id},
            )
        except ClientError as exc:
            logger.error(
                "update_job_fields failed: %s",
                exc.response["Error"]["Message"],
                extra={"job_id": job_id},
            )
            raise

    # ─── Read ─────────────────────────────────────────────────────────────────

    def get_job(self, job_id: str) -> Job | None:
        """Return a Job by ID, or None if not found."""
        try:
            response = self._table.get_item(Key={"pk": job_id})
        except ClientError as exc:
            logger.error(
                "get_job failed: %s",
                exc.response["Error"]["Message"],
                extra={"job_id": job_id},
            )
            raise

        item = response.get("Item")
        if item is None:
            logger.info("get_job: job not found", extra={"job_id": job_id})
            return None

        return Job.from_dynamo_item(dict(item))

    def get_job_or_raise(self, job_id: str) -> Job:
        """Return a Job by ID, raising ValueError if not found."""
        job = self.get_job(job_id)
        if job is None:
            raise ValueError(f"Job {job_id!r} not found")
        return job

    def list_jobs(self, limit: int = 50) -> list[Job]:
        """
        Scan and return up to `limit` jobs.

        Note: DynamoDB scan is expensive at scale. For production, add a GSI
        on created_at or status. Acceptable for MVP volumes.
        """
        try:
            response = self._table.scan(Limit=limit)
        except ClientError as exc:
            logger.error("list_jobs scan failed: %s", exc.response["Error"]["Message"])
            raise

        items = response.get("Items", [])
        return [Job.from_dynamo_item(dict(item)) for item in items]
