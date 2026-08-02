import asyncio
from typing import Any

from app.config import Settings
from app.orchestration.agent import AgentOrchestrator, AgentRun


class FakePlatformBackend:
    scope = "platform"

    async def get_platform_overview(self) -> dict[str, Any]:
        return {
            "totalOrganizations": 6,
            "activeOrganizations": 5,
            "totalTenantUsers": 168,
            "systemHealth": {
                "applicationStatus": "UP",
                "databaseStatus": "UP",
                "heapUsedMb": 320,
                "heapMaxMb": 1024,
            },
        }

    async def get_agent_operations(self) -> dict[str, Any]:
        return {
            "enabled": True,
            "runtimeStatus": "OPERATIONAL",
            "queriesLast24Hours": 12,
            "sessionsLast24Hours": 8,
            "failuresLast24Hours": 1,
        }

    async def get_platform_data_summary(self, organization_id: int | None = None) -> dict[str, Any]:
        return {
            "organizationId": organization_id,
            "recordCounts": {"users": 28, "tickets": 10},
            "archivedRecordCounts": {"users": 1, "tickets": 0},
            "tableCount": 2,
        }


def test_platform_answer_uses_local_overview_without_model() -> None:
    orchestrator = AgentOrchestrator(Settings(groq_api_key="external-key"))
    run = AgentRun(run_id="run-1")

    answer, sources = asyncio.run(orchestrator._platform_answer(
        FakePlatformBackend(), "How is the platform?", run
    ))

    assert "6 workspaces" in answer
    assert "database status is up" in answer
    assert sources[0]["url"] == "/platform"


def test_platform_data_answer_returns_counts_not_rows() -> None:
    orchestrator = AgentOrchestrator(Settings())
    run = AgentRun(run_id="run-2")

    answer, sources = asyncio.run(orchestrator._platform_answer(
        FakePlatformBackend(), "Show database records for workspace 3", run
    ))

    assert "38 active" in answer
    assert "Raw rows stay inside the platform data console" in answer
    assert sources[0]["url"] == "/platform/data"
