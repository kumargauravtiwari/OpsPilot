# OpsPilot

OpsPilot is a production-inspired, tested agentic assistant for enterprise support tickets. It combines LangGraph orchestration, MCP-style typed tools, RAG over internal policies, FastAPI, ChromaDB, human approval, deterministic evaluation, CI, and Docker.

## Problem statement

Support teams need consistent classification, grounded policy recommendations, controlled automation, and explainable audit trails. OpsPilot reduces repetitive triage while preventing unsupported or unapproved ticket writes.

## Architecture

```mermaid
flowchart LR
    Client[Support client] --> API[FastAPI]
    API --> State[Typed AgentState]
    State --> Graph[LangGraph workflow]
    Graph --> Retrieve[RAG retrieval]
    Retrieve --> Chroma[(ChromaDB)]
    Graph --> MCP[MCP typed tools]
    Graph --> Approval[Authorized human approval]
    MCP --> Tickets[Mock ticket backend]
    Approval -->|approved| Tickets
    Approval -->|rejected| Response[Final response]
```

```mermaid
sequenceDiagram
    participant User
    participant API
    participant Agent
    participant RAG
    participant Approver
    participant TicketStore

    User->>API: POST /tickets
    API->>TicketStore: Create ticket
    User->>API: POST /agent/process
    API->>Agent: Start checkpointed workflow
    Agent->>RAG: Retrieve policy passages
    RAG-->>Agent: Citations and confidence
    Agent-->>API: Resolution or approval pause
    API-->>Approver: Pending write action
    Approver->>API: Bearer token + approver role
    alt Approved
        API->>Agent: Resume approved state
        Agent->>TicketStore: Execute validated write
    else Rejected
        API->>Agent: Resume rejected state
        Agent-->>User: No write executed
    end
```

## Technology stack

- Python 3.11+
- React 19, TypeScript, and Vite
- LangGraph, LangChain
- FastAPI and Pydantic
- ChromaDB and Sentence Transformers
- MCP server and typed tool schemas
- pytest, Ruff, mypy
- GitHub Actions
- Docker and Docker Compose

## LangGraph workflow

The workflow is implemented in `app/agent/`:

1. `ticket_ingestion`
2. `ticket_classification`
3. `knowledge_retrieval`
4. `retrieval_quality_check`
5. `resolution_generation`
6. `tool_selection`
7. `human_approval`
8. `action_execution`
9. `response_generation`

Short descriptions route to additional-information responses. Low retrieval confidence routes to human review. Write actions interrupt the graph before execution and resume only after authenticated approval.

## RAG pipeline

The sample documents cover:

- Password and account access
- Network troubleshooting
- Hardware replacement
- Software installation
- Security incident response

Markdown, TXT, and PDF files are supported. Documents are chunked, embedded with Sentence Transformers, persisted in ChromaDB, and retrieved with configurable confidence thresholds.

## MCP tools

- `search_tickets`: keyword, ticket-ID, and category search
- `get_ticket_details`: retrieve one ticket
- `search_knowledge_base`: retrieve policy passages and metadata
- `update_ticket_status`: validated write operation, blocked without approval context

The write tool is intentionally separated from read-only tools and rejects absent, rejected, or unauthorized approval contexts.

## Human approval security

Write operations require:

- A persisted workflow thread
- A pending action
- An authenticated Bearer token
- The configured support approver role
- An explicit approve or reject operation

A client cannot bypass this mechanism with a request field. `/agent/reject` and `/agent/approve` require `X-Approval-Role: support_approver` and the configured approval token.

## Environment configuration

Copy `.env.example` to `.env` and configure secrets locally:

```powershell
Copy-Item .env.example .env
```

Important values:

- `LLM_PROVIDER`: `mock`, `openai`, or `local`
- `OPENAI_API_KEY`, `OPENAI_BASE_URL`, `OPENAI_MODEL`
- `LOCAL_LLM_BASE_URL`, `LOCAL_LLM_MODEL`
- `RETRIEVAL_CONFIDENCE_THRESHOLD`
- `APPROVAL_TOKEN`
- `APPROVAL_REQUIRED_ROLE`

## Installation

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Ingest policies:

```powershell
python scripts/ingest_documents.py
```

Start the API:

```powershell
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open Swagger at `http://localhost:8000/docs`.

Start the React frontend in a second terminal:

```powershell
cd frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Open the demo dashboard at `http://localhost:5173`.

## Frontend workflow

The dashboard supports ticket creation, agent processing, workflow status inspection,
classification and confidence display, policy citations, and protected approval/rejection.

## API examples

Create a ticket:

```powershell
curl -X POST http://localhost:8000/tickets -H "Content-Type: application/json" -d '{"title":"Phishing page compromise","description":"A user entered credentials on a suspected phishing page.","requester":"employee@example.com"}'
```

Process the ticket:

```powershell
curl -X POST http://localhost:8000/agent/process -H "Content-Type: application/json" -d '{"ticket_id":"OPS-1001"}'
```

Approve a pending write:

```powershell
curl -X POST http://localhost:8000/agent/approve/<thread_id> -H "Authorization: Bearer change-me-for-local-use" -H "X-Approval-Role: support_approver"
```

Reject a pending write:

```powershell
curl -X POST http://localhost:8000/agent/reject/<thread_id> -H "Authorization: Bearer change-me-for-local-use" -H "X-Approval-Role: support_approver"
```

## Demonstration scenario

1. Submit a phishing compromise ticket.
2. Classification identifies `Security incidents` and `Critical` priority.
3. RAG retrieves `security_policy.md` and provides citations.
4. Resolution recommends incident reporting and policy-bound containment guidance.
5. Tool selection identifies a write action.
6. The graph pauses before updating ticket status.
7. An approver with the required role approves or rejects.
8. Only approval resumes the action execution node; rejection returns a no-write response.

## Evaluation

The golden dataset contains 50 ticket cases in `evaluations/dataset.json`. Metrics include:

- Classification accuracy
- Tool-selection accuracy
- Retrieval Hit Rate@K
- Retrieval Precision@K
- Answer faithfulness
- Citation correctness
- Human approval enforcement rate

Run locally:

```powershell
python -m evaluations.run_evaluation
```

The JSON report is written to `evaluation_report.json`. Thresholds are configurable in `evaluations/config.yaml`.

## Testing

```powershell
pytest -q
mypy app
ruff check .
python -m evaluations.run_evaluation
```

## Docker

```powershell
docker compose up --build
```

The API listens on `http://localhost:8000` and the React dashboard on `http://localhost:3000`. Persistent Chroma/checkpoint data is stored in the `opspilot-data` volume.

## CI/CD

GitHub Actions runs formatting/lint checks, mypy, pytest, the golden evaluation, and uploads the evaluation report. The pipeline fails if configured thresholds are not met.

## Limitations and future improvements

- The ticket backend is an in-memory mock; it should be replaced by an enterprise ticketing client.
- The in-memory workflow registry and checkpoint saver should be replaced by a durable SQLite/Postgres-backed store for multiple replicas.
- Embedding/model startup may require network access or a prebuilt image cache.
- Production authentication should integrate an identity provider rather than a static local approval token.
- The MCP stdio server and FastAPI workflow should share one service registry in a deployment with independent processes.

## Interview preparation guide

A complete interview and implementation guide is included:

- Download: [`OpsPilot_Interview_Guide.pdf`](OpsPilot_Interview_Guide.pdf)
- Editable source: [`INTERVIEW_GUIDE.md`](INTERVIEW_GUIDE.md)

The PDF explains the architecture, implementation decisions, debugging history, testing strategy, startup commands, demonstration flow, future improvements, and likely interview answers.

Regenerate the PDF after editing the Markdown guide:

```powershell
python scripts/generate_interview_pdf.py
```
