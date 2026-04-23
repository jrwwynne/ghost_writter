"""Integration-style tests for JobService using moto."""

from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

import boto3
import pytest
from moto import mock_aws

from backend.models.api import ApproveJobRequest, CreateJobRequest, RejectJobRequest
from backend.models.job import ApprovalState, JobStatus


@mock_aws
class TestJobService:
    """Tests for JobService using mocked AWS resources."""

    def _setup_resources(self):
        """Create DynamoDB table and S3 bucket for each test."""
        ddb = boto3.client("dynamodb", region_name="us-east-1")
        ddb.create_table(
            TableName="blog-machine-jobs-test",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        s3 = boto3.client("s3", region_name="us-east-1")
        s3.create_bucket(Bucket="blog-machine-artefacts-test")

    def test_create_job_persists_to_dynamodb(self):
        self._setup_resources()

        from backend.repositories.dynamodb_repo import DynamoDBRepository
        from backend.repositories.s3_repo import S3Repository
        from backend.services.job_service import JobService
        from backend.services.workflow_service import WorkflowService

        # Mock Step Functions to avoid real AWS calls
        mock_workflow = MagicMock(spec=WorkflowService)
        mock_workflow.start_execution.return_value = (
            "arn:aws:states:us-east-1:123456789012:execution:test:job-123"
        )

        db = DynamoDBRepository()
        s3 = S3Repository()
        svc = JobService(db=db, s3=s3, workflow=mock_workflow)

        request = CreateJobRequest(
            topic="How AWS Step Functions enables reliable distributed workflows",
            audience="AWS architects",
            tone="technical",
            targetWordCount=1500,
        )
        response = svc.create_job(request)

        assert response.job_id is not None
        assert response.status == JobStatus.RUNNING

        # Verify it's in DynamoDB
        persisted = db.get_job(response.job_id)
        assert persisted is not None
        assert persisted.topic == request.topic

    def test_get_job_not_found_raises(self):
        self._setup_resources()

        from backend.repositories.dynamodb_repo import DynamoDBRepository
        from backend.repositories.s3_repo import S3Repository
        from backend.services.job_service import JobService

        svc = JobService(db=DynamoDBRepository(), s3=S3Repository())

        with pytest.raises(ValueError, match="not found"):
            svc.get_job("non-existent-job-id")

    def test_approve_job_not_in_approval_state_raises(self):
        self._setup_resources()

        from backend.models.job import Job
        from backend.repositories.dynamodb_repo import DynamoDBRepository
        from backend.repositories.s3_repo import S3Repository
        from backend.services.job_service import JobService

        db = DynamoDBRepository()
        # Create a job that is NOT in AWAITING_APPROVAL
        job = Job(
            topic="AWS Bedrock for production workloads — a practical guide",
            audience="ML engineers",
            tone="technical",
            target_word_count=1200,
        )
        db.put_job(job)

        svc = JobService(db=db, s3=S3Repository())

        with pytest.raises(ValueError, match="not awaiting approval"):
            svc.approve_job(job.job_id, ApproveJobRequest(comment="looks good"))

    def test_reject_job_stores_feedback(self):
        self._setup_resources()

        from backend.models.job import ApprovalState, Job, JobStatus
        from backend.repositories.dynamodb_repo import DynamoDBRepository
        from backend.repositories.s3_repo import S3Repository
        from backend.services.job_service import JobService
        from backend.services.workflow_service import WorkflowService

        db = DynamoDBRepository()
        mock_workflow = MagicMock(spec=WorkflowService)
        mock_workflow.send_task_failure.return_value = None

        # Set up a job awaiting approval
        job = Job(
            topic="AWS Lambda cold-start optimisation strategies for 2024",
            audience="serverless developers",
            tone="technical",
            target_word_count=1000,
        )
        job.approval_state = ApprovalState.PENDING
        job.status = JobStatus.AWAITING_APPROVAL
        job.approval_token = "fake-task-token-abc123"
        db.put_job(job)

        svc = JobService(db=db, s3=S3Repository(), workflow=mock_workflow)
        result = svc.reject_job(
            job.job_id,
            RejectJobRequest(feedback="Please add more examples and fix the IAM section."),
        )

        assert result.approval_state == ApprovalState.REJECTED
        assert result.status == JobStatus.REJECTED
        assert result.reviewer_feedback is not None

        mock_workflow.send_task_failure.assert_called_once()
