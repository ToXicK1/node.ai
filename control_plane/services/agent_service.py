import logging
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from control_plane.core.exceptions import (
    AgentNodeMismatchError,
    AgentNotFoundError,
    NodeNotFoundError,
)
from control_plane.repositories.agent_repository import AgentRepository
from control_plane.repositories.heartbeat_repository import HeartbeatRepository
from control_plane.repositories.metric_repository import MetricRepository
from control_plane.repositories.node_repository import NodeRepository
from control_plane.schemas.agent import (
    AgentHeartbeatRequest,
    AgentMetricsRequest,
    AgentRegistrationRequest,
)
from control_plane.services.state import compute_node_state

logger = logging.getLogger(__name__)


class AgentService:
    def __init__(
        self,
        agents: AgentRepository | None = None,
        nodes: NodeRepository | None = None,
        heartbeats: HeartbeatRepository | None = None,
        metrics: MetricRepository | None = None,
    ) -> None:
        self.agents = agents or AgentRepository()
        self.nodes = nodes or NodeRepository()
        self.heartbeats = heartbeats or HeartbeatRepository()
        self.metrics = metrics or MetricRepository()

    def register_agent(self, db: Session, payload: AgentRegistrationRequest) -> dict:
        logger.info(
            f"Agent registration request received: name={payload.agent_name}, hostname={payload.hostname}",
            extra={
                "event": "agent_registration_attempt",
                "agent_name": payload.agent_name,
                "version": payload.version,
                "hostname": payload.hostname,
            },
        )

        agent = self.agents.get_by_name(db, payload.agent_name)
        if agent is None:
            agent = self.agents.create(db, payload.agent_name, payload.version)
            logger.info(
                f"Registered new agent: name={agent.name}, id={agent.id}",
                extra={
                    "event": "agent_created",
                    "agent_id": agent.id,
                    "agent_name": agent.name,
                },
            )
        else:
            agent.version = payload.version
            agent.status = "REGISTERED"
            logger.info(
                f"Updated existing agent: name={agent.name}, id={agent.id}",
                extra={
                    "event": "agent_updated",
                    "agent_id": agent.id,
                    "agent_name": agent.name,
                    "version": agent.version,
                },
            )

        node = self.nodes.get_by_hostname(db, payload.hostname)
        if node is None:
            node = self.nodes.create(
                db,
                agent_id=agent.id,
                hostname=payload.hostname,
                platform=payload.platform,
                architecture=payload.architecture,
                cpu_count=payload.cpu_count,
                gpu_count=payload.gpu_count,
                metadata_json=payload.metadata,
            )
            logger.info(
                f"Created new node record: hostname={node.hostname}, id={node.id}",
                extra={
                    "event": "node_created",
                    "node_id": node.id,
                    "hostname": node.hostname,
                    "agent_id": agent.id,
                },
            )
        else:
            node.agent_id = agent.id
            node.platform = payload.platform
            node.architecture = payload.architecture
            node.cpu_count = payload.cpu_count
            node.gpu_count = payload.gpu_count
            node.metadata_json = payload.metadata
            logger.info(
                f"Associated and updated node: hostname={node.hostname}, id={node.id}",
                extra={
                    "event": "node_updated",
                    "node_id": node.id,
                    "hostname": node.hostname,
                    "agent_id": agent.id,
                },
            )

        db.commit()
        db.refresh(agent)
        db.refresh(node)

        return {
            "agent_id": agent.id,
            "node_id": node.id,
            "status": agent.status,
            "registered_at": agent.registered_at,
        }

    def record_heartbeat(self, db: Session, payload: AgentHeartbeatRequest) -> dict:
        agent, node = self._get_agent_node_or_404(db, payload.agent_id, payload.node_id)

        latest_hb_before = self.heartbeats.latest_for_node(db, node.id)
        latest_metric_before = self.metrics.latest_for_node(db, node.id)
        old_state = compute_node_state(latest_hb_before, latest_metric_before)

        heartbeat = self.heartbeats.create(
            db,
            agent_id=agent.id,
            node_id=node.id,
            status=payload.status,
            metadata_json=payload.metadata,
        )
        agent.last_seen_at = heartbeat.observed_at
        agent.status = "ACTIVE"
        db.commit()
        db.refresh(heartbeat)

        new_state = compute_node_state(heartbeat, latest_metric_before)

        if old_state != new_state:
            logger.info(
                f"Node state transition: {old_state} -> {new_state}",
                extra={
                    "event": "state_transition",
                    "node_id": node.id,
                    "hostname": node.hostname,
                    "old_state": old_state,
                    "new_state": new_state,
                },
            )

        logger.info(
            f"Heartbeat received: agent_id={agent.id}, node_id={node.id}, status={payload.status}",
            extra={
                "event": "heartbeat",
                "agent_id": agent.id,
                "node_id": node.id,
                "status": payload.status,
            },
        )

        return {
            "heartbeat_id": heartbeat.id,
            "agent_id": agent.id,
            "node_id": node.id,
            "observed_at": heartbeat.observed_at,
            "node_state": new_state,
        }

    def ingest_metrics(self, db: Session, payload: AgentMetricsRequest) -> dict:
        agent, node = self._get_agent_node_or_404(db, payload.agent_id, payload.node_id)

        latest_hb_before = self.heartbeats.latest_for_node(db, node.id)
        latest_metric_before = self.metrics.latest_for_node(db, node.id)
        old_state = compute_node_state(latest_hb_before, latest_metric_before)

        metric = self.metrics.create(
            db,
            agent_id=agent.id,
            node_id=node.id,
            observed_at=datetime.now(timezone.utc),
            cpu_percent=payload.cpu_percent,
            memory_percent=payload.memory_percent,
            disk_percent=payload.disk_percent,
            network_bytes_sent=payload.network_bytes_sent,
            network_bytes_recv=payload.network_bytes_recv,
            gpu_percent=payload.gpu_percent,
            gpu_memory_used_mb=payload.gpu_memory_used_mb,
            gpu_memory_total_mb=payload.gpu_memory_total_mb,
            gpu_temperature_celsius=payload.gpu_temperature_celsius,
        )
        db.commit()
        db.refresh(metric)

        new_state = compute_node_state(latest_hb_before, metric)

        if old_state != new_state:
            logger.info(
                f"Node state transition: {old_state} -> {new_state}",
                extra={
                    "event": "state_transition",
                    "node_id": node.id,
                    "hostname": node.hostname,
                    "old_state": old_state,
                    "new_state": new_state,
                },
            )

        logger.info(
            f"Metrics ingested: agent_id={agent.id}, node_id={node.id}",
            extra={
                "event": "metrics_ingestion",
                "agent_id": agent.id,
                "node_id": node.id,
                "cpu_percent": payload.cpu_percent,
                "memory_percent": payload.memory_percent,
                "disk_percent": payload.disk_percent,
            },
        )

        return {
            "metric_id": metric.id,
            "agent_id": agent.id,
            "node_id": node.id,
            "observed_at": metric.observed_at,
        }

    def _get_agent_node_or_404(self, db: Session, agent_id: int, node_id: int):
        agent = self.agents.get(db, agent_id)
        node = self.nodes.get(db, node_id)
        if agent is None:
            raise AgentNotFoundError(f"Agent with ID {agent_id} not found")
        if node is None:
            raise NodeNotFoundError(f"Node with ID {node_id} not found")
        if node.agent_id != agent.id:
            raise AgentNodeMismatchError(f"Node {node_id} is not associated with Agent {agent_id}")
        return agent, node

