from datetime import datetime

from pydantic import BaseModel

from control_plane.schemas.agent import MetricResponse


class NodeResponse(BaseModel):
    id: int
    agent_id: int
    hostname: str
    platform: str
    architecture: str
    cpu_count: int
    gpu_count: int
    state: str
    last_heartbeat_at: datetime | None = None
    latest_metric: MetricResponse | None = None


class NodeDetailResponse(NodeResponse):
    metadata: dict | None = None
    created_at: datetime
    updated_at: datetime
