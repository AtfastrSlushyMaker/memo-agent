from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.config import Settings, get_settings
from app.security.delegated_token import AgentPrincipal, DelegatedTokenError, decode_delegated_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_agent_principal(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    settings: Annotated[Settings, Depends(get_settings)],
) -> AgentPrincipal:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A delegated agent token is required",
            headers={"WWW-Authenticate": "Bearer"},
        )

    try:
        return decode_delegated_token(credentials.credentials, settings)
    except DelegatedTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid delegated agent token",
            headers={"WWW-Authenticate": "Bearer"},
        ) from exc


def get_agent_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
) -> str:
    if credentials is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A delegated agent token is required",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return credentials.credentials
