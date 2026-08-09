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
    ToolDefinition(
        name="memo.search",
        description="Search visible people, departments, rooms, announcements, tickets, and leave records.",
        required_capability="search.read.tenant",
    ),
    ToolDefinition(
        name="memo.platform_overview",
        description="Read platform-wide workspace counts, application health, database health, JVM data, and agent status.",
        required_capability="platform.overview.read",
    ),
    ToolDefinition(
        name="memo.list_workspaces",
        description="List or search customer workspaces from the platform directory.",
        required_capability="platform.organizations.read",
    ),
    ToolDefinition(
        name="memo.get_workspace",
        description="Read one workspace's platform-safe metadata, status, and user distribution.",
        required_capability="platform.organizations.read",
    ),
    ToolDefinition(
        name="memo.platform_data_catalog",
        description="Read the allowlisted application table catalog and aggregate record counts.",
        required_capability="platform.data.read",
    ),
    ToolDefinition(
        name="memo.platform_data_summary",
        description="Read aggregate active and archived record counts globally or for one workspace.",
        required_capability="platform.data.summary.read",
    ),
    ToolDefinition(
        name="memo.agent_operations",
        description="Read private agent runtime status and aggregate usage telemetry.",
        required_capability="platform.agent.operations.read",
    ),
)


TOOL_SCHEMAS = [
    {
        "type": "function",
        "function": {
            "name": "memo.get_my_context",
            "description": "Read the caller's organization, role, department, manager, and enabled features.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memo.get_my_workday",
            "description": "Read the caller's availability, active work session, and today's workday summary.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memo.get_my_leave_summary",
            "description": "Read the caller's leave balances, recent requests, and approved days this year.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memo.get_my_tickets",
            "description": "Read IT tickets visible to the caller and a compact ticket summary. The openCount aggregate is the authoritative count of tickets not yet CLOSED; use it when answering how many tickets are open.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memo.search_people",
            "description": "Search the visible people directory.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 20}},
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memo.search_rooms",
            "description": "Search rooms visible in the caller's organization.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 20}},
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memo.search",
            "description": "Search all visible MEMO records by title, name, department, status, or content.",
            "parameters": {
                "type": "object",
                "properties": {"query": {"type": "string"}, "limit": {"type": "integer", "minimum": 1, "maximum": 30}},
                "required": ["query"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memo.platform_overview",
            "description": "Read platform-wide workspace counts, system health, database health, JVM runtime, and agent status.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memo.list_workspaces",
            "description": "List or search customer workspaces. Use an empty query for the newest workspaces.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string"},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 50},
                },
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memo.get_workspace",
            "description": "Read detailed platform metadata for one workspace by numeric ID.",
            "parameters": {
                "type": "object",
                "properties": {"organization_id": {"type": "integer", "minimum": 1}},
                "required": ["organization_id"],
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memo.platform_data_catalog",
            "description": "Read table names and global active or archived counts from the safe platform data catalog.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memo.platform_data_summary",
            "description": "Read aggregate record counts without exposing row contents. Optionally scope counts to one workspace.",
            "parameters": {
                "type": "object",
                "properties": {"organization_id": {"type": "integer", "minimum": 1}},
                "additionalProperties": False,
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "memo.agent_operations",
            "description": "Read agent enablement, readiness, version, failures, sessions, and aggregate workspace usage.",
            "parameters": {"type": "object", "properties": {}, "additionalProperties": False},
        },
    },
]


def available_tools(principal: AgentPrincipal) -> tuple[ToolDefinition, ...]:
    return tuple(
        tool for tool in READ_ONLY_TOOLS if tool.required_capability in principal.capabilities
    )
