from datetime import datetime

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.database.session import get_db
from app.schemas.metrics import HealthResponse, MetricsResponse, NodeInfoResponse
from app.services.metrics_service import MetricsService
from app.services.node_service import NodeService

router = APIRouter()


def get_metrics_service() -> MetricsService:
    return MetricsService()


def get_node_service() -> NodeService:
    return NodeService()


@router.get("/health", response_model=HealthResponse, tags=["Health"])
def health() -> HealthResponse:
    return HealthResponse(status="ok", service="telemetry-agent")


@router.get("/metrics/latest", response_model=MetricsResponse | None, tags=["Metrics"])
def latest_metrics(
    db: Session = Depends(get_db),
    service: MetricsService = Depends(get_metrics_service),
):
    return service.get_latest_metric(db)


@router.get("/metrics/history", response_model=list[MetricsResponse], tags=["Metrics"])
def metrics_history(
    limit: int = Query(default=100, ge=1, le=1000),
    start_time: datetime | None = None,
    end_time: datetime | None = None,
    db: Session = Depends(get_db),
    service: MetricsService = Depends(get_metrics_service),
):
    return service.get_metric_history(
        db,
        limit=limit,
        start_time=start_time,
        end_time=end_time,
    )


@router.get("/node/info", response_model=NodeInfoResponse, tags=["Node"])
def node_info(
    db: Session = Depends(get_db),
    service: NodeService = Depends(get_node_service),
):
    return service.get_or_create_current_node(db)
