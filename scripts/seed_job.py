#!/usr/bin/env python3
"""
seed_job.py — insert a sample job into DynamoDB for local testing.

Usage:
    python scripts/seed_job.py
    python scripts/seed_job.py --endpoint http://localhost:8000  # use local API

Set DYNAMODB_TABLE_NAME and AWS_REGION as environment variables, or rely on
.env defaults.
"""

import argparse
import json
import os
import sys
from pathlib import Path

# Add project root to path so we can import backend modules
ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv

load_dotenv(ROOT / ".env")


def seed_via_api(api_base: str) -> None:
    """POST a job to the running API and print the response."""
    import urllib.request

    payload = json.dumps(
        {
            "topic": "Building a production-ready serverless blog pipeline with AWS Step Functions and Amazon Bedrock",
            "audience": "Senior AWS solutions architects",
            "tone": "technical",
            "targetWordCount": 1800,
        }
    ).encode()

    req = urllib.request.Request(
        f"{api_base}/jobs",
        data=payload,
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=15) as resp:
        body = json.loads(resp.read())

    print("✅ Job created via API:")
    print(json.dumps(body, indent=2))
    print(f"\nOpen: {api_base.replace('http://localhost:8000', 'http://localhost:5173')}/jobs/{body['job_id']}")


def seed_via_dynamodb() -> None:
    """Write a sample job directly into DynamoDB (no API server required)."""
    import boto3

    table_name = os.environ.get("DYNAMODB_TABLE_NAME", "blog-machine-jobs-test")
    endpoint = os.environ.get("DYNAMODB_ENDPOINT_URL") or None
    region = os.environ.get("AWS_REGION", "us-east-1")

    from backend.models.job import Job, JobStatus

    job = Job(
        topic="Building a production-ready serverless blog pipeline with AWS Step Functions and Amazon Bedrock",
        audience="Senior AWS solutions architects",
        tone="technical",
        target_word_count=1800,
    )
    job.status = JobStatus.PENDING

    dynamodb = boto3.resource("dynamodb", region_name=region, endpoint_url=endpoint)
    table = dynamodb.Table(table_name)
    table.put_item(Item=job.to_dynamo_item())

    print(f"✅ Seed job inserted into DynamoDB table '{table_name}':")
    print(f"   job_id  = {job.job_id}")
    print(f"   topic   = {job.topic}")
    print(f"   status  = {job.status}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Seed a sample job")
    parser.add_argument(
        "--endpoint",
        default="http://localhost:8000",
        help="API base URL (default: http://localhost:8000). Pass --dynamo to write directly.",
    )
    parser.add_argument(
        "--dynamo",
        action="store_true",
        help="Write directly to DynamoDB instead of the API",
    )
    args = parser.parse_args()

    if args.dynamo:
        seed_via_dynamodb()
    else:
        seed_via_api(args.endpoint)
