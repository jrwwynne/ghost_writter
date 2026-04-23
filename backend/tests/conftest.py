"""Shared pytest fixtures for backend tests."""

from __future__ import annotations

import os

import boto3
import pytest
from moto import mock_aws

# ─── Environment ──────────────────────────────────────────────────────────────
# Set environment variables before any module-level imports that read them

os.environ.setdefault("AWS_DEFAULT_REGION", "us-east-1")
os.environ.setdefault("AWS_ACCESS_KEY_ID", "testing")
os.environ.setdefault("AWS_SECRET_ACCESS_KEY", "testing")
os.environ.setdefault("AWS_REGION", "us-east-1")
os.environ.setdefault("DYNAMODB_TABLE_NAME", "blog-machine-jobs-test")
os.environ.setdefault("S3_BUCKET_NAME", "blog-machine-artefacts-test")
os.environ.setdefault("MOCK_BEDROCK", "true")
os.environ.setdefault("RESEARCH_PROVIDER", "mock")
os.environ.setdefault("STEP_FUNCTIONS_ARN", "")


# ─── DynamoDB ─────────────────────────────────────────────────────────────────


@pytest.fixture
def dynamodb_table(aws_credentials):
    with mock_aws():
        client = boto3.client("dynamodb", region_name="us-east-1")
        client.create_table(
            TableName="blog-machine-jobs-test",
            KeySchema=[{"AttributeName": "pk", "KeyType": "HASH"}],
            AttributeDefinitions=[{"AttributeName": "pk", "AttributeType": "S"}],
            BillingMode="PAY_PER_REQUEST",
        )
        yield boto3.resource("dynamodb", region_name="us-east-1").Table("blog-machine-jobs-test")


@pytest.fixture
def s3_bucket(aws_credentials):
    with mock_aws():
        client = boto3.client("s3", region_name="us-east-1")
        client.create_bucket(Bucket="blog-machine-artefacts-test")
        yield client


@pytest.fixture
def aws_credentials():
    """Mocked AWS credentials for moto."""
    os.environ["AWS_ACCESS_KEY_ID"] = "testing"
    os.environ["AWS_SECRET_ACCESS_KEY"] = "testing"
    os.environ["AWS_SECURITY_TOKEN"] = "testing"
    os.environ["AWS_SESSION_TOKEN"] = "testing"


# ─── Sample data ──────────────────────────────────────────────────────────────


@pytest.fixture
def sample_job():
    from backend.models.job import Job

    return Job(
        topic="Building Serverless AI Pipelines on AWS",
        audience="AWS solutions architects",
        tone="technical",
        target_word_count=1500,
    )


@pytest.fixture
def sample_create_request():
    from backend.models.api import CreateJobRequest

    return CreateJobRequest(
        topic="Building Serverless AI Pipelines on AWS",
        audience="AWS solutions architects",
        tone="technical",
        targetWordCount=1500,
    )
