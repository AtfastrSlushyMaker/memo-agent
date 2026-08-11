from time import perf_counter

from fastapi import FastAPI, HTTPException, Request, Response, status
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

from app.api.routes import router as agent_router
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title="MEMO Agent",
    version=settings.agent_version,
    description="AI orchestration for MEMO. Business authority remains in Spring Boot.",
)
app.include_router(agent_router)

HTTP_REQUESTS = Counter(
    "memo_agent_http_requests_total",
    "Total HTTP requests handled by MEMO Agent",
    ("method", "route", "status"),
)
HTTP_LATENCY = Histogram(
    "memo_agent_http_request_duration_seconds",
    "HTTP request duration in seconds",
    ("method", "route"),
)


def _route_label(request: Request) -> str:
    route = request.scope.get("route")
    route_path = getattr(route, "path", None)
    if isinstance(route_path, str) and route_path.startswith("/"):
        return route_path[:120]
    return "unmatched"


@app.middleware("http")
async def observe_http(request: Request, call_next):
    if request.url.path == "/metrics":
        return await call_next(request)

    started = perf_counter()
    response = await call_next(request)
    route = _route_label(request)
    HTTP_REQUESTS.labels(request.method, route, str(response.status_code)).inc()
    HTTP_LATENCY.labels(request.method, route).observe(perf_counter() - started)
    return response


@app.get("/health", tags=["operations"])
def health() -> dict[str, str]:
    return {
        "status": "ok",
        "service": "memo-agent",
        "version": settings.agent_version,
    }


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/ready", tags=["operations"])
def readiness() -> dict[str, str]:
    if not settings.agent_token_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Delegated token verification is not configured",
        )
    return {"status": "ready", "service": "memo-agent"}
