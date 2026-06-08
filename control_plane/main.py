import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

from control_plane.api.routes import router
from control_plane.core.config import get_settings
from control_plane.core.exceptions import (
    AgentNodeMismatchError,
    AgentNotFoundError,
    NodeNotFoundError,
)
from control_plane.core.logging import configure_logging, correlation_id_var


class CorrelationIdMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        corr_id = request.headers.get("X-Correlation-ID") or request.headers.get("X-Request-ID")
        if not corr_id:
            corr_id = str(uuid.uuid4())
        token = correlation_id_var.set(corr_id)
        try:
            response = await call_next(request)
            response.headers["X-Correlation-ID"] = corr_id
            return response
        finally:
            correlation_id_var.reset(token)


@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    configure_logging(settings.log_level)
    yield


def create_app() -> FastAPI:
    app = FastAPI(
        title="AI Infrastructure Control Plane",
        version="0.1.0",
        description="Control plane for enterprise AI infrastructure telemetry and fleet health.",
        lifespan=lifespan,
    )
    app.add_middleware(CorrelationIdMiddleware)
    app.include_router(router)

    @app.exception_handler(AgentNotFoundError)
    async def agent_not_found_handler(request: Request, exc: AgentNotFoundError):
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(NodeNotFoundError)
    async def node_not_found_handler(request: Request, exc: NodeNotFoundError):
        return JSONResponse(status_code=404, content={"detail": "Node not found"})

    @app.exception_handler(AgentNodeMismatchError)
    async def agent_node_mismatch_handler(request: Request, exc: AgentNodeMismatchError):
        return JSONResponse(status_code=404, content={"detail": "Agent or node not found"})

    return app


app = create_app()


