"""
Mock research provider returning curated AWS documentation and blog-style records.

Used in local development and test environments. Produces realistic-looking
source records without making any external HTTP calls.
"""

from __future__ import annotations

import uuid
from backend.services.research.base import ResearchProvider, SourceRecord

# A bank of pre-authored AWS-themed source records, indexed by topic keyword
_AWS_SOURCES: list[dict] = [
    {
        "claim_text": "Amazon S3 provides 99.999999999% (eleven nines) of data durability.",
        "source_title": "Amazon S3 – Object storage built to retrieve any amount of data",
        "source_url": "https://aws.amazon.com/s3/",
        "evidence_summary": (
            "AWS documentation states that S3 stores data with 99.999999999% durability "
            "by automatically creating and storing copies of all S3 objects across multiple "
            "Availability Zones. This durability level corresponds to an expected average "
            "annual loss of 0.000000001% of objects."
        ),
        "confidence_score": 0.99,
        "ambiguity_notes": None,
        "keywords": ["s3", "storage", "durability", "object"],
    },
    {
        "claim_text": "AWS Lambda allows you to run code without provisioning or managing servers.",
        "source_title": "AWS Lambda – Serverless compute service",
        "source_url": "https://aws.amazon.com/lambda/",
        "evidence_summary": (
            "Lambda executes code in response to events and automatically manages the "
            "underlying compute resources. Developers pay only for the compute time consumed, "
            "making it cost-effective for event-driven architectures."
        ),
        "confidence_score": 0.98,
        "ambiguity_notes": None,
        "keywords": ["lambda", "serverless", "compute", "function"],
    },
    {
        "claim_text": "Amazon Bedrock provides access to foundation models from leading AI companies via a unified API.",
        "source_title": "Amazon Bedrock – Build and scale generative AI applications",
        "source_url": "https://aws.amazon.com/bedrock/",
        "evidence_summary": (
            "Amazon Bedrock is a fully managed service that offers a choice of high-performing "
            "foundation models (FMs) from AI companies including AI21 Labs, Anthropic, Cohere, "
            "Meta, Mistral, Stability AI, and Amazon via a single API, with a broad set of "
            "capabilities needed to build generative AI applications."
        ),
        "confidence_score": 0.97,
        "ambiguity_notes": None,
        "keywords": ["bedrock", "ai", "llm", "generative", "foundation model", "claude"],
    },
    {
        "claim_text": "AWS Step Functions orchestrates distributed applications using visual workflows.",
        "source_title": "AWS Step Functions – Visual workflow service for distributed applications",
        "source_url": "https://aws.amazon.com/step-functions/",
        "evidence_summary": (
            "Step Functions is a serverless orchestration service that lets you combine AWS Lambda "
            "functions and other AWS services to build business-critical applications. It provides "
            "built-in error handling, retry logic, and state management without managing servers."
        ),
        "confidence_score": 0.96,
        "ambiguity_notes": None,
        "keywords": ["step functions", "workflow", "orchestration", "state machine", "sfn"],
    },
    {
        "claim_text": "Amazon DynamoDB delivers single-digit millisecond performance at any scale.",
        "source_title": "Amazon DynamoDB – Fast and flexible NoSQL database service",
        "source_url": "https://aws.amazon.com/dynamodb/",
        "evidence_summary": (
            "DynamoDB is a fully managed, serverless, key-value NoSQL database designed to run "
            "high-performance applications at any scale. It offers consistent, single-digit "
            "millisecond response times and supports tables of virtually any size."
        ),
        "confidence_score": 0.95,
        "ambiguity_notes": "Performance claims depend on proper partition-key design and capacity mode.",
        "keywords": ["dynamodb", "nosql", "database", "latency", "performance"],
    },
    {
        "claim_text": "Amazon API Gateway handles up to hundreds of thousands of concurrent API calls.",
        "source_title": "Amazon API Gateway – Build, deploy, and manage APIs at scale",
        "source_url": "https://aws.amazon.com/api-gateway/",
        "evidence_summary": (
            "API Gateway handles all the tasks involved in accepting and processing up to hundreds "
            "of thousands of concurrent API calls, including traffic management, CORS support, "
            "authorisation, access control, throttling, monitoring, and API version management."
        ),
        "confidence_score": 0.94,
        "ambiguity_notes": "Exact limits depend on account quotas and region.",
        "keywords": ["api gateway", "rest api", "websocket", "http api"],
    },
    {
        "claim_text": "AWS Strands Agents provides a model-driven SDK for building AI agents on AWS.",
        "source_title": "AWS Strands Agents – Open-source agentic AI framework",
        "source_url": "https://github.com/strands-agents/sdk-python",
        "evidence_summary": (
            "Strands Agents is an open-source Python SDK from AWS that takes a model-driven "
            "approach to building and running AI agents. Developers define tools and system "
            "prompts; the framework handles the agentic loop, tool execution, and Bedrock integration."
        ),
        "confidence_score": 0.92,
        "ambiguity_notes": "SDK is relatively new; API surface may evolve between minor versions.",
        "keywords": ["strands", "agents", "agentic", "sdk", "ai", "bedrock"],
    },
    {
        "claim_text": "Amazon CloudWatch provides observability for AWS resources and applications.",
        "source_title": "Amazon CloudWatch – Observability for AWS and on-premises resources",
        "source_url": "https://aws.amazon.com/cloudwatch/",
        "evidence_summary": (
            "CloudWatch collects monitoring and operational data as logs, metrics, and events, "
            "providing a unified view of AWS resources, applications, and services. It supports "
            "dashboards, alarms, and anomaly detection out of the box."
        ),
        "confidence_score": 0.97,
        "ambiguity_notes": None,
        "keywords": ["cloudwatch", "observability", "monitoring", "logs", "metrics"],
    },
    {
        "claim_text": "Amazon EventBridge enables event-driven architectures with a serverless event bus.",
        "source_title": "Amazon EventBridge – Serverless event bus",
        "source_url": "https://aws.amazon.com/eventbridge/",
        "evidence_summary": (
            "EventBridge is a serverless event bus service that makes it easy to connect "
            "application components together using data from your own applications, integrated "
            "SaaS applications, and AWS services."
        ),
        "confidence_score": 0.95,
        "ambiguity_notes": None,
        "keywords": ["eventbridge", "event", "bus", "schedule", "cron"],
    },
    {
        "claim_text": "Terraform by HashiCorp enables infrastructure as code across multiple cloud providers.",
        "source_title": "Terraform – Infrastructure as Code",
        "source_url": "https://www.terraform.io/",
        "evidence_summary": (
            "Terraform is an open-source infrastructure-as-code tool that allows teams to define "
            "cloud and on-premises resources in human-readable configuration files that can be "
            "versioned, reused, and shared."
        ),
        "confidence_score": 0.96,
        "ambiguity_notes": None,
        "keywords": ["terraform", "iac", "infrastructure", "deployment"],
    },
]


class MockResearchProvider(ResearchProvider):
    """
    Returns pre-authored AWS-themed source records for demo purposes.

    Matching is keyword-based: sources whose keywords overlap with the topic
    are returned first, followed by generic AWS best-practice records.
    No external HTTP calls are made.
    """

    @property
    def name(self) -> str:
        return "mock"

    def search(self, topic: str, claims: list[str] | None = None) -> list[SourceRecord]:
        topic_lower = topic.lower()
        scored: list[tuple[float, dict]] = []

        for source in _AWS_SOURCES:
            keyword_hits = sum(1 for kw in source["keywords"] if kw in topic_lower)
            # Boost by keyword overlap, then confidence_score as tiebreaker
            score = keyword_hits * 10 + source["confidence_score"]
            scored.append((score, source))

        # Sort by relevance score descending, take top 6
        scored.sort(key=lambda x: x[0], reverse=True)
        top = [s for _, s in scored[:6]]

        records: list[SourceRecord] = []
        for idx, src in enumerate(top):
            records.append(
                SourceRecord(
                    claim_id=f"claim_{idx + 1:03d}",
                    claim_text=src["claim_text"],
                    source_title=src["source_title"],
                    source_url=src["source_url"],
                    evidence_summary=src["evidence_summary"],
                    confidence_score=src["confidence_score"],
                    ambiguity_notes=src.get("ambiguity_notes"),
                )
            )

        return records
