from typing import Any, AsyncIterator

from fastapi.testclient import TestClient

from app.api import routes
from app.main import app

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
