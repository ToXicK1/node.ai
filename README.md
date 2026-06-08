# Infrastructure Telemetry Agent

Enterprise-grade telemetry agent MVP built with Python, FastAPI, SQLAlchemy, SQLite, and structured JSON logging.

## Features

- Background metrics collection every 5 seconds by default
- CPU, memory, disk, and network I/O telemetry via `psutil`
- NVIDIA GPU utilization, memory, and temperature via NVML when available
- SQLite persistence with SQLAlchemy models for nodes, metrics, and workloads
- REST APIs with automatic OpenAPI docs at `/docs` and `/openapi.json`
- Environment-variable-based configuration
- Dockerized runtime
- Unit tests with pytest

## Project Structure

```text
app/
  api/
    routes.py
  collectors/
    gpu.py
    system.py
  core/
    config.py
    logging.py
  database/
    base.py
    session.py
  models/
    metric.py
    node.py
    workload.py
  schemas/
    metrics.py
  services/
    metrics_service.py
    node_service.py
    scheduler.py
  main.py
tests/
Dockerfile
requirements.txt
README.md
```

## Configuration

All settings use the `TELEMETRY_` environment variable prefix.

| Variable | Default | Description |
| --- | --- | --- |
| `TELEMETRY_DATABASE_URL` | `sqlite:///./telemetry.db` | SQLAlchemy database URL |
| `TELEMETRY_COLLECTOR_ENABLED` | `true` | Enable background collector |
| `TELEMETRY_COLLECTOR_INTERVAL_SECONDS` | `5` | Collection interval in seconds |
| `TELEMETRY_LOG_LEVEL` | `INFO` | Logging level |
| `TELEMETRY_NODE_NAME` | system hostname | Optional node identifier override |

## Local Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload
```

On Windows PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`.

## API Endpoints

- `GET /health`
- `GET /metrics/latest`
- `GET /metrics/history?limit=100`
- `GET /metrics/history?start_time=2026-06-08T00:00:00Z&end_time=2026-06-08T23:59:59Z`
- `GET /node/info`

OpenAPI documentation is generated automatically:

- Swagger UI: `http://localhost:8000/docs`
- OpenAPI JSON: `http://localhost:8000/openapi.json`

## Docker

```bash
docker build -t telemetry-agent .
docker run --rm -p 8000:8000 -v telemetry-data:/app/data -e TELEMETRY_DATABASE_URL=sqlite:///./data/telemetry.db telemetry-agent
```

For NVIDIA GPU telemetry in containers, run with the NVIDIA container runtime configured on the host:

```bash
docker run --rm --gpus all -p 8000:8000 -v telemetry-data:/app/data -e TELEMETRY_DATABASE_URL=sqlite:///./data/telemetry.db telemetry-agent
```

## Tests

```bash
pytest
```

## Notes

- GPU fields are returned as `null` when NVML or an NVIDIA GPU is unavailable.
- SQLite is suitable for this MVP. For production fleet telemetry, point `TELEMETRY_DATABASE_URL` at a production database and add migrations.

# AI Infrastructure Control Plane

The repository includes a hardened, production-ready FastAPI control plane backend under `control_plane/`.

## Architecture Diagram

```mermaid
graph TD
    subgraph Host / Node
        Agent[Telemetry Agent]
    end

    subgraph Management Plane
        CP[Control Plane FastAPI]
        DB[(PostgreSQL Database)]
    end

    Agent -->|1. Register / Heartbeat / Metrics| CP
    CP -->|2. Relational Schema & State| DB
```

## Startup & Registration Sequence

```mermaid
sequenceDiagram
    participant Agent as Telemetry Agent
    participant CP as Control Plane
    participant DB as PostgreSQL
    
    Note over Agent: Start Collection
    Agent->>CP: POST /agents/register
    CP->>DB: Fetch or Create Agent (Unique Name)
    CP->>DB: Fetch or Create Node (Unique Hostname)
    CP->>DB: Commit updates (Version & Metadata)
    CP-->>Agent: 201 Created (agent_id, node_id)
    
    loop Heartbeat Interval
        Agent->>CP: POST /agents/heartbeat
        CP->>DB: Insert Heartbeat, update agent.last_seen_at
        CP-->>Agent: 200 OK (node_state: ONLINE/DEGRADED/OFFLINE)
    end

    loop Metrics Interval
        Agent->>CP: POST /agents/metrics
        CP->>DB: Insert Telemetry metrics
        CP-->>Agent: 200 OK
    end
```

## Control Plane Features

- **PostgreSQL Persistence Only**: The Control Plane enforces database connections to PostgreSQL (SQLite fallback is removed for production readiness).
- **Hardened Validation**: Pydantic models validate registrations (e.g. hostnames cannot be `""`, `"string"`, `"test"`, or `"localhost"`).
- **Data Integrity**: Enforces unique agent names and hostname constraints. Re-registration updates agent metadata/version and reuse node records instead of creating duplicates.
- **Auditing Timestamps**: Add `created_at` and `updated_at` timestamps on all telemetry records.
- **Request Correlation**: Thread-safe Request Correlation IDs are injected via middleware (`X-Correlation-ID`) and outputted in JSON logs.
- **Operational Health checks**: Proactively expose `/health`, `/health/database`, and `/health/readiness` endpoints.

## Control Plane Structure

```text
control_plane/
  api/
    routes.py           # API route handlers (including health checks)
  services/
    agent_service.py    # Business logic for registrations, heartbeats, and metrics
    fleet_service.py    # Fleet inventory status aggregation
    state.py            # Dynamic node status calculation
  repositories/
    agent_repository.py
    node_repository.py
    heartbeat_repository.py
    metric_repository.py
  models/               # SQLAlchemy models (Agent, Node, Heartbeat, Metric)
  database/
    session.py          # PostgreSQL session setup
  schemas/              # Pydantic validation schemas
  core/
    config.py           # Hardened Configuration Settings
    exceptions.py       # Decoupled Domain Exceptions
    logging.py          # Structured JSON Formatter
alembic/                # Database migrations
Dockerfile.control-plane
docker-compose.yml
```

## Configuration

All settings use the `CONTROL_PLANE_` environment variable prefix.

| Variable | Default | Description |
| --- | --- | --- |
| `CONTROL_PLANE_DATABASE_URL` | `postgresql+psycopg://control_plane:control_plane@postgres:5432/control_plane` | PostgreSQL connection string |
| `CONTROL_PLANE_LOG_LEVEL` | `INFO` | Logging level |
| `CONTROL_PLANE_OFFLINE_AFTER_SECONDS` | `30` | Heartbeat staleness threshold |
| `CONTROL_PLANE_DEGRADED_CPU_PERCENT` | `90` | CPU threshold for degraded state |
| `CONTROL_PLANE_DEGRADED_MEMORY_PERCENT` | `90` | Memory threshold for degraded state |
| `CONTROL_PLANE_DEGRADED_DISK_PERCENT` | `90` | Disk threshold for degraded state |
| `CONTROL_PLANE_DEGRADED_GPU_TEMPERATURE_CELSIUS` | `85` | GPU temperature threshold for degraded state |

## Running Locally

### 1. PostgreSQL Setup
Ensure PostgreSQL is running. If you have Docker, you can start a Postgres database with:
```bash
docker run --name nodeai-postgres-1 -e POSTGRES_DB=control_plane -e POSTGRES_USER=control_plane -e POSTGRES_PASSWORD=control_plane -p 5432:5432 -d postgres:16-alpine
```

### 2. Run migrations & start App
On Linux/macOS:
```bash
pip install -r requirements.txt
export CONTROL_PLANE_DATABASE_URL=postgresql+psycopg://control_plane:control_plane@localhost:5432/control_plane
alembic upgrade head
uvicorn control_plane.main:app --reload --port 8080
```

On Windows PowerShell:
```powershell
pip install -r requirements.txt
$env:CONTROL_PLANE_DATABASE_URL = "postgresql+psycopg://control_plane:control_plane@localhost:5432/control_plane"
alembic upgrade head
uvicorn control_plane.main:app --reload --port 8080
```

The API will be available at `http://localhost:8080`.

## Run With Docker Compose

To build and run both Postgres and the Control Plane together:
```bash
docker compose up --build
```

## API Endpoints & Examples

### Operational Checks
- `GET /health` (Status 200) -> `{"status": "healthy"}`
- `GET /health/database` (Status 200) -> `{"status": "healthy", "database": "connected"}`
- `GET /health/readiness` (Status 200) -> `{"status": "ready"}`

### Fleet Telemetry API
- `POST /agents/register` (Registers agent/node; fails with 422 if hostname is `"localhost"` or `"test"`)
- `POST /agents/heartbeat` (Sends node status, computes node state)
- `POST /agents/metrics` (Ingests telemetry)
- `GET /nodes` (Lists node statuses)
- `GET /nodes/{id}` (Node details)
- `GET /fleet/health` (Aggregates fleet status count)
- `GET /fleet/metrics` (Latest fleet metrics)

#### Example: Registering an Agent
```bash
curl -X POST http://localhost:8080/agents/register \
  -H "Content-Type: application/json" \
  -d '{
    "agent_name": "agent-us-east-1",
    "version": "1.0.0",
    "hostname": "k8s-node-01",
    "platform": "linux",
    "architecture": "x86_64",
    "cpu_count": 32,
    "gpu_count": 4,
    "metadata": {"rack": "12b"}
  }'
```

#### Example: Ingesting Metrics
```bash
curl -X POST http://localhost:8080/agents/metrics \
  -H "Content-Type: application/json" \
  -d '{
    "agent_id": 1,
    "node_id": 1,
    "cpu_percent": 85.2,
    "memory_percent": 64.0,
    "disk_percent": 41.5,
    "network_bytes_sent": 1048576,
    "network_bytes_recv": 2097152
  }'
```

## Troubleshooting Guide

### 1. Connection Refused to Postgres
If you get `psycopg.OperationalError: [Errno 11001] getaddrinfo failed` or similar connection refused error:
* Ensure PostgreSQL container is running: `docker ps`
* Make sure `CONTROL_PLANE_DATABASE_URL` is pointing to `localhost` (if running uvicorn/alembic locally on the host) and not `postgres` (which is only resolvable within Docker Network).

### 2. Startup fails with settings validation error
If startup logs mention setting validation error on `database_url`:
* Ensure the URL starts with `postgresql+psycopg://` or `postgresql://`. SQLite (`sqlite:///`) is NOT supported for the Control Plane.

### 3. Verification of logs and Request Tracking
* In case of failing API requests, inspect the response headers for `X-Correlation-ID`.
* You can grep JSON logs using the correlation ID to trace the lifespan of the request from middleware to SQL transactions.
