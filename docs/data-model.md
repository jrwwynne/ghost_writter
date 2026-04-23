# Data Model

## DynamoDB: `blog-machine-jobs-{env}`

Single-table design. All jobs stored with `pk = job_id`.

### Job Item Schema

| Attribute | Type | Description |
|-----------|------|-------------|
| `pk` | String | Partition key = job_id (UUID) |
| `job_id` | String | Job UUID |
| `status` | String | `pending \| running \| awaiting_approval \| approved \| rejected \| completed \| failed` |
| `current_stage` | String | Current workflow stage name |
| `topic` | String | Blog topic |
| `audience` | String | Target readership |
| `tone` | String | Writing tone |
| `target_word_count` | Number | Desired word count |
| `approval_state` | String | `not_required \| pending \| approved \| rejected` |
| `approval_token` | String | Step Functions WaitForTaskToken value (stored encrypted) |
| `reviewer_feedback` | String | Rejection reason from human reviewer |
| `step_functions_execution_arn` | String | ARN of the SFN execution |
| `stage_history` | List | Ordered list of StageRecord objects |
| `artifacts` | Map | S3 key for each artefact type |
| `error_message` | String | Error text if job failed |
| `error_stage` | String | Stage at which the error occurred |
| `prompt_versions` | Map | Prompt version used per agent |
| `created_at` | String | ISO-8601 UTC timestamp |
| `updated_at` | String | ISO-8601 UTC timestamp |

### StageRecord

```json
{
  "stage": "GenerateOutline",
  "status": "completed",
  "started_at": "2024-11-01T10:00:00Z",
  "completed_at": "2024-11-01T10:00:45Z",
  "error": null
}
```

### ArtifactLocations

```json
{
  "input_json": "jobs/{jobId}/input/input.json",
  "outline_json": "jobs/{jobId}/input/outline.json",
  "research_pack_json": "jobs/{jobId}/research/research-pack.json",
  "validation_report_json": "jobs/{jobId}/research/validation-report.json",
  "draft_v1_md": "jobs/{jobId}/drafts/draft-v1.md",
  "edited_draft_md": "jobs/{jobId}/drafts/edited-draft.md",
  "final_blog_md": "jobs/{jobId}/final/final-blog.md",
  "seo_metadata_json": "jobs/{jobId}/metadata/seo-metadata.json",
  "linkedin_post_md": "jobs/{jobId}/metadata/linkedin-post.md"
}
```

## S3 Key Layout

```
jobs/
  {jobId}/
    input/
      input.json           ← Job submission parameters
      outline.json         ← Topic Strategist output
    research/
      research-pack.json   ← Research Agent output
      validation-report.json ← Validation Agent output
    drafts/
      draft-v1.md          ← Writer Agent output
      edited-draft.md      ← Editor Agent output
    final/
      final-blog.md        ← Post-approval copy (final artefact)
    metadata/
      seo-metadata.json    ← Metadata Agent output
      linkedin-post.md     ← LinkedIn post text
```

## Artefact Schemas

### outline.json
```json
{
  "working_title": "string",
  "angle": "string",
  "audience_summary": "string",
  "keywords": ["string"],
  "sections": [
    {
      "heading": "string",
      "key_points": ["string"],
      "approximate_words": 300
    }
  ],
  "estimated_total_words": 1500,
  "prompt_version": "topic_strategist_v1"
}
```

### research-pack.json
```json
{
  "topic": "string",
  "claims": [
    {
      "claim_id": "claim_001",
      "claim_text": "string",
      "source_title": "string",
      "source_url": "string",
      "evidence_summary": "string",
      "confidence_score": 0.95,
      "ambiguity_notes": "string or null"
    }
  ],
  "total_sources": 6,
  "prompt_version": "research_agent_v1"
}
```

### validation-report.json
```json
{
  "overall_pass": true,
  "claim_validations": [
    {
      "claim_id": "claim_001",
      "claim_text": "string",
      "status": "supported",
      "rationale": "string",
      "suggested_fix": null
    }
  ],
  "quality_flags": [
    {
      "flag_type": "american_spelling",
      "description": "string",
      "severity": "warning"
    }
  ],
  "supported_count": 5,
  "weakly_supported_count": 1,
  "unsupported_count": 0,
  "outdated_count": 0,
  "prompt_version": "validation_agent_v1"
}
```

### seo-metadata.json
```json
{
  "title_primary": "string",
  "title_alternatives": ["string", "string", "string"],
  "meta_description": "string (≤160 chars)",
  "og_title": "string",
  "og_description": "string",
  "slug": "string",
  "keywords": ["string"],
  "excerpt": "string",
  "estimated_read_time_minutes": 7,
  "prompt_version": "metadata_agent_v1"
}
```
