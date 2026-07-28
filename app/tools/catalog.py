from dataclasses import dataclass

from app.security.delegated_token import AgentPrincipal


@dataclass(frozen=True)
class ToolDefinition:
    name: str
    description: str
    required_capability: str
    read_only: bool = True


READ_ONLY_TOOLS = (
    ToolDefinition(
        name="memo.get_my_context",
        description="Read the authenticated user's organization and feature context.",
        required_capability="context.read.self",
    ),
    ToolDefinition(
        name="memo.get_my_workday",
        description="Read the authenticated user's Workday status and calendar context.",
        required_capability="workday.read.self",
    ),
    ToolDefinition(
        name="memo.get_my_leave_summary",
        description="Read the authenticated user's leave balance and request summary.",
        required_capability="leave.read.self",
    ),
    ToolDefinition(
        name="memo.get_my_tickets",
        description="Read the authenticated user's IT ticket summary.",
        required_capability="tickets.read.self",
    ),
    ToolDefinition(
        name="memo.search_people",
        description="Search the tenant People directory within the caller's visible scope.",
        required_capability="people.read.directory",
    ),
    ToolDefinition(
        name="memo.search_rooms",
        description="Search rooms and availability within the caller's organization.",
        required_capability="rooms.read.availability",
    ),
)


def available_tools(principal: AgentPrincipal) -> tuple[ToolDefinition, ...]:
    return tuple(
        tool for tool in READ_ONLY_TOOLS if tool.required_capability in principal.capabilities
    )
