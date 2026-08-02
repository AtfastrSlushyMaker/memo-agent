from datetime import datetime, timedelta, timezone
from uuid import uuid4

import jwt
from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app


client = TestClient(app)


def delegated_token(secret: str = "test-secret-with-at-least-32-bytes!!", **overrides: object) -> str:
    now = datetime.now(timezone.utc)
    claims = {
        "kind": "memo-agent-delegation",
        "sub": "agent-runner",
        "user_id": 42,
        "organization_id": 7,
        "role": "EMPLOYEE",
        "scope": "tenant",
        "run_id": str(uuid4()),
        "jti": "token-1",
        "capabilities": ["context.read.self", "people.read.directory"],
        "iss": "memo-backend",
        "aud": "memo-agent",
        "iat": now,
        "exp": now + timedelta(minutes=2),
    }
    claims.update(overrides)
    return jwt.encode(claims, secret, algorithm="HS256")


def configure_test_settings(monkeypatch) -> None:
    monkeypatch.setenv("MEMO_AGENT_TOKEN_SECRET", "test-secret-with-at-least-32-bytes!!")
    get_settings.cache_clear()


def test_protected_identity_requires_a_token() -> None:
    response = client.get("/v1/agent/identity")

    assert response.status_code == 401


def test_identity_exposes_delegated_context(monkeypatch) -> None:
    configure_test_settings(monkeypatch)

    response = client.get(
        "/v1/agent/identity",
        headers={"Authorization": f"Bearer {delegated_token()}"},
    )

    assert response.status_code == 200
    assert response.json()["user_id"] == 42
    assert response.json()["organization_id"] == 7
    assert response.json()["role"] == "EMPLOYEE"
    assert response.json()["scope"] == "tenant"


def test_platform_identity_has_no_organization(monkeypatch) -> None:
    configure_test_settings(monkeypatch)
    token = delegated_token(
        organization_id=None,
        role="SUPER_ADMIN",
        scope="platform",
        capabilities=["platform.overview.read", "platform.data.summary.read"],
    )

    response = client.get(
        "/v1/agent/identity",
        headers={"Authorization": f"Bearer {token}"},
    )

    assert response.status_code == 200
    assert response.json()["organization_id"] is None
    assert response.json()["scope"] == "platform"


def test_platform_scope_rejects_tenant_role(monkeypatch) -> None:
    configure_test_settings(monkeypatch)

    response = client.get(
        "/v1/agent/identity",
        headers={"Authorization": f"Bearer {delegated_token(scope='platform', organization_id=None)}"},
    )

    assert response.status_code == 401


def test_tool_catalog_is_filtered_by_delegated_capabilities(monkeypatch) -> None:
    configure_test_settings(monkeypatch)

    response = client.get(
        "/v1/agent/tools",
        headers={"Authorization": f"Bearer {delegated_token()}"},
    )

    assert response.status_code == 200
    assert [tool["name"] for tool in response.json()["tools"]] == [
        "memo.get_my_context",
        "memo.search_people",
    ]


def test_wrong_token_kind_is_rejected(monkeypatch) -> None:
    configure_test_settings(monkeypatch)

    response = client.get(
        "/v1/agent/identity",
        headers={
            "Authorization": f"Bearer {delegated_token(kind='memo-user-token')}"
        },
    )

    assert response.status_code == 401
