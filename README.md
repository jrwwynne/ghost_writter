# AWS Blog Writing Machine

A production-minded MVP that uses AWS-native services to orchestrate specialised AI agents through a ten-stage pipeline — from topic outline to human-approved, publication-ready blog post.

---

## What It Does

The AWS Blog Writing Machine accepts a blog topic, audience, and tone via a REST API, then:

1. Generates a structured outline (Topic Strategist Agent)
2. Retrieves and synthesises source material (Research Agent)
3. Writes a full Markdown draft (Writer Agent)
4. Fact-checks every major claim against the research pack (Validation Agent)
5. Edits the draft for clarity and consistency (Editor Agent)
6. Produces SEO metadata and a LinkedIn post (Metadata Agent)
7. Pauses for **human review and approval**
8. Finalises and stores all outputs in S3

A React frontend provides job submission, workflow status tracking, draft review, approve/reject controls, and downloadable output artefacts.

---

## Architecture Overview

```
Browser → API Gateway → Lambda (FastAPI)
                              ↓
                      Step Functions (10 stages)
                              ↓
            ┌─────────────────────────────────┐
            │  Stage Lambdas (one per stage)  │
            │  each invoking a Strands Agent  │
            │  backed by Amazon Bedrock       │
            └─────────────────────────────────┘
                       ↓           ↓
                  DynamoDB        S3
               (job state)   (artefacts)
```

See [docs/architecture.md](docs/architecture.md) for the full Mermaid diagram.

---

## Why Step Functions + Strands + Bedrock?

**AWS Step Functions** provides:
- Durable, resumable workflow execution (Standard Workflow — up to 1 year)
- Built-in retry logic with exponential backoff
- `WaitForTaskToken` — the native mechanism for pausing until a human acts
- Visual execution tracing in the AWS Console

**AWS Strands Agents** provides:
- A consistent, model-driven SDK for agentic AI on AWS
- Clean separation: system prompt + tools + typed I/O per agent
- Native Bedrock integration with a simple model-swap path
- An actively maintained open-source framework from AWS

**Amazon Bedrock** provides:
- Managed model inference with no infrastructure to operate
- Claude 3.5 Sonnet by default — excellent for long-form technical writing
- A single API for multiple foundation models if you want to compare

---

## Repository Layout

```
/
├── frontend/                    React + TypeScript + Vite frontend
│   └── src/
│       ├── api/                 API client + job endpoints
│       ├── components/          WorkflowTimeline, OutputArtifacts, etc.
│       ├── pages/               CreateJob, JobDetail, Review, Outputs
│       └── types/               Shared TypeScript types
│
├── backend/
│   ├── app/                     FastAPI application (routes, middleware)
│   ├── agents/                  Strands agent implementations (one per agent)
│   ├── services/                Job, storage, workflow, output, quality services
│   │   └── research/            ResearchProvider interface + mock provider
│   ├── repositories/            DynamoDB and S3 access layers
│   ├── models/                  Pydantic domain models and API schemas
│   ├── prompts/                 Versioned prompt files (one per agent)
│   ├── lambda/handlers/         Lambda handler entry points (one per stage)
│   └── tests/                   Unit and integration tests
│
├── infra/
│   ├── modules/
│   │   ├── api/                 API Gateway (HTTP API v2)
│   │   ├── lambda/              Lambda functions + layer
│   │   ├── step_functions/      State machine definition
│   │   ├── s3/                  Artefact bucket with versioning + lifecycle
│   │   ├── dynamodb/            Jobs table (PAY_PER_REQUEST)
│   │   ├── iam/                 Least-privilege execution roles
│   │   └── eventbridge/         Optional scheduled trigger
│   └── environments/
│       └── dev/                 Dev environment wiring + tfvars
│
├── docs/
│   ├── architecture.md          Mermaid architecture diagram
│   ├── workflow.md              State machine diagram + stage details
│   ├── data-model.md            DynamoDB schema + S3 key layout + artefact schemas
│   ├── prompt-versioning.md     Prompt management approach
│   └── future-enhancements.md  Documented next steps
│
├── scripts/
│   ├── package_lambda.sh        Build Lambda package + layer ZIPs
│   ├── deploy.sh                Package + Terraform apply
│   └── seed_job.py              Insert sample job for testing
│
├── .env.example                 Environment variable reference
├── Makefile                     Development task runner
└── README.md                    This file
```

---

## Local Development

### Prerequisites

- Python 3.12+
- Node.js 20+
- AWS CLI configured (`aws configure`)
- (Optional) Terraform 1.6+ for infrastructure deployment

### Backend

```bash
# 1. Install dependencies
make install-dev

# 2. Copy and edit the env file
cp .env.example .env
# Set MOCK_BEDROCK=true and RESEARCH_PROVIDER=mock for fully local mode
# Set DYNAMODB_TABLE_NAME and S3_BUCKET_NAME to real AWS resources, or
# point to local DynamoDB with DYNAMODB_ENDPOINT_URL=http://localhost:8000

# 3. Start the API server
make run-local
# → http://localhost:8000
# → Docs: http://localhost:8000/docs
```

The backend runs with `MOCK_BEDROCK=true` in local mode, returning fixture
responses for all agent stages so you can test the full workflow without
Bedrock credentials or charges.

### Frontend

```bash
# 1. Install dependencies
make frontend-install

# 2. Create a local env file
echo "VITE_API_BASE_URL=" > frontend/.env.local
# Leave empty to use the Vite proxy (proxies /jobs/* to http://localhost:8000)

# 3. Start the dev server
make frontend-dev
# → http://localhost:5173
```

### Running Tests

```bash
make test          # unit tests
make test-cov      # with coverage report
```

### Seeding a Sample Job

```bash
# Requires the backend to be running
make seed
```

---

## Terraform Deployment

### First-Time Setup

```bash
# 1. Package Lambda artefacts
make package-lambda

# 2. Initialise Terraform
make tf-init

# 3. Copy and fill in your tfvars
cp infra/environments/dev/terraform.tfvars.example infra/environments/dev/terraform.tfvars
# Edit terraform.tfvars: set aws_region, aws_profile, cors_origins

# 4. Plan
make tf-plan

# 5. Apply (prompts for confirmation)
make tf-apply
```

> **Note:** On first apply, the IAM role references the Step Functions ARN.
> Run `terraform apply` twice if you see a dependency error on the first run,
> or use `-target=module.step_functions` on the first pass.

### After Deployment

```bash
# Show API URL and other outputs
make tf-output

# Update frontend env to point at the real API
echo "VITE_API_BASE_URL=<api_endpoint from tf-output>" > frontend/.env.local

# Build frontend
make frontend-build
# Deploy frontend/dist/ to S3/CloudFront or your preferred hosting
```

---

## Required AWS Permissions

The deploying IAM user/role needs:

- `lambda:*`
- `dynamodb:*`
- `s3:*`
- `states:*` (Step Functions)
- `apigateway:*`
- `iam:CreateRole`, `iam:PutRolePolicy`, `iam:PassRole`
- `logs:*`
- `scheduler:*` (if EventBridge schedule is enabled)
- `bedrock:InvokeModel` (for the Lambda execution role — Terraform grants this)

---

## Environment Variables

See [.env.example](.env.example) for the full reference.

Key variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `AWS_REGION` | `us-east-1` | AWS region |
| `BEDROCK_MODEL_ID` | `anthropic.claude-3-5-sonnet-20241022-v2:0` | Model for all agents |
| `DYNAMODB_TABLE_NAME` | — | DynamoDB jobs table name |
| `S3_BUCKET_NAME` | — | S3 artefacts bucket |
| `STEP_FUNCTIONS_ARN` | — | State machine ARN (set after tf-apply) |
| `RESEARCH_PROVIDER` | `mock` | Research provider (`mock` or future real provider) |
| `MOCK_BEDROCK` | `false` | Return fixture responses instead of calling Bedrock |
| `MINIMUM_WORD_COUNT` | `800` | Quality check threshold |

---

## How Approval Works

1. After `EditArticle` completes, the workflow reaches `AwaitHumanApproval`
2. Step Functions issues a **task token** and pauses execution
3. The `await_approval` Lambda stores the token in DynamoDB and sets `approval_state = pending`
4. The frontend polls `GET /jobs/{jobId}` and detects `status = awaiting_approval`
5. It navigates to the Review page, loads the edited draft, and presents Approve / Reject controls
6. On **Approve**: the API calls `SendTaskSuccess` → execution resumes → `FinaliseOutputs` → `CompleteJob`
7. On **Reject**: the API calls `SendTaskFailure` → execution catches the error → `MarkJobFailed` stores the reviewer feedback

Reviewer feedback is stored on the job record for future reference.

---

## Known Limitations

- **Mock research only** — the MVP ships with a mock provider returning curated AWS source records. Real retrieval requires implementing `ResearchProvider`.
- **No authentication** — the API is open. Add Cognito + API Gateway JWT authorisation before making it public.
- **Single region** — no multi-region failover; artefacts replicate across AZs within one region.
- **Lambda cold starts** — the Writer and Editor Lambdas (1 GB, 600s) may have 2–5s cold starts. Provisioned concurrency can mitigate this.
- **No revision loop** — rejected jobs are marked failed; the pipeline does not automatically retry with feedback applied. See [future-enhancements.md](docs/future-enhancements.md).
- **Bedrock model availability** — Claude 3.5 Sonnet must be enabled in your Bedrock account for the selected region.

---

## Future Enhancements

See [docs/future-enhancements.md](docs/future-enhancements.md) for detailed notes on:

- Real retrieval (Brave Search, Tavily, Bedrock Knowledge Bases)
- Scheduled topic generation via EventBridge
- Slack / email review notifications
- CMS publishing integration
- Multi-user auth and role-based approvals
- Model evaluation and prompt regression tests
- Job revision loop after rejection

---

## Quick Reference

```bash
make run-local        # Start API on :8000
make frontend-dev     # Start frontend on :5173
make test             # Run tests
make package-lambda   # Build Lambda ZIPs
make tf-apply         # Deploy to AWS
make tf-output        # Show deployed endpoints
make seed             # Insert sample job
```
# ghost_writter
# ghost_writter
# ghost_writter
