from fastapi import APIRouter, Depends
from pydantic import BaseModel, ConfigDict

from app.security.dependencies import get_agent_principal
from app.security.delegated_token import AgentPrincipal
from app.tools.catalog import available_tools

router = APIRouter(prefix="/v1/agent", tags=["agent"])


class AgentIdentityResponse(BaseModel):
    model_config = ConfigDict(frozen=True)

    user_id: int
    organization_id: int
    role: str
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


@router.get("/identity", response_model=AgentIdentityResponse)
def get_identity(principal: AgentPrincipal = Depends(get_agent_principal)) -> AgentIdentityResponse:
    return AgentIdentityResponse(
        user_id=principal.user_id,
        organization_id=principal.organization_id,
        role=principal.role,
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
