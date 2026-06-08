import logging
from fastapi import APIRouter, Depends, Query, HTTPException, status
from sqlalchemy import text
from sqlalchemy.orm import Session

from control_plane.database.session import get_db

logger = logging.getLogger(__name__)

from control_plane.schemas.agent import (
    AgentHeartbeatRequest,
    AgentMetricsRequest,
    AgentRegistrationRequest,
    AgentRegistrationResponse,
    HeartbeatResponse,
    MetricsIngestionResponse,
)
from control_plane.schemas.fleet import FleetHealthResponse, FleetMetricsResponse
from control_plane.schemas.node import NodeDetailResponse, NodeResponse
from control_plane.services.agent_service import AgentService
from control_plane.services.fleet_service import FleetService

router = APIRouter()


def get_agent_service() -> AgentService:
    return AgentService()


def get_fleet_service() -> FleetService:
    return FleetService()


@router.post(
    "/agents/register",
    response_model=AgentRegistrationResponse,
    status_code=201,
    tags=["Agents"],
)
def register_agent(
    payload: AgentRegistrationRequest,
    db: Session = Depends(get_db),
    service: AgentService = Depends(get_agent_service),
):
    return service.register_agent(db, payload)


@router.post("/agents/heartbeat", response_model=HeartbeatResponse, tags=["Agents"])
def heartbeat(
    payload: AgentHeartbeatRequest,
    db: Session = Depends(get_db),
    service: AgentService = Depends(get_agent_service),
):
    return service.record_heartbeat(db, payload)


@router.post("/agents/metrics", response_model=MetricsIngestionResponse, tags=["Agents"])
def ingest_metrics(
    payload: AgentMetricsRequest,
    db: Session = Depends(get_db),
    service: AgentService = Depends(get_agent_service),
):
    return service.ingest_metrics(db, payload)


@router.get("/nodes", response_model=list[NodeResponse], tags=["Fleet"])
def list_nodes(
    db: Session = Depends(get_db),
    service: FleetService = Depends(get_fleet_service),
):
    return service.list_nodes(db)


@router.get("/nodes/{node_id}", response_model=NodeDetailResponse, tags=["Fleet"])
def get_node(
    node_id: int,
    db: Session = Depends(get_db),
    service: FleetService = Depends(get_fleet_service),
):
    return service.get_node(db, node_id)


@router.get("/fleet/health", response_model=FleetHealthResponse, tags=["Fleet"])
def fleet_health(
    db: Session = Depends(get_db),
    service: FleetService = Depends(get_fleet_service),
):
    return service.get_fleet_health(db)


@router.get("/fleet/metrics", response_model=FleetMetricsResponse, tags=["Fleet"])
def fleet_metrics(
    limit_per_node: int = Query(default=1, ge=1, le=100),
    db: Session = Depends(get_db),
    service: FleetService = Depends(get_fleet_service),
):
    return service.get_fleet_metrics(db, limit_per_node=limit_per_node)


@router.get("/health", tags=["Operational"])
def health():
    return {"status": "healthy"}


@router.get("/health/database", tags=["Operational"])
def health_database(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "healthy", "database": "connected"}
    except Exception as e:
        logger.error("Database connection failure", exc_info=e)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        )


@router.get("/health/readiness", tags=["Operational"])
def health_readiness(db: Session = Depends(get_db)):
    try:
        db.execute(text("SELECT 1"))
        return {"status": "ready"}
    except Exception as e:
        logger.error("Readiness check failure due to database", exc_info=e)
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database connection failed",
        )

