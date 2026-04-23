# Architecture

## Mermaid Architecture Diagram

```mermaid
graph TB
    subgraph Frontend["Frontend (React + Vite)"]
        UI[/"Browser UI"/]
    end

    subgraph API["API Layer"]
        APIGW["Amazon API Gateway\n(HTTP API)"]
        APIλ["Lambda: api_handler\n(FastAPI + Mangum)"]
    end

    subgraph Orchestration["Orchestration"]
        SFN["AWS Step Functions\n(Standard Workflow)"]
    end

    subgraph Stages["Workflow Stages (Lambda)"]
        L1["CreateJobContext"]
        L2["GenerateOutline"]
        L3["ResearchSources"]
        L4["DraftArticle"]
        L5["ValidateClaims"]
        L6["EditArticle"]
        L7["GenerateMetadata"]
        L8["AwaitApproval\n(WaitForTaskToken)"]
        L9["FinaliseOutputs"]
        L10["CompleteJob"]
        L11["MarkJobFailed"]
    end

    subgraph AI["AI Layer (Amazon Bedrock)"]
        B1["Topic Strategist Agent\n(Strands)"]
        B2["Research Agent\n(Strands)"]
        B3["Validation Agent\n(Strands)"]
        B4["Writer Agent\n(Strands)"]
        B5["Editor Agent\n(Strands)"]
        B6["Metadata Agent\n(Strands)"]
    end

    subgraph Storage["Persistence"]
        DDB["Amazon DynamoDB\n(job state)"]
        S3["Amazon S3\n(artefacts)"]
    end

    subgraph Optional["Optional"]
        EB["Amazon EventBridge\n(scheduled runs)"]
        CW["Amazon CloudWatch\n(logs + metrics)"]
    end

    UI -->|REST| APIGW
    APIGW --> APIλ
    APIλ -->|StartExecution| SFN
    APIλ -->|Read/Write| DDB
    APIλ -->|Presign URLs| S3

    SFN --> L1 --> L2 --> L3 --> L4 --> L5 --> L6 --> L7 --> L8
    L8 -->|approved| L9 --> L10
    L8 -->|rejected| L11
    SFN -->|any error| L11

    L2 --> B1
    L3 --> B2
    L4 --> B4
    L5 --> B3
    L6 --> B5
    L7 --> B6

    L1 & L2 & L3 & L4 & L5 & L6 & L7 & L8 & L9 & L10 -->|Read/Write| DDB
    L2 & L3 & L4 & L5 & L6 & L7 & L9 -->|Store artefacts| S3

    APIλ -->|SendTaskSuccess/Failure| SFN

    EB -->|Scheduled trigger| APIλ
    SFN & L1 & L2 & L3 & L4 & L5 & L6 & L7 -->|Logs| CW
```

## Component Responsibilities

| Component | Responsibility |
|-----------|---------------|
| API Gateway | TLS termination, routing, CORS, throttling |
| API Lambda (FastAPI) | REST handler, request validation, job orchestration |
| Step Functions | Stage progression, retries, branching, approval pause |
| Stage Lambdas | Single-responsibility handlers per workflow stage |
| Strands Agents | Model-driven AI reasoning with typed I/O contracts |
| Amazon Bedrock | Foundation model inference (Claude 3.5 Sonnet default) |
| DynamoDB | Job metadata, stage status, approval tokens, artefact keys |
| S3 | All artefact storage with versioning and lifecycle rules |
| CloudWatch | Structured logs, Lambda metrics, Step Functions execution traces |
| EventBridge | Optional scheduled job submission |

## Key Design Decisions

### Why Step Functions Standard (not Express)?
Standard Workflow supports executions lasting up to 1 year, necessary for human approval that might sit pending for a full working day or longer. Express Workflows cap at 5 minutes.

### Why a single API Lambda with FastAPI?
FastAPI + Mangum gives a familiar local development experience (uvicorn) with minimal adaptation for Lambda. For high-throughput production traffic, consider splitting into function-per-endpoint.

### Why Strands Agents over raw Bedrock calls?
Strands provides a consistent agentic loop, tool execution, and model abstraction. Each agent has a clean typed contract. Swapping models requires only an environment variable change, not code changes.

### Why mock research provider?
Unrestricted web browsing in an automated pipeline introduces risks (hallucinated URLs, licensing issues, rate limits). The mock provider enables full end-to-end testing without external dependencies. A real provider is a single interface implementation away.
