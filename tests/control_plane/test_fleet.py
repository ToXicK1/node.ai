from datetime import datetime, timedelta, timezone

from control_plane.models.agent import Agent
from control_plane.models.heartbeat import Heartbeat
from control_plane.models.metric import Metric
from control_plane.models.node import Node


def add_node(db, hostname, heartbeat_age_seconds=0, cpu_percent=10):
    agent = Agent(name=f"agent-{hostname}", version="0.1.0")
    db.add(agent)
    db.flush()
    node = Node(
        agent_id=agent.id,
        hostname=hostname,
        platform="linux",
        architecture="x86_64",
        cpu_count=8,
        gpu_count=0,
    )
    db.add(node)
    db.flush()
    db.add(
        Heartbeat(
            agent_id=agent.id,
            node_id=node.id,
            status="OK",
            observed_at=datetime.now(timezone.utc) - timedelta(seconds=heartbeat_age_seconds),
        )
    )
    db.add(
        Metric(
            agent_id=agent.id,
            node_id=node.id,
            cpu_percent=cpu_percent,
            memory_percent=10,
            disk_percent=10,
            network_bytes_sent=1,
            network_bytes_recv=2,
        )
    )
    db.commit()
    return node


def test_fleet_health_states(control_plane_client, control_plane_db):
    add_node(control_plane_db, "online", heartbeat_age_seconds=1, cpu_percent=10)
    add_node(control_plane_db, "offline", heartbeat_age_seconds=31, cpu_percent=10)
    add_node(control_plane_db, "degraded", heartbeat_age_seconds=1, cpu_percent=95)

    response = control_plane_client.get("/fleet/health")

    assert response.status_code == 200
    assert response.json() == {
        "total_nodes": 3,
        "online_nodes": 1,
        "offline_nodes": 1,
        "degraded_nodes": 1,
        "state": "OFFLINE",
    }


def test_nodes_endpoint_includes_computed_state(control_plane_client, control_plane_db):
    add_node(control_plane_db, "offline", heartbeat_age_seconds=31)

    response = control_plane_client.get("/nodes")

    assert response.status_code == 200
    assert response.json()[0]["state"] == "OFFLINE"
