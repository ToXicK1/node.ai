def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "telemetry-agent"}


def test_node_info(client):
    response = client.get("/node/info")

    assert response.status_code == 200
    payload = response.json()
    assert payload["hostname"]
    assert payload["cpu_count"] >= 0


def test_latest_metrics_empty(client):
    response = client.get("/metrics/latest")

    assert response.status_code == 200
    assert response.json() is None
