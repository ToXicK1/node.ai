from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class AgentRegistrationRequest(BaseModel):
    agent_name: str = Field(min_length=1, max_length=255)
    version: str = Field(min_length=1, max_length=64)
    hostname: str = Field(min_length=1, max_length=255)
    platform: str = Field(min_length=1, max_length=255)
    architecture: str = Field(min_length=1, max_length=128)
    cpu_count: int = Field(ge=0)
    gpu_count: int = Field(default=0, ge=0)
    metadata: dict | None = None

    @field_validator("hostname")
    @classmethod
    def validate_hostname(cls, v: str) -> str:
        v_stripped = v.strip()
        if v_stripped.lower() in {"", "string", "test", "localhost"}:
            raise ValueError("hostname cannot be empty, 'string', 'test', or 'localhost'")
        return v_stripped



class AgentRegistrationResponse(BaseModel):
    agent_id: int
    node_id: int
    status: str
    registered_at: datetime


class AgentHeartbeatRequest(BaseModel):
    agent_id: int
    node_id: int
    status: str = "OK"
    metadata: dict | None = None


class HeartbeatResponse(BaseModel):
    heartbeat_id: int
    agent_id: int
    node_id: int
    observed_at: datetime
    node_state: str


class AgentMetricsRequest(BaseModel):
    agent_id: int
    node_id: int
    cpu_percent: float = Field(ge=0, le=100)
    memory_percent: float = Field(ge=0, le=100)
    disk_percent: float = Field(ge=0, le=100)
    network_bytes_sent: int = Field(ge=0)
    network_bytes_recv: int = Field(ge=0)
    gpu_percent: float | None = Field(default=None, ge=0, le=100)
    gpu_memory_used_mb: float | None = Field(default=None, ge=0)
    gpu_memory_total_mb: float | None = Field(default=None, ge=0)
    gpu_temperature_celsius: float | None = None


class MetricsIngestionResponse(BaseModel):
    metric_id: int
    agent_id: int
    node_id: int
    observed_at: datetime


class MetricResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    agent_id: int
    node_id: int
    observed_at: datetime
    cpu_percent: float
    memory_percent: float
    disk_percent: float
    network_bytes_sent: int
    network_bytes_recv: int
    gpu_percent: float | None = None
    gpu_memory_used_mb: float | None = None
    gpu_memory_total_mb: float | None = None
    gpu_temperature_celsius: float | None = None
