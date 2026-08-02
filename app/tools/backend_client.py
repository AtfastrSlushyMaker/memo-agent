from __future__ import annotations

from typing import Any

import httpx

from app.config import Settings
from app.security.delegated_token import AgentPrincipal


class SpringToolClient:
    def __init__(self, settings: Settings, token: str, principal: AgentPrincipal) -> None:
        self._settings = settings
        self._token = token
        self._principal = principal

    def can(self, capability: str) -> bool:
        return capability in self._principal.capabilities

    @property
    def scope(self) -> str:
        return self._principal.scope

    async def get_context(self) -> dict[str, Any]:
        return await self._get("/api/agent/tools/context")

    async def get_workday(self) -> dict[str, Any]:
        return await self._get("/api/agent/tools/workday")

    async def get_leave_summary(self) -> dict[str, Any]:
        return await self._get("/api/agent/tools/leave")

    async def get_tickets(self) -> dict[str, Any]:
        return await self._get("/api/agent/tools/tickets")

    async def search(self, query: str, limit: int = 20) -> dict[str, Any]:
        return await self._get("/api/agent/tools/search", params={"q": query, "limit": limit})

    async def get_platform_overview(self) -> dict[str, Any]:
        return await self._get("/api/agent/tools/platform/overview")

    async def list_organizations(self, query: str = "", limit: int = 20) -> dict[str, Any]:
        return await self._get(
            "/api/agent/tools/platform/organizations",
            params={"query": query, "limit": limit},
        )

    async def get_organization(self, organization_id: int) -> dict[str, Any]:
        return await self._get(f"/api/agent/tools/platform/organizations/{organization_id}")

    async def get_platform_data_catalog(self) -> dict[str, Any]:
        return await self._get("/api/agent/tools/platform/data/catalog")

    async def get_platform_data_summary(
        self,
        organization_id: int | None = None,
    ) -> dict[str, Any]:
        params = {"organizationId": organization_id} if organization_id is not None else None
        return await self._get("/api/agent/tools/platform/data/summary", params=params)

    async def get_agent_operations(self) -> dict[str, Any]:
        return await self._get("/api/agent/tools/platform/agent-operations")

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> dict[str, Any]:
        headers = {"Authorization": f"Bearer {self._token}"}
        async with httpx.AsyncClient(
            base_url=self._settings.backend_base_url.rstrip("/"),
            timeout=self._settings.request_timeout_seconds,
            headers=headers,
        ) as client:
            response = await client.get(path, params=params)
            response.raise_for_status()
            payload = response.json()
            if not isinstance(payload, dict):
                raise ValueError("Spring tool response must be an object")
            return payload
