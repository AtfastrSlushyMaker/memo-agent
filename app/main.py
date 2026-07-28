from fastapi import FastAPI, HTTPException, status

from app.api.routes import router as agent_router
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title="MEMO Agent",
    version=settings.agent_version,
    description="AI orchestration for MEMO. Business authority remains in Spring Boot.",
)
app.include_router(agent_router)


@app.get("/health", tags=["operations"])
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "memo-agent",
        "version": settings.agent_version,
    }


@app.get("/ready", tags=["operations"])
def readiness() -> dict[str, str]:
    if not settings.agent_token_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Delegated token verification is not configured",
        )
    return {"status": "ready", "service": "memo-agent"}
