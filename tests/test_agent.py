import asyncio
from types import SimpleNamespace
from typing import Any, AsyncIterator
from uuid import uuid4

from fastapi.testclient import TestClient

from app.api import routes
from app.config import Settings
from app.main import app
from app.orchestration import agent as agent_module
from app.orchestration.agent import AgentOrchestrator
from app.security.delegated_token import AgentPrincipal

from test_security import configure_test_settings, delegated_token


client = TestClient(app)


class FakeOrchestrator:
    def __init__(self, _settings: Any) -> None:
        pass

    async def answer(self, _principal: Any, _token: str, message: str, run_id: str) -> tuple[str, list[dict[str, Any]]]:
        return f"Echo: {message}", [{"type": "PERSON", "id": 42, "title": "Ada Lovelace", "url": "/app/people/42"}]

    async def stream(self, _principal: Any, _token: str, message: str, _run_id: str) -> AsyncIterator[tuple[str, Any]]:
        yield "token", f"Stream: {message}"
        yield "sources", []


class FakeModelMessage:
    def __init__(self, content: str | None, tool_calls: list[Any] | None = None) -> None:
        self.content = content
        self.tool_calls = tool_calls or []

    def model_dump(self, exclude_none: bool = True) -> dict[str, Any]:
        payload: dict[str, Any] = {"role": "assistant"}
        if self.content is not None or not exclude_none:
            payload["content"] = self.content
        if self.tool_calls:
            payload["tool_calls"] = [
                {
                    "id": tool_call.id,
                    "type": "function",
                    "function": {
                        "name": tool_call.function.name,
                        "arguments": tool_call.function.arguments,
                    },
                }
                for tool_call in self.tool_calls
            ]
        return payload


class FakeCompletions:
    def __init__(self, probe_messages: list[FakeModelMessage], final_chunks: list[str]) -> None:
        self._probe_messages = list(probe_messages)
        self._final_chunks = final_chunks
        self.requests: list[dict[str, Any]] = []

    async def create(self, **kwargs: Any) -> Any:
        self.requests.append(kwargs)
        if kwargs.get("stream"):
            return self._stream_chunks()
        message = self._probe_messages.pop(0)
        return SimpleNamespace(choices=[SimpleNamespace(message=message)])

    async def _stream_chunks(self) -> AsyncIterator[Any]:
        for content in self._final_chunks:
            yield SimpleNamespace(
                choices=[SimpleNamespace(delta=SimpleNamespace(content=content))]
            )


class FakeSpringToolClient:
    latest: "FakeSpringToolClient | None" = None

    def __init__(self, _settings: Settings, _token: str, _principal: AgentPrincipal) -> None:
        self.ticket_reads = 0
        FakeSpringToolClient.latest = self

    async def get_tickets(self) -> dict[str, Any]:
        self.ticket_reads += 1
        return {"openCount": 2, "assignedCount": 1, "slaBreachedCount": 0}


def principal(*capabilities: str) -> AgentPrincipal:
    return AgentPrincipal(
        user_id=42,
        organization_id=7,
        role="EMPLOYEE",
        scope="tenant",
        run_id=uuid4(),
        token_id="token-1",
        capabilities=frozenset(capabilities),
    )


def ticket_tool_call(index: int) -> Any:
    return SimpleNamespace(
        id=f"call-{index}",
        function=SimpleNamespace(name="memo.get_my_tickets", arguments="{}"),
    )


async def collect_events(events: AsyncIterator[tuple[str, Any]]) -> list[tuple[str, Any]]:
    return [event async for event in events]


def test_ask_uses_the_delegated_identity(monkeypatch) -> None:
    configure_test_settings(monkeypatch)
    monkeypatch.setattr(routes, "AgentOrchestrator", FakeOrchestrator)

    response = client.post(
        "/v1/agent/ask",
        headers={"Authorization": f"Bearer {delegated_token()}"},
        json={"message": "Who is on my team?"},
    )

    assert response.status_code == 200
    assert response.json()["answer"] == "Echo: Who is on my team?"
    assert response.json()["sources"][0]["id"] == 42
    assert response.json()["run_id"]


def test_stream_returns_server_sent_events(monkeypatch) -> None:
    configure_test_settings(monkeypatch)
    monkeypatch.setattr(routes, "AgentOrchestrator", FakeOrchestrator)

    response = client.post(
        "/v1/agent/ask/stream",
        headers={"Authorization": f"Bearer {delegated_token()}"},
        json={"message": "What is my availability?"},
    )

    assert response.status_code == 200
    assert "event: token" in response.text
    assert "Stream: What is my availability?" in response.text
    assert "event: sources" in response.text
    assert "event: done" in response.text


def test_orchestrator_streams_the_final_model_completion_in_chunks() -> None:
    completions = FakeCompletions(
        [FakeModelMessage("This probe response is intentionally discarded.")],
        ["A grounded ", "answer."],
    )
    orchestrator = AgentOrchestrator(Settings(groq_api_key="test-key"))
    orchestrator._client = SimpleNamespace(chat=SimpleNamespace(completions=completions))

    events = asyncio.run(collect_events(orchestrator.stream(
        principal("context.read.self"),
        "delegated-token",
        "Summarize my context",
        "run-1",
    )))

    assert events == [
        ("token", "A grounded "),
        ("token", "answer."),
        ("sources", []),
    ]
    assert len(completions.requests) == 2
    assert completions.requests[0]["tool_choice"] == "auto"
    assert completions.requests[1]["stream"] is True
    assert "tools" not in completions.requests[1]


def test_orchestrator_streams_after_a_bounded_tool_round(monkeypatch) -> None:
    monkeypatch.setattr(agent_module, "SpringToolClient", FakeSpringToolClient)
    completions = FakeCompletions(
        [
            FakeModelMessage(None, [ticket_tool_call(1)]),
            FakeModelMessage("The tool result is sufficient."),
        ],
        ["You have ", "2 open tickets."],
    )
    orchestrator = AgentOrchestrator(Settings(groq_api_key="test-key"))
    orchestrator._client = SimpleNamespace(chat=SimpleNamespace(completions=completions))

    events = asyncio.run(collect_events(orchestrator.stream(
        principal("tickets.read.self"),
        "delegated-token",
        "How many tickets are open?",
        "run-2",
    )))

    assert events[:2] == [("token", "You have "), ("token", "2 open tickets.")]
    assert events[-1][0] == "sources"
    assert events[-1][1][0]["url"] == "/app/tickets"
    assert FakeSpringToolClient.latest is not None
    assert FakeSpringToolClient.latest.ticket_reads == 1
    assert len(completions.requests) == 3
    assert completions.requests[1]["messages"][-1]["role"] == "tool"
    assert completions.requests[2]["stream"] is True


def test_orchestrator_stops_at_the_configured_tool_round_limit(monkeypatch) -> None:
    monkeypatch.setattr(agent_module, "SpringToolClient", FakeSpringToolClient)
    completions = FakeCompletions(
        [
            FakeModelMessage(None, [ticket_tool_call(1)]),
            FakeModelMessage(None, [ticket_tool_call(2)]),
        ],
        ["This final stream must not run."],
    )
    orchestrator = AgentOrchestrator(Settings(
        groq_api_key="test-key",
        agent_max_tool_rounds=2,
    ))
    orchestrator._client = SimpleNamespace(chat=SimpleNamespace(completions=completions))

    events = asyncio.run(collect_events(orchestrator.stream(
        principal("tickets.read.self"),
        "delegated-token",
        "Keep looking up my tickets",
        "run-3",
    )))

    assert events[0] == (
        "token",
        "I reached the read-only tool limit before completing that answer.",
    )
    assert events[-1][0] == "sources"
    assert len(completions.requests) == 2
    assert all(not request.get("stream") for request in completions.requests)
