from pydantic import BaseModel

from control_plane.schemas.agent import MetricResponse


class FleetHealthResponse(BaseModel):
    total_nodes: int
    online_nodes: int
    offline_nodes: int
    degraded_nodes: int
    state: str


class FleetMetricsResponse(BaseModel):
    total_nodes: int
    metrics: list[MetricResponse]
