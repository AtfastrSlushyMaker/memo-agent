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

The read-only command/search release is implemented end to end. It includes:

- Spring-issued, short-lived delegated tokens tied to one agent run
- Capability-filtered tools with a second capability check in Spring
- Tenant-scoped context, Workday, leave, ticket, people, room, and federated search tools
- Deterministic fallback answers when no model key is configured
- Groq-compatible tool calling with bounded rounds and streamed final answers
- Prompt-injection-safe system rules, source identifiers, and Spring audit events
- Angular command palette integration through the trusted Spring proxy

Mutations, action confirmation, policy/document retrieval, and Typesense projections remain deliberately out of this read-only release.

## Local development

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
cp .env.example .env
uvicorn app.main:app --reload --port 8010
```

Set `MEMO_AGENT_TOKEN_SECRET` to the same dedicated delegation secret used by the Spring backend. Set `MEMO_GROQ_API_KEY` only in the agent service environment; it is never sent to Angular or stored in the MEMO repository. If the Groq key is empty, deterministic read-only answers remain available for Workday, leave, ticket, and search queries.

Run tests:

```bash
pytest
```

The service health endpoint is available at `http://localhost:8010/health` and readiness is available at `http://localhost:8010/ready`.

## Planned service shape

```text
app/
├── api/          HTTP endpoints and streaming responses
├── orchestration/Run lifecycle, context, model routing, and bounded tool loop
├── tools/        Narrow Spring-owned tool clients and schemas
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
- `POST /v1/agent/ask`
- `POST /v1/agent/ask/stream`

The browser does not call these routes directly. Angular calls Spring at `/api/agent`; Spring creates a run-scoped delegation and proxies the request to this service.
