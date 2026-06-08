def register_node(client):
    response = client.post(
        "/agents/register",
        json={
            "agent_name": "telemetry-agent",
            "version": "0.1.0",
            "hostname": "node-a",
            "platform": "linux",
            "architecture": "x86_64",
            "cpu_count": 16,
            "gpu_count": 1,
            "metadata": {"rack": "r1"},
        },
    )
    assert response.status_code == 201
    return response.json()


def test_register_agent(control_plane_client):
    payload = register_node(control_plane_client)

    assert payload["agent_id"] == 1
    assert payload["node_id"] == 1
    assert payload["status"] == "REGISTERED"


def test_heartbeat_and_metrics_ingestion(control_plane_client):
    registration = register_node(control_plane_client)

    heartbeat = control_plane_client.post(
        "/agents/heartbeat",
        json={
            "agent_id": registration["agent_id"],
            "node_id": registration["node_id"],
            "status": "OK",
        },
    )
    assert heartbeat.status_code == 200
    assert heartbeat.json()["node_state"] == "ONLINE"

    metric = control_plane_client.post(
        "/agents/metrics",
        json={
            "agent_id": registration["agent_id"],
            "node_id": registration["node_id"],
            "cpu_percent": 25,
            "memory_percent": 30,
            "disk_percent": 40,
            "network_bytes_sent": 1000,
            "network_bytes_recv": 2000,
            "gpu_percent": 55,
            "gpu_memory_used_mb": 4096,
            "gpu_memory_total_mb": 24576,
            "gpu_temperature_celsius": 70,
        },
    )
    assert metric.status_code == 200
    assert metric.json()["metric_id"] == 1

    latest = control_plane_client.get("/nodes/1").json()["latest_metric"]
    assert latest["cpu_percent"] == 25
    assert latest["gpu_percent"] == 55
