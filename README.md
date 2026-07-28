# MEMO Agent

MEMO Agent is the separate FastAPI service for intelligent command, search, and assistant orchestration.

It is intentionally not a second MEMO business backend.

## Boundary

The Spring Boot application remains the authority for:

- Authentication and tenant identity
- Authorization and feature ownership
- Business validation
- PostgreSQL access and transactions
- Audit events
- Notifications and domain mutations

MEMO Agent will own:

- Conversation and run orchestration
- Model-provider integration
- Tool selection
- Prompt and context construction
- Streaming assistant responses
- Guardrails and evaluation

The agent service must never connect directly to MEMO's database or decide whether a user may access a record. Every tool invocation must be narrow, authenticated, tenant-scoped, and reauthorized by the Spring backend.

## Current status

The repository currently contains the runnable service foundation and an operational health endpoint. Business tools, search, model providers, and delegated service authentication will be added only after their contracts are defined against the existing MEMO codebase.

## Local development

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
cp .env.example .env
uvicorn app.main:app --reload --port 8090
```

Run tests:

```bash
pytest
```

The service health endpoint is available at `http://localhost:8090/health`.

## Planned service shape

```text
app/
├── api/          HTTP endpoints and streaming responses
├── orchestration/Run lifecycle, context, and model routing
├── providers/    Groq and future model-provider adapters
├── tools/        Narrow Spring-owned tool clients
├── security/     Delegated service-token validation
├── guardrails/   Prompt-injection and data-minimization policies
└── evaluation/   Scenario and contract evaluation
```

## Related project

MEMO's main application remains the source of truth for business behavior. The main repository will link to this service once the GitHub repository is published.
