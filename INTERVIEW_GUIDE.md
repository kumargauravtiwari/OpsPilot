# OpsPilot — Complete Interview and Implementation Guide

**Repository:** <https://github.com/kumargauravtiwari/OpsPilot>

This guide explains the complete OpsPilot project from problem statement to implementation, debugging, demonstration, and future improvements. Use it to understand the project deeply and speak confidently in interviews.

---

## 1. Project in One Minute

OpsPilot is a production-inspired AI support assistant that processes enterprise IT support tickets. It:

1. Creates and stores a support ticket.
2. Classifies the ticket and assigns a priority.
3. Retrieves relevant internal policy documents using RAG.
4. Generates a grounded recommendation with citations.
5. Computes retrieval confidence.
6. Requests human review for low-confidence retrieval.
7. Uses typed MCP tools for read and write operations.
8. Prevents ticket updates unless an authenticated, authorized approver explicitly approves an action.
9. Executes approved writes or leaves the ticket unchanged after rejection.
10. Exposes the system through FastAPI and a React dashboard.

The main engineering goal is not only to answer ticket questions, but to ensure that AI assistance is testable, auditable, grounded, and safe for enterprise operations.

## 2. Why This Project Was Built

Enterprise support teams receive repetitive and potentially sensitive requests involving accounts, networks, hardware, software, and security. A naive chatbot can invent answers or immediately modify tickets. OpsPilot was designed to demonstrate a safer approach:

- **Grounded answers:** recommendations must be supported by retrieved policy text.
- **Human control:** write operations require explicit approval.
- **Testability:** deterministic fixtures and a golden dataset validate behavior.
- **Modularity:** API, agent, RAG, MCP, approval, and backend storage are separated.
- **Portfolio quality:** CI, Docker, security tests, typing, linting, and documentation are included.

## 3. Technology Choices

| Technology | Purpose | Reason for Choosing It |
|---|---|---|
| Python 3.11 | Backend and AI runtime | Strong ecosystem for LangGraph, LangChain, ChromaDB, FastAPI, and testing |
| FastAPI | REST API | Automatic validation, OpenAPI documentation, asynchronous support, and clean typing |
| Pydantic | Schemas and validation | Prevents malformed ticket and workflow payloads |
| LangGraph | Agent state machine | Makes routing, pauses, resume behavior, and human approval explicit |
| LangChain | LLM/provider integrations | Provides a provider interface and OpenAI-compatible chat abstraction |
| MCP | Typed tool interface | Separates and describes read and write operations |
| ChromaDB | Vector database | Local, persistent, practical for an open-source RAG demonstration |
| Sentence Transformers | Embeddings | Generates semantic vectors without using an external embedding API |
| pytest | Testing | Mature unit, integration, and security test framework |
| Ruff | Formatting and linting | Fast and straightforward Python quality checks |
| mypy | Static typing | Detects type mismatches across the application |
| GitHub Actions | CI/CD | Runs automated quality gates on pushes and pull requests |
| Docker Compose | Deployment | Starts API, frontend, health checks, and persistent storage together |
| React, TypeScript, Vite | Frontend | Modern typed interface with fast local development and Docker builds |

## 4. High-Level Architecture

```mermaid
flowchart LR
    Browser[React Dashboard] --> API[FastAPI]
    API --> Agent[LangGraph Workflow]
    Agent --> State[Typed AgentState]
    Agent --> RAG[RAG Retriever]
    RAG --> Store[(ChromaDB)]
    RAG --> Documents[IT Policy Documents]
    Agent --> MCP[MCP Typed Tools]
    MCP --> Tickets[Mock Ticket Backend]
    Agent --> Approval[Human Approval Service]
    Approval -->|Approved| Tickets
    Approval -->|Rejected| Response[No-Write Response]
```

## 5. Repository Structure

```text
opspilot/
├── app/
│   ├── agent/         LangGraph state, nodes, prompts, graph, runtime
│   ├── api/           FastAPI schemas and routes
│   ├── mcp_server/    MCP schemas, tools, server entry point
│   ├── rag/           Loading, chunking, embeddings, retrieval, vector store
│   ├── services/      Ticket service, approval service, LLM provider
│   └── utils/         Exceptions and logging
├── documents/         Five sample enterprise IT policy documents
├── evaluations/       Golden dataset, metrics, configuration, report runner
├── frontend/          React TypeScript support dashboard
├── tests/             Unit, integration, and security tests
├── scripts/           Document ingestion and smoke scripts
├── .github/workflows/ GitHub Actions CI
├── Dockerfile         FastAPI container
├── docker-compose.yml API and frontend services
└── README.md          User-facing project documentation
```

## 6. Ticket Domain Model

The ticket service manages:

- Title
- Description
- Requester
- Ticket ID
- Status
- Category
- Priority
- Created and updated timestamps

Ticket categories:

- Access issues
- Network issues
- Hardware problems
- Software installation
- Security incidents
- General IT requests

Priorities:

- Low
- Medium
- High
- Critical

An in-memory mock ticket backend was intentionally used because external ticket vendors require credentials and vary significantly. It provides a realistic local interface that can later be replaced with Jira, ServiceNow, Zendesk, or another enterprise system.

## 7. LangGraph Workflow

The workflow is a typed state machine:

1. `ticket_ingestion`
2. `ticket_classification`
3. `knowledge_retrieval`
4. `retrieval_quality_check`
5. `resolution_generation`
6. `tool_selection`
7. `human_approval`
8. `action_execution`
9. `response_generation`

Conditional routing determines:

- Whether classification succeeded
- Whether retrieval confidence meets the threshold
- Whether a write action is required
- Whether approval was granted or rejected
- Whether to execute or return a response

The graph is interruptible before human approval. The in-memory checkpointer demonstrates resumable workflow behavior. For production replicas, it would be replaced by SQLite or PostgreSQL-backed checkpoint persistence.

## 8. RAG Pipeline

Document ingestion performs:

1. Reads Markdown, TXT, and PDF files.
2. Splits text into overlapping chunks.
3. Generates normalized embeddings.
4. Stores chunks and metadata in ChromaDB.
5. Searches by semantic similarity.
6. Converts Chroma distance into a confidence-style score.
7. Calculates average confidence for the retrieved set.
8. Routes low-confidence results to human review.

The policy documents are explicitly marked with source metadata. Cited recommendations reference the source filename. The system does not present generic LLM output as company policy.

## 9. MCP Tools

OpsPilot exposes a typed MCP-style tool layer:

### Read-only tools

- `search_tickets`
- `get_ticket_details`
- `search_knowledge_base`

### Write tool

- `update_ticket_status`

The write tool validates the ticket ID and status and requires an `ApprovalContext`. It is not enough to send `approved: true` in an ordinary API request. The approval endpoint uses an authorization token and required role before the workflow can resume with approval state.

## 10. Human Approval Design

This is the most important security boundary.

A write action is rejected if:

- No approval context exists.
- Approval was not granted.
- The approver has the wrong role.
- The request has no valid approval token.
- The ticket or status is invalid.

An approval context contains:

- Workflow thread ID
- Action ID
- Approver identity
- Role
- Approved/rejected state

The MCP write method calls `require_valid()` before updating the mock backend. The workflow graph also pauses before the action execution node.

This defense uses both workflow-level control and action-level enforcement.

## 11. FastAPI Backend

Primary endpoints:

- `POST /tickets`
- `POST /agent/process`
- `GET /tickets/{ticket_id}`
- `GET /agent/status/{thread_id}`
- `POST /agent/approve/{thread_id}`
- `POST /agent/reject/{thread_id}`
- `GET /health`

FastAPI handles validation and Swagger/OpenAPI generation. CORS allows the local React development and Docker origins.

## 12. React Frontend

The frontend is a support operations dashboard that demonstrates:

- Ticket intake
- Example scenarios
- Agent processing
- Category and priority
- Retrieval confidence
- Policy citations
- Approval and rejection
- Workflow state inspection
- Backend health status

A demo approval token is acceptable only for local demonstration. Production should use an identity provider and server-side session or OAuth/OIDC authorization.

## 13. Golden Dataset and Evaluation

The evaluation dataset contains 50 ticket test cases. Each case includes:

- Description
- Expected category
- Expected priority
- Expected policy document
- Expected tool
- Resolution characteristics
- Human approval requirement

Metrics include:

- Classification accuracy
- Tool-selection accuracy
- Retrieval Hit Rate@K
- Retrieval Precision@K
- Answer faithfulness
- Citation correctness
- Human approval enforcement

No scores are fabricated. The evaluation computes values from the deterministic classifier and expected results. Configuration thresholds are stored in `evaluations/config.yaml`.

## 14. Major Errors and Fixes

### 14.1 Parent directory unexpectedly contained a Git repository

The project directory was inside `C:\Users\HP\Desktop`, and Git discovered the parent repository. Committing from the project folder could have included unrelated desktop files.

**Fix:** initialized a separate Git repository inside the OpsPilot folder, staged only project files, and added a dedicated remote.

**Interview explanation:** workspaces can sit inside an existing repository. Always verify `git rev-parse --show-toplevel` before committing.

### 14.2 Initial LangGraph integration test lacked an execution flag

After interruption, the state did not contain `action_executed` because action execution had not occurred.

**Fix:** changed the test to use `state.get("action_executed", False)` and treat an absent flag as false.

**Interview explanation:** interrupted state should represent a paused workflow, not a successful write.

### 14.3 MCP tests used a real embedding model

The first test setup could require model downloads and slow CI execution.

**Fix:** replaced embeddings with a minimal typed retriever stub for MCP tests.

**Interview explanation:** unit tests should isolate tool behavior and avoid external model downloads.

### 14.4 Classification mismatches in the golden dataset

The first evaluation produced only 50% classification accuracy because generic wording was not included in deterministic rules.

**Fix:** added category and priority keywords, special precedence for security, VPN/network precedence, and low/high priority phrases.

**Interview explanation:** automated evaluation exposed real failures. The implementation was improved instead of changing scores manually.

### 14.5 Human approval metric was not 100%

The initial approval routing did not treat every write category consistently.

**Fix:** centralized write requirements and required approval for security, hardware, and software categories where automation could perform state changes.

**Interview explanation:** a write action must be encoded as a domain requirement rather than inferred by a client.

### 14.6 Strict mypy errors from ChromaDB and LangChain

Third-party libraries expose unions and runtime types that differ from static declarations.

**Fix:** used narrow casts, `Any` only at LangGraph third-party boundaries, `SecretStr` for API keys, and justified ignore comments for Chroma list signatures.

**Interview explanation:** static typing should remain useful without pretending third-party APIs expose perfect types.

### 14.7 FastAPI approval HTTP dependency style

Ruff raised a function-call-in-default warning for the HTTP dependency pattern.

**Fix:** configured the lint rule as an intentional exception because FastAPI dependency injection relies on that pattern.

**Interview explanation:** lint settings should reflect framework conventions, while substantive rules remain enabled.

### 14.8 React starter content was not the domain UI

The Vite scaffold contained demo logos and counters.

**Fix:** replaced it with a support operations dashboard and typed API client.

### 14.9 CORS blocked browser API calls

The React Vite server runs on a different origin from FastAPI.

**Fix:** added CORS middleware for local Vite and Docker frontend origins.

### 14.10 Docker frontend needed an API build-time URL

The React browser calls FastAPI from its own origin context, so production API location must be built into the frontend.

**Fix:** added `VITE_API_URL` as a Docker build argument and an nginx container for static assets.

## 15. How to Start Locally

### Backend

```powershell
cd C:\Users\HP\Desktop\opspilot
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python scripts/ingest_documents.py
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Open:

- Frontend API: <http://localhost:8000>
- Swagger: <http://localhost:8000/docs>
- Health: <http://localhost:8000/health>

### Frontend

Open a second terminal:

```powershell
cd C:\Users\HP\Desktop\opspilot\frontend
Copy-Item .env.example .env
npm install
npm run dev
```

Open <http://localhost:5173>.

### Docker

```powershell
cd C:\Users\HP\Desktop\opspilot
docker compose up --build
```

Open:

- Dashboard: <http://localhost:3000>
- API: <http://localhost:8000>
- Swagger: <http://localhost:8000/docs>

## 16. Complete Demonstration Script

### Step 1: Create a ticket

Use the phishing example in the React dashboard:

- Title: `Possible phishing compromise`
- Description: `A user entered credentials on a suspected phishing page.`
- Requester: `employee@example.com`

Expected result:

- Ticket ID is created.
- Initial status is `new`.

### Step 2: Process the ticket

Click **Process with agent**.

Expected result:

- Category: `Security incidents`
- Priority: `Critical`
- Policy: `security_policy.md`
- Confidence is displayed.
- A cited recommendation is generated.
- Human approval is required.

### Step 3: Demonstrate approval control

Enter:

- Token: `change-me-for-local-use`
- Role: `support_approver`

Approve or reject.

Approval executes the validated write and rejection performs no write.

### Step 4: Refresh workflow state

The status panel shows the workflow state and action execution result.

## 17. Testing and Bug-Finding Strategy

### Run Python tests

```powershell
pytest -q
mypy app
ruff check app tests evaluations scripts
ruff format --check app tests evaluations scripts
```

### Run evaluation

```powershell
python -m evaluations.run_evaluation
```

### Run frontend checks

```powershell
cd frontend
npm run lint
npm run build
```

### API smoke test

```powershell
curl http://localhost:8000/health
```

## 18. Test Categories

### Unit tests

- Ticket validation
- Search and status updates
- MCP approval enforcement
- Chunking
- Confidence and approval contexts

### Integration tests

- Complete workflow routing
- FastAPI ticket and agent endpoints
- Approval and rejection resume behavior

### Security tests

- Missing approval authentication
- Wrong approver role
- Invalid ticket input
- Unauthorized write attempts

## 19. CI/CD Pipeline

GitHub Actions performs:

1. Checkout
2. Python setup
3. Node setup
4. Dependency installation
5. Ruff lint and formatting
6. mypy
7. pytest
8. Frontend lint
9. Frontend build
10. Golden-dataset evaluation
11. Evaluation report artifact upload

The evaluation exits unsuccessfully if configured thresholds are not met.

## 20. Limitations

- Ticket storage is in-memory and reset when the process restarts.
- Workflow checkpointing is memory-backed for demonstration.
- Authentication uses a demo token instead of enterprise identity federation.
- The classifier is deterministic and keyword-assisted rather than a fully trained model.
- RAG confidence is a similarity-based estimate, not a calibrated probability.
- MCP server tools are integrated through typed local classes in addition to the stdio entry point.
- The frontend approval token should not be deployed as a production secret.

## 21. Future Improvements

- Replace mock tickets with Jira or ServiceNow integration.
- Add PostgreSQL or Redis checkpoint persistence.
- Add OAuth2/OIDC and role management.
- Add per-tenant vector stores and policy access control.
- Add LLM-based classification behind deterministic validation.
- Add streaming responses and workflow progress events.
- Add audit-log storage for every approval decision.
- Add prompt injection and untrusted-document tests.
- Add recall/precision metrics from real vector search fixtures.
- Add React state and API integration tests.
- Add Kubernetes deployment and secret management.

## 22. Interview Questions and Strong Answers

### What problem does OpsPilot solve?

It provides structured, grounded enterprise ticket triage without allowing AI to perform unapproved writes. It combines classification, RAG, workflow control, MCP tools, human approval, and evaluation.

### Why LangGraph instead of a simple chain?

LangGraph explicitly models states and conditional transitions. It supports interruption and resume, which is required for human approval. A linear chain would make approval, rejection, and retry behavior harder to enforce and test.

### Why use RAG?

RAG grounds recommendations in retrieved policy passages. It limits unsupported answers and provides citations. It is also easier to update than retraining a model when policy documents change.

### How do you prevent unsupported recommendations?

Retrieval quality is measured by a confidence estimate. Below-threshold or missing retrieval routes to human review. Resolution generation includes citation boundaries and does not invent company policy.

### How does approval work?

The graph pauses before action execution. The approval endpoint requires a Bearer token and support approver role. It resumes the graph with an explicit approved or rejected state. The MCP write method separately validates the approval context before updating tickets.

### Why not trust a client approval flag?

A client field could be forged or generated accidentally. Authorization must come from server-side credentials and role checks, and the write operation must independently enforce that approval context.

### How is the system tested?

It uses unit tests for domain logic, integration tests for workflows and APIs, security tests for authorization bypass attempts, and a 50-case golden dataset for quality metrics.

### What happens if retrieval fails?

The graph routes to human review. It does not execute unsupported recommendations or write actions solely from weak retrieval.

### What happens if classification fails?

The workflow requests additional information instead of making unsupported category decisions.

### How would you replace the mock ticket backend?

Create an implementation of the ticket repository interface against Jira or ServiceNow, keep Pydantic schemas unchanged, and isolate vendor-specific authentication in the service layer.

### How would you scale it?

Move checkpointing to PostgreSQL or Redis, store tickets externally, persist ChromaDB by volume or managed service, run API replicas behind a load balancer, and use authenticated distributed workflow state.

### How would you add a real LLM without changing everything?

Use the existing `LLMProvider` abstraction. Add a provider implementation that returns chat responses and keep workflow routing, schemas, approval, and RAG interfaces unchanged.

### What was the hardest security concern?

Preventing all write operations, even if the workflow state or API was bypassed, without relying only on client input. The fix was a two-level approval design.

### What would you improve first in production?

Replace the mock ticket store and memory-backed checkpointing, add an enterprise identity provider, add immutable audit logging, and calibrate retrieval confidence using real evaluation data.

## 23. How to Explain Your Contribution in an Interview

Use this structure:

1. “I identified the problem: enterprise ticket assistants must be grounded and cannot perform writes autonomously.”
2. “I separated ingestion, classification, retrieval, resolution, tool selection, approval, execution, and response generation.”
3. “I used LangGraph for explicit routing and checkpointed human approval.”
4. “I used ChromaDB and Sentence Transformers for policy RAG.”
5. “I exposed typed MCP tools and isolated write operations behind server-side approval.”
6. “I added FastAPI and React for API and human-visible workflows.”
7. “I built unit, integration, security, and golden-dataset tests.”
8. “I added CI, Docker, and documentation.”

Example final answer:

> “I built OpsPilot as a safety-oriented agentic support system, not just a chatbot. The workflow classifies the ticket, retrieves internal documents, calculates retrieval confidence, and generates cited recommendations. If the retrieval is weak or a write is proposed, it pauses for authenticated human approval. I separated read-only and write tools, made the write action independently enforce approval, and added LangGraph checkpoints, FastAPI, React, ChromaDB, and evaluation gates. I also added a 50-case golden dataset and CI so quality changes are measured rather than assumed.”

## 24. Git and Project Reuse Commands

Check repository:

```powershell
git status
git remote -v
git log --oneline -5
```

Create a branch for a change:

```powershell
git switch -c feature/my-change
```

Run validation:

```powershell
pytest -q
mypy app
ruff check .
npm run lint --prefix frontend
npm run build --prefix frontend
python -m evaluations.run_evaluation
```

Commit and push:

```powershell
git add -A
git commit -m "fix: describe the change"
git push origin feature/my-change
```

## 25. Bug-Fixing Method

Use this repeatable process:

1. Reproduce the bug.
2. Read the exact traceback or failing assertion.
3. Identify the smallest affected module.
4. Write or update a test that fails first.
5. Make the smallest code change.
6. Run the focused test.
7. Run lint and type checking.
8. Run the complete suite.
9. Run the golden evaluation.
10. Verify Docker and frontend behavior.
11. Commit only after all relevant checks pass.

Example bug: `/agent/approve` allows an unauthorized action.

- Add a security test for missing token and wrong role.
- Inspect the approval route and `require_approval_principal`.
- Enforce both HTTP authorization and `ApprovalContext.require_valid()`.
- Add an MCP write test.
- Rerun security and integration suites.

## 26. Final Architecture Summary

OpsPilot combines:

- Typed domain models
- LangGraph agent orchestration
- RAG over policy documents
- ChromaDB vector retrieval
- MCP tool separation
- Defensive human approval
- Mock ticket management
- FastAPI REST API
- React operations dashboard
- Golden-dataset evaluation
- Unit, integration, and security tests
- CI quality gates
- Docker Compose deployment

The central design principle is: **the system should be useful for support teams without allowing unsupported or unauthorized write operations**.
