#!/usr/bin/env python3
"""
generate.py — CLI for the AWS Blog Writing Machine.

Runs the full agent pipeline locally, calling Amazon Bedrock directly.
Writes the final blog post as a Markdown file.

Usage:
    python3 scripts/generate.py "Your topic here"
    python3 scripts/generate.py "Your topic here" --audience "AWS architects" --tone technical --words 1500
    python3 scripts/generate.py "Your topic here" --output my-post.md
    python3 scripts/generate.py "Your topic here" --model anthropic.claude-3-5-haiku-20241022-v1:0

Requirements:
    pip3 install boto3 pydantic

AWS credentials must be configured (aws configure / SSO login).
Bedrock model access must be enabled in the AWS Console.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import textwrap
from datetime import datetime
from pathlib import Path

# ── dependency check ─────────────────────────────────────────────────────────
try:
    import boto3
    from botocore.exceptions import ClientError
except ImportError:
    sys.exit("boto3 is required. Run: pip3 install boto3")

try:
    from pydantic import BaseModel
except ImportError:
    sys.exit("pydantic is required. Run: pip3 install pydantic")

# ── paths ─────────────────────────────────────────────────────────────────────
REPO_ROOT   = Path(__file__).parent.parent
PROMPTS_DIR = REPO_ROOT / "backend" / "prompts"
OUTPUT_DIR  = REPO_ROOT / "output"

# ── defaults ──────────────────────────────────────────────────────────────────
DEFAULT_MODEL  = "anthropic.claude-3-7-sonnet-20250219-v1:0"
DEFAULT_REGION = "us-east-1"

# ── AWS mock sources (no external HTTP) ───────────────────────────────────────
MOCK_SOURCES = [
    {
        "claim_id": "claim_001",
        "claim_text": "Amazon S3 provides 99.999999999% (eleven nines) of data durability.",
        "source_title": "Amazon S3 – Object storage built to retrieve any amount of data",
        "source_url": "https://aws.amazon.com/s3/",
        "evidence_summary": "AWS documentation states that S3 stores data with 99.999999999% durability by automatically creating and storing copies across multiple Availability Zones.",
        "confidence_score": 0.99,
    },
    {
        "claim_id": "claim_002",
        "claim_text": "AWS Lambda runs code without provisioning or managing servers.",
        "source_title": "AWS Lambda – Serverless compute service",
        "source_url": "https://aws.amazon.com/lambda/",
        "evidence_summary": "Lambda executes code in response to events and automatically manages the underlying compute resources. Developers pay only for the compute time consumed.",
        "confidence_score": 0.98,
    },
    {
        "claim_id": "claim_003",
        "claim_text": "Amazon Bedrock provides access to foundation models from leading AI companies via a unified API.",
        "source_title": "Amazon Bedrock – Build and scale generative AI applications",
        "source_url": "https://aws.amazon.com/bedrock/",
        "evidence_summary": "Amazon Bedrock is a fully managed service offering foundation models from AI21 Labs, Anthropic, Cohere, Meta, Mistral, Stability AI, and Amazon via a single API.",
        "confidence_score": 0.97,
    },
    {
        "claim_id": "claim_004",
        "claim_text": "AWS Step Functions orchestrates distributed applications using visual workflows with built-in retry logic.",
        "source_title": "AWS Step Functions – Visual workflow service",
        "source_url": "https://aws.amazon.com/step-functions/",
        "evidence_summary": "Step Functions is a serverless orchestration service that combines Lambda functions and other AWS services. It provides built-in error handling, retry logic, and state management.",
        "confidence_score": 0.96,
    },
    {
        "claim_id": "claim_005",
        "claim_text": "Amazon DynamoDB delivers single-digit millisecond performance at any scale.",
        "source_title": "Amazon DynamoDB – Fast and flexible NoSQL database",
        "source_url": "https://aws.amazon.com/dynamodb/",
        "evidence_summary": "DynamoDB is a fully managed, serverless, key-value NoSQL database designed for high-performance applications at any scale with consistent single-digit millisecond response times.",
        "confidence_score": 0.95,
    },
    {
        "claim_id": "claim_006",
        "claim_text": "AWS Strands Agents provides a model-driven SDK for building AI agents on AWS.",
        "source_title": "AWS Strands Agents – Open-source agentic AI framework",
        "source_url": "https://github.com/strands-agents/sdk-python",
        "evidence_summary": "Strands Agents is an open-source Python SDK that takes a model-driven approach to building and running AI agents, handling the agentic loop, tool execution, and Bedrock integration.",
        "confidence_score": 0.92,
    },
]


# ─────────────────────────────────────────────────────────────────────────────
# Bedrock client
# ─────────────────────────────────────────────────────────────────────────────

def make_client(region: str, profile: str | None) -> object:
    session = boto3.Session(profile_name=profile) if profile else boto3.Session()
    return session.client("bedrock-runtime", region_name=region)


def call_bedrock(client, model_id: str, system_prompt: str, user_message: str) -> str:
    """
    Call Bedrock via the Converse API and return the assistant's text response.
    """
    try:
        response = client.converse(
            modelId=model_id,
            system=[{"text": system_prompt}],
            messages=[{"role": "user", "content": [{"text": user_message}]}],
            inferenceConfig={"maxTokens": 8192, "temperature": 0.3},
        )
        return response["output"]["message"]["content"][0]["text"]
    except ClientError as exc:
        code = exc.response["Error"]["Code"]
        msg  = exc.response["Error"]["Message"]
        if code == "AccessDeniedException":
            sys.exit(
                f"\n❌ Bedrock access denied for model '{model_id}'.\n"
                "   → Open the AWS Console → Amazon Bedrock → Model access\n"
                "   → Enable the model and wait for 'Access granted' status.\n"
            )
        sys.exit(f"\n❌ Bedrock error ({code}): {msg}\n")


# ─────────────────────────────────────────────────────────────────────────────
# Prompt loader
# ─────────────────────────────────────────────────────────────────────────────

def load_prompt(filename: str) -> str:
    path = PROMPTS_DIR / filename
    if not path.exists():
        sys.exit(f"Prompt file not found: {path}")
    return path.read_text(encoding="utf-8")


# ─────────────────────────────────────────────────────────────────────────────
# JSON parser (handles model responses that wrap JSON in markdown fences)
# ─────────────────────────────────────────────────────────────────────────────

def parse_json(raw: str) -> dict:
    text = raw.strip()
    if text.startswith("```"):
        lines = text.splitlines()
        end   = next((i for i in range(len(lines) - 1, 0, -1) if lines[i].strip() == "```"), len(lines))
        text  = "\n".join(lines[1:end]).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        # Last resort: find the first { ... } block
        match = re.search(r"\{.*\}", text, re.DOTALL)
        if match:
            return json.loads(match.group())
        raise ValueError(f"Could not parse JSON from model response:\n{raw[:300]}")


# ─────────────────────────────────────────────────────────────────────────────
# Pipeline stages
# ─────────────────────────────────────────────────────────────────────────────

def stage_generate_outline(client, model_id: str, topic: str, audience: str, tone: str, words: int) -> dict:
    print("  → Generating outline…")
    system = load_prompt("topic_strategist_v1.txt")
    user   = (
        f"Topic: {topic}\n"
        f"Audience: {audience}\n"
        f"Tone: {tone}\n"
        f"Target word count: {words}\n\n"
        "Generate a complete blog outline following your instructions exactly."
    )
    raw     = call_bedrock(client, model_id, system, user)
    outline = parse_json(raw)
    print(f"     Title: {outline.get('working_title', '(untitled)')}")
    print(f"     Sections: {len(outline.get('sections', []))}")
    return outline


def stage_research(topic: str) -> list[dict]:
    """Return mock research sources filtered by topic keywords."""
    print("  → Gathering research sources (mock provider)…")
    topic_lower = topic.lower()
    scored = []
    for src in MOCK_SOURCES:
        hits  = sum(1 for kw in ["aws", "lambda", "s3", "bedrock", "step", "dynamo", "strands"]
                    if kw in topic_lower and kw in src["claim_text"].lower())
        score = hits * 10 + src["confidence_score"]
        scored.append((score, src))
    scored.sort(key=lambda x: x[0], reverse=True)
    sources = [s for _, s in scored[:5]]
    print(f"     Sources: {len(sources)} records")
    return sources


def stage_write_draft(client, model_id: str, outline: dict, sources: list[dict], audience: str, tone: str, words: int) -> str:
    print("  → Writing first draft…")
    system = load_prompt("writer_agent_v1.txt")
    user   = (
        f"Outline:\n{json.dumps(outline, indent=2)}\n\n"
        f"Research Pack:\n{json.dumps({'claims': sources}, indent=2)}\n\n"
        f"Style Guide:\n{{'audience': '{audience}', 'tone': '{tone}', 'target_word_count': {words}}}\n\n"
        "Write the complete Markdown article following your instructions."
    )
    draft = call_bedrock(client, model_id, system, user)
    wc    = len(draft.split())
    print(f"     Draft word count: {wc:,}")
    return draft


def stage_edit(client, model_id: str, draft: str, audience: str, tone: str) -> str:
    print("  → Editing draft…")
    system = load_prompt("editor_agent_v1.txt")

    # Build a minimal validation report to guide the editor
    word_count = len(draft.split())
    has_conclusion = bool(re.search(
        r"^#{1,3}\s*(conclusion|summary|wrap.?up|next steps)", draft, re.IGNORECASE | re.MULTILINE
    ))
    quality_flags = []
    if not has_conclusion:
        quality_flags.append({
            "flag_type": "missing_conclusion",
            "description": "No Conclusion or Summary section detected.",
            "severity": "error",
        })
    if word_count < 800:
        quality_flags.append({
            "flag_type": "below_word_count",
            "description": f"Draft has {word_count} words; minimum is 800.",
            "severity": "error",
        })

    validation_report = {
        "overall_pass": len([f for f in quality_flags if f["severity"] == "error"]) == 0,
        "claim_validations": [],
        "quality_flags": quality_flags,
        "supported_count": len([s for s in MOCK_SOURCES[:5]]),
        "weakly_supported_count": 0,
        "unsupported_count": 0,
        "outdated_count": 0,
    }

    user = (
        f"Draft:\n{draft}\n\n"
        f"Validation Report:\n{json.dumps(validation_report, indent=2)}\n\n"
        f"Style Guide:\n{{'audience': '{audience}', 'tone': '{tone}'}}\n\n"
        "Edit the draft to resolve all validation findings and improve overall quality."
    )
    edited = call_bedrock(client, model_id, system, user)
    wc     = len(edited.split())
    print(f"     Edited word count: {wc:,}")
    return edited


# ─────────────────────────────────────────────────────────────────────────────
# Output helpers
# ─────────────────────────────────────────────────────────────────────────────

def make_slug(title: str) -> str:
    slug = title.lower()
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    slug = re.sub(r"[\s]+", "-", slug.strip())
    slug = re.sub(r"-+", "-", slug)
    return slug[:60]


def extract_title(content: str) -> str:
    match = re.search(r"^#\s+(.+)", content, re.MULTILINE)
    return match.group(1).strip() if match else "blog-post"


def write_output(content: str, output_path: Path, topic: str) -> Path:
    OUTPUT_DIR.mkdir(exist_ok=True)

    if output_path.suffix == "":
        output_path = output_path.with_suffix(".md")

    # Prepend a small metadata header
    now     = datetime.now().strftime("%Y-%m-%d")
    header  = f"<!-- Generated by AWS Blog Writing Machine on {now} -->\n<!-- Topic: {topic} -->\n\n"
    final   = header + content

    output_path.write_text(final, encoding="utf-8")
    return output_path


# ─────────────────────────────────────────────────────────────────────────────
# Main CLI
# ─────────────────────────────────────────────────────────────────────────────

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate a technical AWS blog post as a Markdown file.",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent("""
            Examples:
              python3 scripts/generate.py "How AWS Step Functions simplifies distributed systems"
              python3 scripts/generate.py "Building event-driven pipelines with EventBridge" \\
                --audience "serverless developers" --tone conversational --words 1200
              python3 scripts/generate.py "DynamoDB single-table design" --output ~/Desktop/dynamo-post.md
        """),
    )

    parser.add_argument("topic",    help="Blog topic or title idea (be specific)")
    parser.add_argument("--audience", default="AWS solutions architects",
                        help="Target readership (default: AWS solutions architects)")
    parser.add_argument("--tone",     default="technical",
                        choices=["technical", "conversational", "executive", "tutorial"],
                        help="Writing tone (default: technical)")
    parser.add_argument("--words",    type=int, default=1500,
                        help="Target word count (default: 1500)")
    parser.add_argument("--output",   type=Path, default=None,
                        help="Output file path (default: output/<slug>.md)")
    parser.add_argument("--model",    default=DEFAULT_MODEL,
                        help=f"Bedrock model ID (default: {DEFAULT_MODEL})")
    parser.add_argument("--region",   default=os.environ.get("AWS_REGION", DEFAULT_REGION),
                        help=f"AWS region (default: {DEFAULT_REGION})")
    parser.add_argument("--profile",  default=os.environ.get("AWS_PROFILE"),
                        help="AWS CLI profile name (default: env AWS_PROFILE or default)")
    parser.add_argument("--skip-edit", action="store_true",
                        help="Skip the editor pass (faster, lower cost)")

    args = parser.parse_args()

    print()
    print("╔══════════════════════════════════════════════════════╗")
    print("║         AWS Blog Writing Machine — CLI               ║")
    print("╚══════════════════════════════════════════════════════╝")
    print(f"  Topic    : {args.topic}")
    print(f"  Audience : {args.audience}")
    print(f"  Tone     : {args.tone}")
    print(f"  Words    : {args.words:,}")
    print(f"  Model    : {args.model}")
    print(f"  Region   : {args.region}")
    print()

    # Initialise Bedrock client
    client = make_client(args.region, args.profile)

    # ── Stage 1: Outline ──────────────────────────────────────────────────────
    print("Stage 1/4  Generate outline")
    outline = stage_generate_outline(
        client, args.model, args.topic, args.audience, args.tone, args.words
    )

    # ── Stage 2: Research ─────────────────────────────────────────────────────
    print("Stage 2/4  Research sources")
    sources = stage_research(args.topic)

    # ── Stage 3: Draft ────────────────────────────────────────────────────────
    print("Stage 3/4  Write draft")
    draft = stage_write_draft(
        client, args.model, outline, sources, args.audience, args.tone, args.words
    )

    # ── Stage 4: Edit ─────────────────────────────────────────────────────────
    if args.skip_edit:
        print("Stage 4/4  Edit  (skipped)")
        final_content = draft
    else:
        print("Stage 4/4  Edit draft")
        final_content = stage_edit(client, args.model, draft, args.audience, args.tone)

    # ── Determine output path ─────────────────────────────────────────────────
    title = extract_title(final_content) or args.topic
    slug  = make_slug(title)
    out   = args.output if args.output else OUTPUT_DIR / f"{slug}.md"

    out   = write_output(final_content, Path(out), args.topic)

    word_count = len(final_content.split())

    print()
    print("╔══════════════════════════════════════════════════════╗")
    print("║                      Done                            ║")
    print("╚══════════════════════════════════════════════════════╝")
    print(f"  Output : {out}")
    print(f"  Words  : {word_count:,}")
    print()
    print(f"  open {out}")
    print()


if __name__ == "__main__":
    main()
