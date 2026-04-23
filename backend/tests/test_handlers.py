"""Tests for Lambda handler functions using mocked AWS resources."""

from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

import boto3
import pytest
from moto import mock_aws


@mock_aws
class TestCreateJobContextHandler:
    def _setup(self):
        ddb = boto3.client("dynamodb", region_name="us-east-1")
        ddb.create_table(
            TableName="blog-machine-jobs-test",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket="blog-machine-artefacts-test")

    def test_handler_updates_stage(self):
        self._setup()

        # Pre-create a job record in DynamoDB
        from backend.models.job import Job
        from backend.repositories.dynamodb_repo import DynamoDBRepository

        job = Job(
            topic="AWS Bedrock for enterprise AI applications",
            audience="enterprise architects",
            tone="executive",
            target_word_count=1200,
        )
        db = DynamoDBRepository()
        db.put_job(job)

        from backend.handlers.handlers.create_job_context import handler

        event = {
            "jobId": job.job_id,
            "topic": job.topic,
            "audience": job.audience,
            "tone": job.tone,
            "targetWordCount": job.target_word_count,
        }
        result = handler(event, None)

        assert result["jobId"] == job.job_id
        assert "inputKey" in result

        # Verify DynamoDB was updated
        updated = db.get_job(job.job_id)
        assert updated is not None
        assert updated.artifacts.input_json is not None


@mock_aws
class TestGenerateOutlineHandler:
    def _setup(self):
        ddb = boto3.client("dynamodb", region_name="us-east-1")
        ddb.create_table(
            TableName="blog-machine-jobs-test",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket="blog-machine-artefacts-test")

    def test_handler_saves_outline(self):
        self._setup()

        from backend.models.job import Job
        from backend.repositories.dynamodb_repo import DynamoDBRepository

        job = Job(
            topic="AWS Step Functions orchestration patterns for microservices",
            audience="backend developers",
            tone="technical",
            target_word_count=1500,
        )
        db = DynamoDBRepository()
        db.put_job(job)

        from backend.handlers.handlers.generate_outline import handler

        event = {
            "jobId": job.job_id,
            "topic": job.topic,
            "audience": job.audience,
            "tone": job.tone,
            "targetWordCount": job.target_word_count,
        }
        result = handler(event, None)

        assert "outlineKey" in result

        updated = db.get_job(job.job_id)
        assert updated.artifacts.outline_json is not None


@mock_aws
class TestMarkJobFailedHandler:
    def _setup(self):
        ddb = boto3.client("dynamodb", region_name="us-east-1")
        ddb.create_table(
            TableName="blog-machine-jobs-test",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )

    def test_handler_marks_job_failed(self):
        self._setup()

        from backend.models.job import Job
        from backend.repositories.dynamodb_repo import DynamoDBRepository

        job = Job(
            topic="Amazon DynamoDB single-table design patterns",
            audience="database engineers",
            tone="technical",
            target_word_count=1000,
        )
        db = DynamoDBRepository()
        db.put_job(job)

        from backend.handlers.handlers.mark_job_failed import handler

        event = {
            "jobId": job.job_id,
            "Error": "States.TaskFailed",
            "Cause": "Bedrock throttling error after 3 retries",
        }
        result = handler(event, None)

        assert result["status"] == "failed"

        updated = db.get_job(job.job_id)
        from backend.models.job import JobStatus

        assert updated.status == JobStatus.FAILED

    def test_handler_marks_rejection(self):
        self._setup()

        from backend.models.job import ApprovalState, Job, JobStatus
        from backend.repositories.dynamodb_repo import DynamoDBRepository

        job = Job(
            topic="Amazon DynamoDB single-table design patterns",
            audience="database engineers",
            tone="technical",
            target_word_count=1000,
        )
        db = DynamoDBRepository()
        db.put_job(job)

        from backend.handlers.handlers.mark_job_failed import handler

        event = {
            "jobId": job.job_id,
            "Error": "ReviewRejected",
            "Cause": "The IAM section needs expanding.",
        }
        result = handler(event, None)
        assert result["status"] == "rejected"
