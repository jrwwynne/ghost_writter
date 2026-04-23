# Prompt Versioning

## Approach

Prompts are stored as plain text files under `backend/prompts/`.
Each file is named `{agent}_{version}.txt`, e.g. `topic_strategist_v1.txt`.

Version identifiers follow the pattern `v{N}` (v1, v2, …).
Each agent class hard-codes which prompt file it loads:

```python
_PROMPT_FILE = "topic_strategist_v1.txt"
```

The prompt version used for each job is recorded in DynamoDB:

```json
{
  "prompt_versions": {
    "topic_strategist": "topic_strategist_v1",
    "research_agent": "research_agent_v1",
    ...
  }
}
```

This provides a full audit trail: given a job's DynamoDB record, you can
reconstruct exactly which prompt was in use when each artefact was generated.

## Evolving a Prompt

1. Copy the existing prompt file: `cp topic_strategist_v1.txt topic_strategist_v2.txt`
2. Edit `topic_strategist_v2.txt`
3. Update `_PROMPT_FILE = "topic_strategist_v2.txt"` in the agent class
4. Update the `prompt_version` field in the output schema (e.g. `"prompt_version": "topic_strategist_v2"`)
5. Commit both files — the old version is preserved for reproducibility

## A/B Testing

To run two prompt versions in parallel:

1. Deploy both versions with different Lambda function configurations (via env vars or separate functions)
2. Route traffic using a feature flag or weighted alias
3. Compare output quality metrics across job records

## Rollback

If a new prompt version produces worse outputs:
1. Revert the `_PROMPT_FILE` constant in the agent
2. Redeploy the Lambda
3. No data migration required — old jobs retain their original prompt_version record

## Prompt Structure Convention

Each prompt file follows this structure:

```
## Role
{who the agent is}

## Objective
{what this invocation should produce}

## Input
{what fields will be passed}

## Allowed Behaviour
{what the agent may and may not do}

## Style Requirements
{formatting and language rules}

## Expected Output Format
{schema — JSON or raw text}
```

This structure ensures:
- Role clarity for the model
- Explicit output contracts (reduces parsing errors)
- Auditable style rules (British English, citation behaviour, etc.)
