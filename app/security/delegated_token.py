from dataclasses import dataclass
from typing import Any, Mapping
from uuid import UUID

import jwt
from jwt import InvalidTokenError

from app.config import Settings


class DelegatedTokenError(ValueError):
    """Raised when a Spring-issued agent token does not meet the contract."""


@dataclass(frozen=True)
class AgentPrincipal:
    user_id: int
    organization_id: int
    role: str
    run_id: UUID
    token_id: str
    capabilities: frozenset[str]


def decode_delegated_token(token: str, settings: Settings) -> AgentPrincipal:
    if not settings.agent_token_secret:
        raise DelegatedTokenError("Agent token verification is not configured")

    try:
        claims = jwt.decode(
            token,
            settings.agent_token_secret,
            algorithms=[settings.agent_token_algorithm],
            audience=settings.agent_token_audience,
            issuer=settings.agent_token_issuer,
            options={"require": ["aud", "exp", "iat", "iss", "jti", "sub"]},
        )
    except (InvalidTokenError, ValueError) as exc:
        raise DelegatedTokenError("Invalid delegated agent token") from exc

    if claims.get("kind") != "memo-agent-delegation":
        raise DelegatedTokenError("Unsupported token kind")

    user_id = _positive_int_claim(claims, "user_id")
    organization_id = _positive_int_claim(claims, "organization_id")
    role = _string_claim(claims, "role")
    token_id = _string_claim(claims, "jti")

    try:
        run_id = UUID(_string_claim(claims, "run_id"))
    except ValueError as exc:
        raise DelegatedTokenError("Invalid run identifier") from exc

    capabilities = claims.get("capabilities", [])
    if not isinstance(capabilities, list) or not all(isinstance(item, str) for item in capabilities):
        raise DelegatedTokenError("Invalid capability claims")

    return AgentPrincipal(
        user_id=user_id,
        organization_id=organization_id,
        role=role,
        run_id=run_id,
        token_id=token_id,
        capabilities=frozenset(capabilities),
    )


def _positive_int_claim(claims: Mapping[str, Any], name: str) -> int:
    value = claims.get(name)
    if isinstance(value, bool) or not isinstance(value, int) or value <= 0:
        raise DelegatedTokenError(f"Invalid {name} claim")
    return value


def _string_claim(claims: Mapping[str, Any], name: str) -> str:
    value = claims.get(name)
    if not isinstance(value, str) or not value.strip():
        raise DelegatedTokenError(f"Invalid {name} claim")
    return value
