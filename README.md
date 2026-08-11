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

## Run locally

### Prerequisites

- Python `3.11` or newer
- The MEMO Spring Boot backend running on `http://localhost:8089`
- A dedicated delegation secret configured in both services
- A Groq API key only when model-backed tenant answers are required

The delegation secret must be different from Spring's ordinary `JWT_SECRET`. FastAPI verifies the short-lived service token Spring creates for each run; the browser never receives this secret or token.

### 1. Create the environment

```bash
python3.11 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[dev]'
cp .env.example .env
```

On systems where `python3.11` is not the executable name, use any installed `python3` whose version is at least 3.11.

### 2. Configure `.env`

At minimum, replace the delegation-secret placeholder:

```dotenv
MEMO_BACKEND_BASE_URL=http://localhost:8089
MEMO_AGENT_TOKEN_SECRET=use-the-same-dedicated-value-as-spring
MEMO_GROQ_API_KEY=
MEMO_GROQ_MODEL=openai/gpt-oss-120b
```

Configure Spring with the same value through `MEMO_AGENT_TOKEN_SECRET`. Do not reuse `JWT_SECRET`. Set `MEMO_GROQ_API_KEY` only in the agent environment; it is never sent to Angular or stored in the MEMO repository. If the provider key is empty, deterministic read-only answers remain available for supported Workday, leave, ticket, and search questions.

Settings are loaded once at process startup. Restart the service after changing `.env`.

### 3. Start the services

Start Spring first from the main MEMO repository:

```bash
cd backend
JAVA_HOME=/opt/homebrew/opt/openjdk@21 SPRING_PROFILES_ACTIVE=dev ./mvnw spring-boot:run
```

Then start the agent from this repository:

```bash
source .venv/bin/activate
uvicorn app.main:app --host 127.0.0.1 --port 8010 --reload
```

For a production-style local process without reload:

```bash
.venv/bin/uvicorn app.main:app --host 0.0.0.0 --port 8010
```

Do not expose port `8010` to the browser in production. Angular talks only to Spring at `/api/agent`.

### 4. Verify startup

```bash
curl --fail http://localhost:8010/health
curl --fail http://localhost:8010/ready
curl --fail http://localhost:8089/actuator/health
```

`/health` confirms the FastAPI process is alive. `/ready` confirms required agent configuration is present. A full integration check must also sign in through Spring and submit one Ask MEMO request through the Angular command surface.

### Run tests

```bash
.venv/bin/pytest -q
```

The current suite covers routes, delegated identity, capability filtering, direct answers, tool rounds, bounded exhaustion, and streamed final responses.

### Continuous integration

GitHub Actions runs `.github/workflows/ci.yml` for pull requests to `main` and pushes to `main`. The job uses Python 3.12, installs the agent with its development dependencies, compiles `app/` and `tests/`, and runs the complete pytest suite. It has read-only repository permissions and does not deploy the service or receive provider/delegation secrets.

### Common startup problems

- `401` or `403` on a delegated tool call: confirm both services use the same `MEMO_AGENT_TOKEN_SECRET`, issuer, and audience, then restart them.
- `/ready` is unavailable: verify `.env` exists and the delegation secret is not blank.
- The browser cannot reach a service started by an automation sandbox: run Spring and FastAPI on the host network.
- Tenant Ask works without model output: set a valid `MEMO_GROQ_API_KEY` and restart FastAPI.
- Spring receives the stream but the UI appears buffered: keep the Spring-to-Uvicorn connection on HTTP/1.1 and preserve SSE proxy buffering headers.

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

## Streaming and failure contract

- The browser authenticates only with Spring. It never receives this service's delegated token and never calls `:8010` directly.
- Spring streams to Uvicorn over HTTP/1.1. Java `HttpClient` cleartext HTTP/2 upgrades are unsupported by Uvicorn and must remain disabled for this integration.
- Only an initial Spring `401` represents an expired browser session. Agent availability, delegated-token, provider, and transport failures are translated by Spring into the command surface's SSE `error` state rather than a browser `401`.
- Settings are loaded at process startup. Restart the service after changing `.env`, especially `MEMO_AGENT_TOKEN_SECRET` or `MEMO_GROQ_API_KEY`.
- When a coding agent starts the local stack for browser testing, Spring and this service must run on the host network. A sandbox-local listener may appear active while remaining unreachable from the browser.

Integration verification should cover:

1. `GET http://localhost:8010/ready` returns `200`.
2. A fresh tenant login through Spring returns `200`.
3. `POST /api/agent/ask/stream` through Spring returns `token`, `sources`, and `done` events.
4. Submitting from the Angular command surface stays on `/app` and does not produce browser console errors.

The current FastAPI route/orchestration suite contains `14` passing tests, including final-response streaming and bounded tool-loop coverage. The local Angular → Spring → FastAPI → Spring tool-call path has been verified with a grounded ticket-count answer.
