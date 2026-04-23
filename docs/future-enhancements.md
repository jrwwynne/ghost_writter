# Future Enhancements

These features are documented but not implemented in the MVP.

## 1. Real Retrieval over Approved Sources

**Current state:** Mock provider returns curated AWS documentation records.

**Enhancement:**
- Implement `BraveSearchProvider` or `TavilyProvider` implementing `ResearchProvider`
- Gate retrieval to an allowlist of approved domains (aws.amazon.com, docs.aws.amazon.com, etc.)
- Rank results by recency and domain authority
- Set `RESEARCH_PROVIDER=brave` (or `tavily`) and provide API key via environment variable

**Effort:** Medium (1–2 days)

## 2. Bedrock Knowledge Bases

**Enhancement:**
- Create a Bedrock Knowledge Base indexed over AWS documentation and curated blog posts
- Implement `BedrockKBProvider` using the `retrieve` API
- Benefits: no external API dependency, data stays within AWS, automatic updates via sync

**Effort:** Medium (2–3 days)

## 3. Scheduled Topic Generation (EventBridge)

**Enhancement:**
- EventBridge Scheduler module is already scaffolded (`infra/modules/eventbridge/`)
- Connect schedule target to the API Lambda to submit a batch of topics
- Add a `topic_bank.json` or DynamoDB table of pending topics for the scheduler to draw from

**Effort:** Small (< 1 day)

## 4. Slack / Email Review Notifications

**Enhancement:**
- Add a notification step after `GenerateMetadata` (before `AwaitHumanApproval`)
- Options: SNS → Lambda → Slack webhook; or SES email with a link to the review page
- Include a summary: topic, word count, validation pass/fail status

**Effort:** Small (1 day)

## 5. Publishing to a CMS

**Enhancement:**
- Add a `PublishToCMS` state after `CompleteJob`
- Implement adapters for: Contentful, Sanity, Ghost CMS, or WordPress REST API
- Use Secrets Manager to store CMS API credentials

**Effort:** Medium (1–3 days depending on CMS)

## 6. Multi-User Authentication and Role-Based Approvals

**Enhancement:**
- Add Amazon Cognito for user authentication
- Assign roles: Editor (submit jobs), Reviewer (approve/reject), Admin (view all)
- Store reviewer identity in the job record at approval time

**Effort:** Large (3–5 days)

## 7. Richer Agent Tools

**Enhancement:**
- Equip the Research Agent with a real `web_search` Strands tool
- Add a `code_executor` tool to the Writer Agent for validating inline code snippets
- Add a `grammar_check` tool using LanguageTool API

**Effort:** Medium per tool (1–2 days each)

## 8. Model Evaluation and Prompt Regression Tests

**Enhancement:**
- Build a test harness that runs a fixed set of topics through the pipeline
- Score outputs against rubrics: word count accuracy, claim support rate, quality flag frequency
- Run regression tests on every prompt change in CI
- Store scores in DynamoDB for trend analysis

**Effort:** Large (5+ days)

## 9. Multi-Model Support

**Enhancement:**
- The `build_strands_agent` function already accepts any model ID via env vars
- Expose per-agent model selection in Terraform variables
- Add support for Meta Llama 3, Mistral, or Amazon Titan as alternatives
- A/B test models by routing a fraction of jobs to an alternate model

**Effort:** Small (< 1 day once model IDs are confirmed)

## 10. Job Retry / Revision Loop

**Enhancement:**
- On rejection, instead of permanently failing, store feedback and allow the job to re-enter
  the pipeline at `EditArticle` with reviewer feedback injected into the Editor Agent's context
- Add a `revision_count` field to the Job model; cap at 3 revisions

**Effort:** Medium (2 days)
