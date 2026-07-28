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
