# Workflow

## Step Functions State Machine

```mermaid
stateDiagram-v2
    [*] --> CreateJobContext
    CreateJobContext --> GenerateOutline : success
    CreateJobContext --> MarkJobFailed : error

    GenerateOutline --> ResearchSources : success
    GenerateOutline --> MarkJobFailed : error

    ResearchSources --> DraftArticle : success
    ResearchSources --> MarkJobFailed : error

    DraftArticle --> ValidateClaims : success
    DraftArticle --> MarkJobFailed : error

    ValidateClaims --> EditArticle : success
    ValidateClaims --> MarkJobFailed : error

    EditArticle --> GenerateMetadata : success
    EditArticle --> MarkJobFailed : error

    GenerateMetadata --> AwaitHumanApproval : success
    GenerateMetadata --> MarkJobFailed : error

    AwaitHumanApproval --> FinaliseOutputs : approved (SendTaskSuccess)
    AwaitHumanApproval --> MarkJobFailed : rejected (SendTaskFailure) or timeout

    FinaliseOutputs --> CompleteJob : success
    FinaliseOutputs --> MarkJobFailed : error

    CompleteJob --> [*]
    MarkJobFailed --> [*]
```

## Stage Details

### 1. CreateJobContext
- **Lambda:** `create_job_context.handler`
- **Purpose:** Confirms the job record exists in DynamoDB; writes a canonical input JSON to S3
- **Input:** jobId, topic, audience, tone, targetWordCount
- **Output:** inputKey (S3 key)
- **Retry:** 3 attempts, exponential backoff

### 2. GenerateOutline
- **Lambda:** `generate_outline.handler`
- **Agent:** Topic Strategist (Strands)
- **Purpose:** Produces a structured outline with headings, key points, and word budgets
- **Output:** outline.json to `jobs/{jobId}/input/`
- **Retry:** 3 attempts

### 3. ResearchSources
- **Lambda:** `research_sources.handler`
- **Agent:** Research Agent (Strands) + ResearchProvider
- **Purpose:** Retrieves source records via the configured provider and synthesises into a research pack
- **Output:** research-pack.json to `jobs/{jobId}/research/`
- **Retry:** 3 attempts

### 4. DraftArticle
- **Lambda:** `draft_article.handler`
- **Agent:** Writer Agent (Strands)
- **Purpose:** Writes the full Markdown draft from outline and research pack
- **Output:** draft-v1.md to `jobs/{jobId}/drafts/`
- **Timeout:** 600s (writing a long article takes time)

### 5. ValidateClaims
- **Lambda:** `validate_claims.handler`
- **Agent:** Validation Agent (Strands) + quality_checker
- **Purpose:** Cross-references draft claims against research pack; runs automated quality checks
- **Output:** validation-report.json to `jobs/{jobId}/research/`

### 6. EditArticle
- **Lambda:** `edit_article.handler`
- **Agent:** Editor Agent (Strands)
- **Purpose:** Resolves validation findings; improves structure, clarity, and consistency
- **Output:** edited-draft.md to `jobs/{jobId}/drafts/`

### 7. GenerateMetadata
- **Lambda:** `generate_metadata.handler`
- **Agent:** Metadata Agent (Strands)
- **Purpose:** Produces SEO metadata (title, meta description, slug, keywords) and LinkedIn post
- **Output:** seo-metadata.json + linkedin-post.md to `jobs/{jobId}/metadata/`

### 8. AwaitHumanApproval (WaitForTaskToken)
- **Resource:** `arn:aws:states:::lambda:invoke.waitForTaskToken`
- **Purpose:** Stores task token in DynamoDB, pauses execution for human review
- **Timeout:** 24 hours (HeartbeatSeconds)
- **Resume via:** `POST /jobs/{jobId}/approve` → SendTaskSuccess
- **Reject via:** `POST /jobs/{jobId}/reject` → SendTaskFailure (error: ReviewRejected)

### 9. FinaliseOutputs
- **Lambda:** `finalise_outputs.handler`
- **Purpose:** Copies edited-draft.md to `jobs/{jobId}/final/final-blog.md`
- **Output:** final-blog.md to `jobs/{jobId}/final/`

### 10. CompleteJob
- **Lambda:** `complete_job.handler`
- **Purpose:** Sets job status to `completed` in DynamoDB

### MarkJobFailed (Catch-all)
- **Lambda:** `mark_job_failed.handler`
- **Purpose:** Sets job status to `failed` or `rejected`; records error message and reviewer feedback
- **Called from:** Every stage's Catch block

## Human Approval Flow

```
                 ┌─────────────────────────────────────────┐
                 │          Step Functions                   │
                 │                                           │
  EditArticle ──►│  AwaitHumanApproval (WaitForTaskToken)   │◄── paused
                 │         ↓ (stores token in DDB)           │
                 └─────────────────────────────────────────┘
                           ↑
                           │  POST /jobs/{id}/approve or /reject
                           │
                 ┌─────────────────────────────────────────┐
                 │         API (FastAPI + Lambda)            │
                 │                                           │
                 │  1. Reads task token from DynamoDB        │
                 │  2. Calls SendTaskSuccess / Failure       │
                 │  3. Updates job.approval_state in DDB     │
                 └─────────────────────────────────────────┘
```
