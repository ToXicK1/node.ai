from sqlalchemy.orm import Session

from control_plane.core.exceptions import NodeNotFoundError
from control_plane.models.node import Node
from control_plane.repositories.heartbeat_repository import HeartbeatRepository
from control_plane.repositories.metric_repository import MetricRepository
from control_plane.repositories.node_repository import NodeRepository
from control_plane.services.state import DEGRADED, OFFLINE, ONLINE, compute_node_state


class FleetService:
    def __init__(
        self,
        nodes: NodeRepository | None = None,
        heartbeats: HeartbeatRepository | None = None,
        metrics: MetricRepository | None = None,
    ) -> None:
        self.nodes = nodes or NodeRepository()
        self.heartbeats = heartbeats or HeartbeatRepository()
        self.metrics = metrics or MetricRepository()

    def list_nodes(self, db: Session) -> list[dict]:
        return [self._serialize_node(db, node, include_detail=False) for node in self.nodes.list(db)]

    def get_node(self, db: Session, node_id: int) -> dict:
        node = self.nodes.get(db, node_id)
        if node is None:
            raise NodeNotFoundError(f"Node with ID {node_id} not found")
        return self._serialize_node(db, node, include_detail=True)


    def get_fleet_health(self, db: Session) -> dict:
        states = [node["state"] for node in self.list_nodes(db)]
        online = states.count(ONLINE)
        offline = states.count(OFFLINE)
        degraded = states.count(DEGRADED)
        if offline > 0:
            state = OFFLINE
        elif degraded > 0:
            state = DEGRADED
        else:
            state = ONLINE
        return {
            "total_nodes": len(states),
            "online_nodes": online,
            "offline_nodes": offline,
            "degraded_nodes": degraded,
            "state": state,
        }

    def get_fleet_metrics(self, db: Session, limit_per_node: int = 1) -> dict:
        nodes = self.nodes.list(db)
        metrics = []
        for node in nodes:
            latest = self.metrics.latest_for_node(db, node.id)
            if latest is not None:
                metrics.append(latest)
        return {"total_nodes": len(nodes), "metrics": metrics[: len(nodes) * limit_per_node]}

    def _serialize_node(self, db: Session, node: Node, *, include_detail: bool) -> dict:
        heartbeat = self.heartbeats.latest_for_node(db, node.id)
        metric = self.metrics.latest_for_node(db, node.id)
        payload = {
            "id": node.id,
            "agent_id": node.agent_id,
            "hostname": node.hostname,
            "platform": node.platform,
            "architecture": node.architecture,
            "cpu_count": node.cpu_count,
            "gpu_count": node.gpu_count,
            "state": compute_node_state(heartbeat, metric),
            "last_heartbeat_at": heartbeat.observed_at if heartbeat else None,
            "latest_metric": metric,
        }
        if include_detail:
            payload.update(
                {
                    "metadata": node.metadata_json,
                    "created_at": node.created_at,
                    "updated_at": node.updated_at,
                }
            )
        return payload
