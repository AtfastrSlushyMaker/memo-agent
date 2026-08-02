import json
from typing import AsyncIterator

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ConfigDict, Field

from app.config import Settings, get_settings
from app.orchestration.agent import AgentOrchestrator
from app.security.dependencies import get_agent_principal, get_agent_token
from app.security.delegated_token import AgentPrincipal
from app.tools.catalog import available_tools

router = APIRouter(prefix="/v1/agent", tags=["agent"])


class AgentIdentityResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    user_id: int
    organization_id: int | None
    role: str
    scope: str
    run_id: str
    token_id: str
    capabilities: list[str]


class ToolResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    name: str
    description: str
    required_capability: str
    read_only: bool


class ToolCatalogResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    tools: list[ToolResponse]


class AskRequest(BaseModel):
    model_config = ConfigDict(frozen=True)

    message: str = Field(min_length=1, max_length=1000)
    conversation_id: str | None = Field(default=None, max_length=80)


class SourceResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    type: str
    id: int | None = None
    title: str
    url: str


class AskResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    answer: str
    sources: list[SourceResponse]
    run_id: str


@router.get("/identity", response_model=AgentIdentityResponse)
def get_identity(principal: AgentPrincipal = Depends(get_agent_principal)) -> AgentIdentityResponse:
    return AgentIdentityResponse(
        user_id=principal.user_id,
        organization_id=principal.organization_id,
        role=principal.role,
        scope=principal.scope,
        run_id=str(principal.run_id),
        token_id=principal.token_id,
        capabilities=sorted(principal.capabilities),
    )


@router.get("/tools", response_model=ToolCatalogResponse)
def get_tools(principal: AgentPrincipal = Depends(get_agent_principal)) -> ToolCatalogResponse:
    return ToolCatalogResponse(
        tools=[
            ToolResponse(
                name=tool.name,
                description=tool.description,
                required_capability=tool.required_capability,
                read_only=tool.read_only,
            )
            for tool in available_tools(principal)
        ]
    )


@router.post("/ask", response_model=AskResponse)
async def ask(
    request: AskRequest,
    principal: AgentPrincipal = Depends(get_agent_principal),
    token: str = Depends(get_agent_token),
    settings: Settings = Depends(get_settings),
) -> AskResponse:
    if not request.message.strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="A message is required")
    try:
        answer, sources = await AgentOrchestrator(settings).answer(
            principal, token, request.message, str(principal.run_id)
        )
    except Exception as exc:
        raise HTTPException(status_code=status.HTTP_502_BAD_GATEWAY, detail="MEMO tools are unavailable") from exc
    return AskResponse(
        answer=answer,
        sources=[SourceResponse(**source) for source in sources],
        run_id=str(principal.run_id),
    )


@router.post("/ask/stream")
async def ask_stream(
    request: AskRequest,
    principal: AgentPrincipal = Depends(get_agent_principal),
    token: str = Depends(get_agent_token),
    settings: Settings = Depends(get_settings),
) -> StreamingResponse:
    if not request.message.strip():
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_ENTITY, detail="A message is required")

    async def events() -> AsyncIterator[str]:
        try:
            async for event_type, payload in AgentOrchestrator(settings).stream(
                principal, token, request.message, str(principal.run_id)
            ):
                yield f"event: {event_type}\ndata: {json.dumps(payload, default=str)}\n\n"
            yield "event: done\ndata: {}\n\n"
        except Exception:
            yield "event: error\ndata: {\"message\":\"MEMO tools are unavailable\"}\n\n"

    return StreamingResponse(
        events(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
