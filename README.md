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

The repository now contains the first trust-boundary slice: liveness/readiness checks, a Spring-issued delegated-token contract, a protected identity endpoint, and a capability-filtered read-only tool catalog. Business tools, search, and model providers will build on this contract.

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

MEMO's main application remains the source of truth for business behavior. See the [main MEMO repository](https://github.com/AtfastrSlushyMaker/memo) for the Spring Boot application, Angular frontend, and product documentation.

## Service contract

Protected routes require a short-lived Spring-issued JWT with:

- `kind`: `memo-agent-delegation`
- `user_id` and `organization_id`
- `role`
- `run_id` and `jti`
- `capabilities`
- standard `iss`, `aud`, `iat`, and `exp` claims

The agent uses capabilities to select tools, but capabilities are not a replacement for Spring authorization. Every future tool call must be reauthorized by MEMO against current tenant and relationship state.

Current protected endpoints:

- `GET /v1/agent/identity`
- `GET /v1/agent/tools`
