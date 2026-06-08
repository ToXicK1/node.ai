import pytest
from control_plane.models.agent import Agent
from control_plane.models.node import Node


def test_hostname_validation(control_plane_client):
    invalid_hostnames = ["", "string", "test", "localhost", " localhost ", "TEST"]
    for hostname in invalid_hostnames:
        response = control_plane_client.post(
            "/agents/register",
            json={
                "agent_name": "agent-valid",
                "version": "1.0.0",
                "hostname": hostname,
                "platform": "linux",
                "architecture": "x86_64",
                "cpu_count": 8,
                "gpu_count": 0,
            },
        )
        assert response.status_code == 422, f"Expected 422 for hostname '{hostname}', got {response.status_code}"


def test_duplicate_registration_prevention(control_plane_client, control_plane_db):
    # Register the agent first time
    response = control_plane_client.post(
        "/agents/register",
        json={
            "agent_name": "agent-unique",
            "version": "1.0.0",
            "hostname": "node-unique-1",
            "platform": "linux",
            "architecture": "x86_64",
            "cpu_count": 8,
            "gpu_count": 0,
            "metadata": {"env": "prod"},
        },
    )
    assert response.status_code == 201
    reg1 = response.json()
    assert reg1["status"] == "REGISTERED"

    # Re-register same agent name, newer version, same hostname
    response2 = control_plane_client.post(
        "/agents/register",
        json={
            "agent_name": "agent-unique",
            "version": "1.1.0",
            "hostname": "node-unique-1",
            "platform": "linux",
            "architecture": "x86_64",
            "cpu_count": 16, # updated
            "gpu_count": 2,  # updated
            "metadata": {"env": "prod", "region": "us-east"}, # updated
        },
    )
    assert response2.status_code == 201
    reg2 = response2.json()
    assert reg2["agent_id"] == reg1["agent_id"]
    assert reg2["node_id"] == reg1["node_id"]

    # Verify database state has only 1 agent and 1 node
    agents = control_plane_db.query(Agent).all()
    nodes = control_plane_db.query(Node).all()
    assert len(agents) == 1
    assert len(nodes) == 1
    assert agents[0].version == "1.1.0"
    assert nodes[0].cpu_count == 16
    assert nodes[0].gpu_count == 2
    assert nodes[0].metadata_json == {"env": "prod", "region": "us-east"}

    # Re-register same agent with a new hostname
    # Since agent identifier name is unique, this should re-associate node-unique-2 to the same agent
    response3 = control_plane_client.post(
        "/agents/register",
        json={
            "agent_name": "agent-unique",
            "version": "1.1.0",
            "hostname": "node-unique-2",
            "platform": "linux",
            "architecture": "x86_64",
            "cpu_count": 4,
            "gpu_count": 0,
        },
    )
    assert response3.status_code == 201
    reg3 = response3.json()
    assert reg3["agent_id"] == reg1["agent_id"]
    
    # We now have 2 nodes in the system, but agent-unique is associated with the newest one or they coexist.
    # Since hostname is unique, they are two separate node records.
    nodes_all = control_plane_db.query(Node).all()
    assert len(nodes_all) == 2


def test_node_status_transitions_and_metrics(control_plane_client):
    # Register node
    reg = control_plane_client.post(
        "/agents/register",
        json={
            "agent_name": "agent-state-test",
            "version": "1.0.0",
            "hostname": "node-state-test",
            "platform": "linux",
            "architecture": "x86_64",
            "cpu_count": 4,
            "gpu_count": 0,
        },
    ).json()

    agent_id = reg["agent_id"]
    node_id = reg["node_id"]

    # 1. First heartbeat: transitions to ONLINE
    response = control_plane_client.post(
        "/agents/heartbeat",
        json={
            "agent_id": agent_id,
            "node_id": node_id,
            "status": "OK",
        },
    )
    assert response.status_code == 200
    assert response.json()["node_state"] == "ONLINE"

    # 2. Ingest metric with high CPU (>= 90% default degradation threshold) -> transitions to DEGRADED
    response_metric = control_plane_client.post(
        "/agents/metrics",
        json={
            "agent_id": agent_id,
            "node_id": node_id,
            "cpu_percent": 95.0,
            "memory_percent": 10.0,
            "disk_percent": 10.0,
            "network_bytes_sent": 100,
            "network_bytes_recv": 200,
        },
    )
    assert response_metric.status_code == 200

    # 3. Heartbeat after degraded metric: state should be DEGRADED
    response_hb2 = control_plane_client.post(
        "/agents/heartbeat",
        json={
            "agent_id": agent_id,
            "node_id": node_id,
            "status": "OK",
        },
    )
    assert response_hb2.status_code == 200
    assert response_hb2.json()["node_state"] == "DEGRADED"


def test_custom_exceptions_mapping(control_plane_client):
    # Invalid Agent ID
    response = control_plane_client.post(
        "/agents/heartbeat",
        json={
            "agent_id": 9999,
            "node_id": 1,
            "status": "OK",
        },
    )
    assert response.status_code == 404
    assert "detail" in response.json()

    # Node not found
    response_node = control_plane_client.get("/nodes/9999")
    assert response_node.status_code == 404
    assert response_node.json()["detail"] == "Node not found"


def test_request_correlation_id(control_plane_client):
    # Without request correlation ID header: should generate uuid4 and return it
    response = control_plane_client.get("/health")
    assert response.status_code == 200
    assert "X-Correlation-ID" in response.headers
    cid1 = response.headers["X-Correlation-ID"]
    assert len(cid1) > 0

    # With request correlation ID header: should echo it back
    custom_cid = "my-custom-correlation-123"
    response2 = control_plane_client.get("/health", headers={"X-Correlation-ID": custom_cid})
    assert response2.status_code == 200
    assert response2.headers["X-Correlation-ID"] == custom_cid


def test_operational_health_endpoints(control_plane_client):
    # Test GET /health
    r1 = control_plane_client.get("/health")
    assert r1.status_code == 200
    assert r1.json() == {"status": "healthy"}

    # Test GET /health/database
    r2 = control_plane_client.get("/health/database")
    assert r2.status_code == 200
    assert r2.json() == {"status": "healthy", "database": "connected"}

    # Test GET /health/readiness
    r3 = control_plane_client.get("/health/readiness")
    assert r3.status_code == 200
    assert r3.json() == {"status": "ready"}
