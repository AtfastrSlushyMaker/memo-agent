from fastapi import FastAPI

from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title="MEMO Agent",
    version=settings.agent_version,
    description="AI orchestration for MEMO. Business authority remains in Spring Boot.",
)


@app.get("/health", tags=["operations"])
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "memo-agent",
        "version": settings.agent_version,
    }
