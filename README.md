# AWS Blog Writing Machine

A production-minded MVP that uses AWS-native services to orchestrate specialised AI agents through a ten-stage pipeline — from topic outline to human-approved, publication-ready blog post.

---

## Quickest Way to Use It — Local CLI

No infrastructure deployment required. Calls Amazon Bedrock directly from your machine and writes the blog post as a `.md` file.

**One-time setup:**

```bash
# 1. Install the only two dependencies
pip3 install boto3 pydantic

# 2. Enable Bedrock model access in the AWS Console (one-time):
#    Bedrock → Model access → Enable "Claude 3.7 Sonnet"

# 3. Confirm your AWS credentials are working
aws sts get-caller-identity
```

**Generate a blog post:**

```bash
python3 scripts/generate.py "How AWS Step Functions simplifies distributed systems"
```

The finished Markdown file lands in `output/<slug>.md`.

**Options:**

```
python3 scripts/generate.py "<topic>" \
  --audience "serverless developers" \   # who you're writing for
  --tone     conversational \            # technical | conversational | executive | tutorial
  --words    1200 \                      # target word count
  --output   ~/Desktop/my-post.md \     # custom output path
  --model    anthropic.claude-3-5-haiku-20241022-v1:0 \  # faster / cheaper model
  --region   us-east-1 \                # AWS region
  --profile  my-aws-profile \           # named AWS CLI profile
  --skip-edit                           # skip the editor pass (faster)
```

**Example session:**

```
╔══════════════════════════════════════════════════════╗
║         AWS Blog Writing Machine — CLI               ║
╚══════════════════════════════════════════════════════╝
  Topic    : How AWS Step Functions simplifies distributed systems
  Audience : AWS solutions architects
  Tone     : technical
  Words    : 1,500
  Model    : anthropic.claude-3-7-sonnet-20250219-v1:0
  Region   : us-east-1

Stage 1/4  Generate outline
     Title: Orchestrating Distributed Systems Without the Complexity
     Sections: 7
Stage 2/4  Research sources
     Sources: 5 records
Stage 3/4  Write draft
     Draft word count: 1,623
Stage 4/4  Edit draft
     Edited word count: 1,548

╔══════════════════════════════════════════════════════╗
║                      Done                            ║
╚══════════════════════════════════════════════════════╝
  Output : output/orchestrating-distributed-systems-without-the-complexity.md
  Words  : 1,548

  open output/orchestrating-distributed-systems-without-the-complexity.md
```

> The script uses `boto3` + the Bedrock `converse` API directly — no other
> AWS services are needed. Your credentials are used only for Bedrock inference.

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
- Claude 3.7 Sonnet by default — excellent for long-form technical writing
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
│   ├── handlers/handlers/       Lambda handler entry points (one per stage)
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

## AWS Deployment

### Prerequisites

| Tool | Minimum version | Check |
|------|----------------|-------|
| AWS CLI | v2 | `aws --version` |
| Terraform | 1.6+ | `terraform --version` |
| Python | 3.12+ | `python3 --version` |
| pip | any | `pip3 --version` |
| Node.js | 20+ | `node --version` (frontend only) |

### Step 1 — Verify AWS credentials

```bash
aws sts get-caller-identity
```

You should see your account ID and assumed role. If not, re-authenticate:

```bash
# AWS SSO (most common for org accounts)
aws sso login --profile <your-profile>

# Or configure a named profile
aws configure --profile blog-machine
```

All subsequent commands assume the default profile has the right access. Pass
`--profile <name>` or set `AWS_PROFILE=<name>` to use a specific profile.

---

### Step 2 — Enable Bedrock model access

The agents use Amazon Bedrock. You must enable model access in your AWS account
**before deploying** — this is a one-time manual step in the console.

1. Open the [Amazon Bedrock console](https://console.aws.amazon.com/bedrock/home)
2. In the left nav, choose **Model access**
3. Click **Modify model access**
4. Enable at minimum one of:
   - **Anthropic → Claude 3.7 Sonnet** (`anthropic.claude-3-7-sonnet-20250219-v1:0`) — recommended
   - **Anthropic → Claude 3.5 Haiku** (`anthropic.claude-3-5-haiku-20241022-v1:0`) — faster, cheaper
5. Click **Save changes** and wait for status to show **Access granted** (usually < 2 minutes)

> **Which model?** Claude 3.7 Sonnet produces the highest quality drafts.
> Claude 3.5 Haiku is faster and cheaper — good for testing the pipeline end-to-end.
> Both are available in `us-east-1`. Update `bedrock_model_id` in your tfvars accordingly.

To verify access from the CLI:

```bash
aws bedrock invoke-model \
  --model-id anthropic.claude-3-7-sonnet-20250219-v1:0 \
  --body '{"anthropic_version":"bedrock-2023-05-31","max_tokens":10,"messages":[{"role":"user","content":"hi"}]}' \
  --cli-binary-format raw-in-base64-out \
  /tmp/bedrock-test.json && echo "✅ Model access confirmed" || echo "❌ Access denied"
```

---

### Step 3 — Package the Lambda artefacts

From the repository root:

```bash
bash scripts/package_lambda.sh
```

This produces two files in the repo root:

| File | Contents |
|------|----------|
| `lambda_package.zip` | The `backend/` application code |
| `lambda_layer.zip` | All Python pip dependencies (deployed as a Lambda Layer) |

Expected output:
```
✓ lambda_package.zip created (~2 MB)
✓ lambda_layer.zip   created (~40 MB)
```

> The layer ZIP can be large due to packages like `boto3` and `pydantic`.
> Lambda Layers have a 250 MB unzipped limit — the dependencies here are well within that.

---

### Step 4 — Configure Terraform variables

```bash
cp infra/environments/dev/terraform.tfvars.example \
   infra/environments/dev/terraform.tfvars
```

Open `infra/environments/dev/terraform.tfvars` and set:

```hcl
project_name = "blog-machine"
environment  = "dev"
aws_region   = "us-east-1"
aws_profile  = "default"   # or your named profile

# Match whatever model you enabled in Step 2
bedrock_model_id = "anthropic.claude-3-7-sonnet-20250219-v1:0"

# Paths are relative to infra/environments/dev/
lambda_package_zip_path = "../../../lambda_package.zip"
layer_zip_path          = "../../../lambda_layer.zip"

# Lock down CORS once you know your frontend URL; use * for initial testing
cors_origins = ["*"]

enable_schedule = false
```

> **Do not commit `terraform.tfvars`** — it is already in `.gitignore`.

---

### Step 5 — Initialise Terraform

```bash
cd infra/environments/dev
terraform init
```

Expected: `Terraform has been successfully initialized!`

---

### Step 6 — First apply (two-pass required)

There is a circular reference between the IAM module (which needs the Step
Functions ARN) and the Step Functions module (which hasn't been created yet on
a fresh account). Resolve it with a targeted first pass:

**Pass 1 — create Step Functions first:**

```bash
terraform apply \
  -var-file=terraform.tfvars \
  -target=module.dynamodb \
  -target=module.s3 \
  -target=module.step_functions \
  -auto-approve
```

**Pass 2 — create everything else:**

```bash
terraform apply -var-file=terraform.tfvars
```

Type `yes` when prompted. The full apply takes approximately 2–4 minutes.

> On subsequent deploys (e.g. after updating Lambda code) a single
> `terraform apply -var-file=terraform.tfvars` is sufficient.

---

### Step 7 — Capture the outputs

```bash
terraform output
```

You will see something like:

```
api_endpoint             = "https://abc123xyz.execute-api.us-east-1.amazonaws.com/dev"
dynamodb_table_name      = "blog-machine-jobs-dev"
s3_bucket_name           = "blog-machine-artefacts-dev-544382106184"
state_machine_arn        = "arn:aws:states:us-east-1:544382106184:stateMachine:blog-machine-dev-blog-workflow"
api_lambda_function_name = "blog-machine-dev-api"
```

Save the `api_endpoint` — you'll need it for the frontend and for direct API testing.

---

### Step 8 — Smoke-test the API

Replace `<api_endpoint>` with the value from Step 7:

```bash
API="https://abc123xyz.execute-api.us-east-1.amazonaws.com/dev"

# Health check
curl "$API/health"
# Expected: {"status":"ok","service":"blog-writing-machine"}

# Submit a job
curl -s -X POST "$API/jobs" \
  -H "Content-Type: application/json" \
  -d '{
    "topic": "How AWS Step Functions simplifies distributed systems",
    "audience": "AWS solutions architects",
    "tone": "technical",
    "targetWordCount": 1500
  }' | python3 -m json.tool
```

The response will include a `job_id`. Poll it until the workflow progresses:

```bash
JOB_ID="<job_id from above>"

watch -n 5 "curl -s $API/jobs/$JOB_ID | python3 -m json.tool | grep -E 'status|current_stage'"
```

The job will move through stages over several minutes (depending on model
latency) until it reaches `awaiting_approval`.

---

### Step 9 — Approve or reject via the API

When `status` is `awaiting_approval`:

```bash
# Approve
curl -s -X POST "$API/jobs/$JOB_ID/approve" \
  -H "Content-Type: application/json" \
  -d '{"comment": "Looks great — approved."}' | python3 -m json.tool

# Or reject with feedback
curl -s -X POST "$API/jobs/$JOB_ID/reject" \
  -H "Content-Type: application/json" \
  -d '{"feedback": "Please expand the IAM section with a concrete policy example."}' \
  | python3 -m json.tool
```

---

### Step 10 — Download the outputs

Once `status` is `completed`:

```bash
curl -s "$API/jobs/$JOB_ID/outputs" | python3 -m json.tool
```

The response contains pre-signed S3 URLs (valid for 1 hour) for every artefact:
`final_blog_url`, `seo_metadata_url`, `linkedin_post_url`, and more.

```bash
# Download the final blog post
FINAL_URL=$(curl -s "$API/jobs/$JOB_ID/outputs" | python3 -c "import sys,json; print(json.load(sys.stdin)['final_blog_url'])")
curl -s "$FINAL_URL" > final-blog.md
cat final-blog.md
```

---

### Step 11 — Deploy the frontend (optional)

```bash
# Point the frontend at your deployed API
echo "VITE_API_BASE_URL=$API" > frontend/.env.local

# Install and build
cd frontend
npm install
npm run build
# Output is in frontend/dist/
```

The simplest hosting option is S3 + CloudFront. You can also run it locally
against the live API:

```bash
npm run dev
# → http://localhost:5173 (proxied to $API via Vite dev server)
```

---

### Tearing Down

```bash
cd infra/environments/dev
terraform destroy -var-file=terraform.tfvars
```

> **Note:** The S3 bucket will fail to destroy if it contains objects.
> Empty it first: `aws s3 rm s3://<bucket-name> --recursive`

---

### Redeploying After Code Changes

When you update Lambda handler or agent code:

```bash
# From repo root
bash scripts/package_lambda.sh
cd infra/environments/dev
terraform apply -var-file=terraform.tfvars -auto-approve
```

Terraform detects the changed `source_code_hash` and updates only the affected
Lambda functions — typically a 30–60 second operation.

---

## Required AWS Permissions

The deploying IAM user/role needs:

- `lambda:*`
- `dynamodb:*`
- `s3:*`
- `states:*` (Step Functions)
- `apigateway:*`
- `iam:CreateRole`, `iam:PutRolePolicy`, `iam:PassRole`, `iam:GetRole`, `iam:ListRolePolicies`, `iam:GetRolePolicy`, `iam:DeleteRolePolicy`
- `logs:*`
- `scheduler:*` (if EventBridge schedule is enabled)
- `bedrock:InvokeModel` (granted to Lambda execution roles by Terraform — your deploying role needs `iam:PassRole` to attach it)

An admin role (as used above) covers all of these.

---

## Environment Variables

See [.env.example](.env.example) for the full reference.

Key variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `AWS_REGION` | `us-east-1` | AWS region |
| `BEDROCK_MODEL_ID` | `anthropic.claude-3-7-sonnet-20250219-v1:0` | Model for all agents |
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
- **Bedrock model availability** — The configured model must be enabled in Bedrock model access before deploying (see Step 2 in the deployment guide above). Claude 3.7 Sonnet is the default.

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
