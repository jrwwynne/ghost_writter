"""S3 access layer for artefact storage and retrieval."""

from __future__ import annotations

import json
import logging
import os
from typing import Any

import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger(__name__)

# S3 key layout constants
KEY_INPUT = "jobs/{job_id}/input/{filename}"
KEY_RESEARCH = "jobs/{job_id}/research/{filename}"
KEY_DRAFTS = "jobs/{job_id}/drafts/{filename}"
KEY_FINAL = "jobs/{job_id}/final/{filename}"
KEY_METADATA = "jobs/{job_id}/metadata/{filename}"


def _key(template: str, job_id: str, filename: str) -> str:
    return template.format(job_id=job_id, filename=filename)


class S3Repository:
    """
    Thin wrapper around S3 for artefact upload, download, and presigned URL generation.

    All paths follow the prescribed key layout:
      jobs/{jobId}/input/
      jobs/{jobId}/research/
      jobs/{jobId}/drafts/
      jobs/{jobId}/final/
      jobs/{jobId}/metadata/
    """

    def __init__(
        self,
        bucket_name: str | None = None,
        endpoint_url: str | None = None,
        region: str | None = None,
    ) -> None:
        self._bucket = bucket_name or os.environ["S3_BUCKET_NAME"]
        _endpoint = endpoint_url or os.environ.get("S3_ENDPOINT_URL") or None
        _region = region or os.environ.get("AWS_REGION", "us-east-1")

        self._s3 = boto3.client(
            "s3",
            region_name=_region,
            endpoint_url=_endpoint or None,
        )

    # ─── Upload ───────────────────────────────────────────────────────────────

    def put_json(self, key: str, data: Any) -> str:
        """Serialise `data` to JSON and upload; returns the S3 key."""
        body = json.dumps(data, indent=2, default=str).encode()
        self._put_object(key, body, content_type="application/json")
        return key

    def put_text(self, key: str, text: str, content_type: str = "text/markdown") -> str:
        """Upload plain text (e.g. Markdown); returns the S3 key."""
        self._put_object(key, text.encode("utf-8"), content_type=content_type)
        return key

    def _put_object(self, key: str, body: bytes, content_type: str) -> None:
        try:
            self._s3.put_object(
                Bucket=self._bucket,
                Key=key,
                Body=body,
                ContentType=content_type,
            )
            logger.info("S3 put_object: s3://%s/%s", self._bucket, key)
        except ClientError as exc:
            logger.error("S3 put_object failed for key %s: %s", key, exc)
            raise

    # ─── Download ─────────────────────────────────────────────────────────────

    def get_json(self, key: str) -> Any:
        """Download and deserialise a JSON object."""
        body = self._get_object(key)
        return json.loads(body)

    def get_text(self, key: str) -> str:
        """Download and decode a text object."""
        body = self._get_object(key)
        return body.decode("utf-8")

    def _get_object(self, key: str) -> bytes:
        try:
            response = self._s3.get_object(Bucket=self._bucket, Key=key)
            return response["Body"].read()
        except ClientError as exc:
            error_code = exc.response["Error"]["Code"]
            if error_code == "NoSuchKey":
                raise FileNotFoundError(f"S3 key not found: s3://{self._bucket}/{key}") from exc
            logger.error("S3 get_object failed for key %s: %s", key, exc)
            raise

    # ─── Pre-signed URLs ──────────────────────────────────────────────────────

    def presign_url(self, key: str, expires_in: int = 3600) -> str | None:
        """Generate a pre-signed GET URL for a key, or None if the key does not exist."""
        try:
            url = self._s3.generate_presigned_url(
                "get_object",
                Params={"Bucket": self._bucket, "Key": key},
                ExpiresIn=expires_in,
            )
            return url
        except ClientError as exc:
            logger.warning("presign_url failed for key %s: %s", key, exc)
            return None

    # ─── Key builders (centralised) ───────────────────────────────────────────

    @staticmethod
    def input_key(job_id: str, filename: str = "input.json") -> str:
        return _key(KEY_INPUT, job_id, filename)

    @staticmethod
    def research_key(job_id: str, filename: str = "research-pack.json") -> str:
        return _key(KEY_RESEARCH, job_id, filename)

    @staticmethod
    def draft_key(job_id: str, filename: str = "draft-v1.md") -> str:
        return _key(KEY_DRAFTS, job_id, filename)

    @staticmethod
    def final_key(job_id: str, filename: str = "final-blog.md") -> str:
        return _key(KEY_FINAL, job_id, filename)

    @staticmethod
    def metadata_key(job_id: str, filename: str = "seo-metadata.json") -> str:
        return _key(KEY_METADATA, job_id, filename)

    @staticmethod
    def outline_key(job_id: str) -> str:
        return _key(KEY_INPUT, job_id, "outline.json")

    @staticmethod
    def validation_key(job_id: str) -> str:
        return _key(KEY_RESEARCH, job_id, "validation-report.json")

    @staticmethod
    def linkedin_key(job_id: str) -> str:
        return _key(KEY_METADATA, job_id, "linkedin-post.md")
