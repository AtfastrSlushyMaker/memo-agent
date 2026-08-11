from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_health_returns_service_status() -> None:
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["service"] == "memo-agent"


def test_metrics_exposes_prometheus_contract() -> None:
    client.get("/health")
    response = client.get("/metrics")

    assert response.status_code == 200
    assert "memo_agent_http_requests_total" in response.text
