# OpenStack VM Lifecycle Management API

A production-ready REST API for managing OpenStack virtual machine lifecycle operations, built with **FastAPI** and **Python 3.11+**.

![Python](https://img.shields.io/badge/python-3.11+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.104+-green.svg)
![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Tests](https://img.shields.io/badge/tests-passing-brightgreen.svg)

---

## Table of Contents

- [Overview](#overview)
- [Architecture](#architecture)
- [Quick Start](#quick-start)
- [API Endpoints](#api-endpoints)
- [Project Structure](#project-structure)
- [Configuration](#configuration)
- [Testing](#testing)
- [Deployment](#deployment)
- [Design Decisions](#design-decisions)
- [Roadmap](#roadmap)

---

## Overview

This project provides a RESTful API layer over OpenStack Nova compute services for VM lifecycle management. It demonstrates:

- **Clean API Design** — RESTful conventions, proper HTTP verbs, status codes, and pagination
- **Layered Architecture** — Controller → Service → Provider separation of concerns
- **Production Patterns** — Async operations, idempotent actions, health checks, structured logging
- **Extensibility** — Pluggable backend (mock for PoC, real OpenStack SDK for production)
- **DevOps Ready** — Docker, CI/CD, environment-based config, comprehensive tests

### Supported VM Operations

| Operation | Method | Description |
|-----------|--------|-------------|
| Create VM | `POST /api/v1/vms` | Provision a new virtual machine |
| List VMs | `GET /api/v1/vms` | List all VMs with filtering & pagination |
| Get VM | `GET /api/v1/vms/{id}` | Get detailed VM information |
| Start VM | `POST /api/v1/vms/{id}/start` | Power on a stopped VM |
| Stop VM | `POST /api/v1/vms/{id}/stop` | Gracefully shut down a running VM |
| Reboot VM | `POST /api/v1/vms/{id}/reboot` | Reboot a running VM (soft/hard) |
| Resize VM | `POST /api/v1/vms/{id}/resize` | Change VM flavor/resources |
| Snapshot VM | `POST /api/v1/vms/{id}/snapshot` | Create a point-in-time snapshot |
| Delete VM | `DELETE /api/v1/vms/{id}` | Terminate and remove a VM |
| VM Console | `GET /api/v1/vms/{id}/console` | Get VNC console URL |

---

## Architecture

```
┌──────────────────────────────────────────────────────┐
│                    API Layer (FastAPI)                │
│  ┌──────────┐  ┌──────────┐  ┌────────────────────┐ │
│  │ VM Routes │  │  Health  │  │  Middleware         │ │
│  │ /api/v1/  │  │  /health │  │  (logging, errors)  │ │
│  └─────┬─────┘  └──────────┘  └────────────────────┘ │
│        │                                              │
│  ┌─────▼──────────────────────────────────────────┐  │
│  │              Service Layer                      │  │
│  │  VMService — business logic, validation,        │  │
│  │  state machine enforcement, async operations    │  │
│  └─────┬──────────────────────────────────────────┘  │
│        │                                              │
│  ┌─────▼──────────────────────────────────────────┐  │
│  │            Provider Layer (Pluggable)            │  │
│  │  ┌─────────────┐      ┌──────────────────┐     │  │
│  │  │ MockProvider │      │ OpenStackProvider│     │  │
│  │  │  (PoC/Test) │      │  (Production)    │     │  │
│  │  └─────────────┘      └──────────────────┘     │  │
│  └────────────────────────────────────────────────┘  │
└──────────────────────────────────────────────────────┘
```

### Key Design Principles

1. **Provider Pattern** — The compute backend is abstracted behind a `ComputeProvider` interface. The PoC ships with a `MockProvider` that simulates OpenStack behavior with realistic delays and state transitions. Swapping in the real `openstacksdk` requires zero changes to the API or service layers.

2. **State Machine** — VMs follow a strict state machine (`BUILDING → ACTIVE → SHUTOFF → DELETED`) that prevents invalid transitions (e.g., you cannot start an already-running VM).

3. **Async-First** — All endpoints are async. Long-running operations (create, resize) return immediately with a `202 Accepted` and a task reference.

4. **API Versioning** — Routes are prefixed with `/api/v1/` to support future breaking changes without disrupting clients.

---

## Quick Start

### Prerequisites

- Python 3.11+
- pip or Docker

### Option 1: Local Development

```bash
# Clone the repository
git clone https://github.com/<your-username>/openstack-vm-api.git
cd openstack-vm-api

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Install dependencies
pip install -r requirements.txt

# Run the application
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### Option 2: Docker

```bash
# Build and run
docker build -t openstack-vm-api .
docker run -p 8000:8000 openstack-vm-api

# Or with docker-compose
docker-compose up
```

### Verify It's Running

```bash
# Health check
curl http://localhost:8000/health

# Interactive API docs
open http://localhost:8000/docs
```

---

## API Endpoints

### Base URL: `http://localhost:8000/api/v1`

### Create a VM

```bash
curl -X POST http://localhost:8000/api/v1/vms \
  -H "Content-Type: application/json" \
  -d '{
    "name": "web-server-01",
    "image_id": "ubuntu-22.04",
    "flavor_id": "m1.medium",
    "network_id": "private-net",
    "key_name": "my-keypair",
    "metadata": {"environment": "staging", "team": "backend"}
  }'
```

**Response** `201 Created`:
```json
{
  "id": "vm-a1b2c3d4",
  "name": "web-server-01",
  "status": "BUILDING",
  "image_id": "ubuntu-22.04",
  "flavor_id": "m1.medium",
  "addresses": {},
  "created_at": "2026-02-16T12:00:00Z",
  "metadata": {"environment": "staging", "team": "backend"}
}
```

### List VMs (with filtering)

```bash
# List all
curl http://localhost:8000/api/v1/vms

# Filter by status
curl "http://localhost:8000/api/v1/vms?status=ACTIVE&limit=10&offset=0"

# Filter by name pattern
curl "http://localhost:8000/api/v1/vms?name=web-server"
```

### Lifecycle Actions

```bash
# Stop a VM
curl -X POST http://localhost:8000/api/v1/vms/{id}/stop

# Start a VM
curl -X POST http://localhost:8000/api/v1/vms/{id}/start

# Reboot (soft or hard)
curl -X POST http://localhost:8000/api/v1/vms/{id}/reboot \
  -H "Content-Type: application/json" \
  -d '{"reboot_type": "SOFT"}'

# Resize
curl -X POST http://localhost:8000/api/v1/vms/{id}/resize \
  -H "Content-Type: application/json" \
  -d '{"flavor_id": "m1.large"}'

# Snapshot
curl -X POST http://localhost:8000/api/v1/vms/{id}/snapshot \
  -H "Content-Type: application/json" \
  -d '{"snapshot_name": "before-upgrade-2026-02-16"}'

# Delete
curl -X DELETE http://localhost:8000/api/v1/vms/{id}
```

### Full API Reference

Interactive Swagger docs available at: `http://localhost:8000/docs`
ReDoc available at: `http://localhost:8000/redoc`

---

## Project Structure

```
openstack-vm-api/
├── app/
│   ├── __init__.py
│   ├── main.py                 # FastAPI application factory
│   ├── api/
│   │   ├── __init__.py
│   │   ├── routes_vms.py       # VM endpoint definitions
│   │   └── dependencies.py     # Dependency injection
│   ├── core/
│   │   ├── __init__.py
│   │   ├── config.py           # Settings & env config
│   │   ├── exceptions.py       # Custom exception hierarchy
│   │   └── logging_config.py   # Structured logging setup
│   ├── models/
│   │   ├── __init__.py
│   │   └── vm.py               # VM domain model & state machine
│   ├── schemas/
│   │   ├── __init__.py
│   │   └── vm.py               # Pydantic request/response schemas
│   └── services/
│       ├── __init__.py
│       ├── vm_service.py        # Business logic layer
│       └── providers/
│           ├── __init__.py
│           ├── base.py          # Abstract ComputeProvider interface
│           ├── mock_provider.py # In-memory mock for PoC
│           └── openstack_provider.py  # Real OpenStack SDK (stub)
├── tests/
│   ├── __init__.py
│   ├── conftest.py             # Shared fixtures
│   ├── test_vm_api.py          # API integration tests
│   ├── test_vm_service.py      # Service unit tests
│   └── test_vm_state.py        # State machine tests
├── docs/
│   └── ARCHITECTURE.md         # Detailed architecture writeup
├── .github/
│   └── workflows/
│       └── ci.yml              # GitHub Actions CI pipeline
├── .env.example                # Environment variable template
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── requirements-dev.txt
├── pyproject.toml
└── README.md
```

---

## Configuration

All configuration is managed via environment variables (12-factor app):

| Variable | Default | Description |
|----------|---------|-------------|
| `APP_ENV` | `development` | Environment (development/staging/production) |
| `APP_DEBUG` | `true` | Enable debug mode |
| `APP_HOST` | `0.0.0.0` | Bind host |
| `APP_PORT` | `8000` | Bind port |
| `COMPUTE_PROVIDER` | `mock` | Backend provider (`mock` or `openstack`) |
| `OS_AUTH_URL` | — | OpenStack Keystone auth URL |
| `OS_USERNAME` | — | OpenStack username |
| `OS_PASSWORD` | — | OpenStack password |
| `OS_PROJECT_NAME` | — | OpenStack project/tenant |
| `LOG_LEVEL` | `INFO` | Logging level |

Copy `.env.example` to `.env` and customize:
```bash
cp .env.example .env
```

---

## Testing

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run all tests
pytest

# Run with coverage
pytest --cov=app --cov-report=term-missing

# Run specific test file
pytest tests/test_vm_api.py -v

# Run only state machine tests
pytest tests/test_vm_state.py -v
```

---

## Deployment

### Docker (Recommended)

```bash
docker-compose up -d
```

### Manual

```bash
# Production server
uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
```

### Production Checklist

- [ ] Set `APP_ENV=production` and `APP_DEBUG=false`
- [ ] Configure real OpenStack credentials
- [ ] Set `COMPUTE_PROVIDER=openstack`
- [ ] Place behind a reverse proxy (nginx/ALB)
- [ ] Enable HTTPS/TLS termination
- [ ] Configure rate limiting
- [ ] Set up monitoring and alerting

---

## Design Decisions

See [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for the full writeup. Key highlights:

1. **FastAPI over Flask/Django** — Native async, auto-generated OpenAPI docs, Pydantic validation, and high performance. Perfect for an infrastructure API.

2. **Provider Abstraction** — Mock provider enables full development and testing without an OpenStack cluster. The interface contract guarantees the real provider is a drop-in replacement.

3. **State Machine Enforcement** — Invalid state transitions are rejected at the service layer before reaching the backend. This prevents inconsistent states and provides clear error messages.

4. **In-Memory Store for PoC** — No database dependency for the proof-of-concept. The architecture supports plugging in PostgreSQL/Redis when moving to production.

5. **Pydantic Schemas** — Separate request and response models ensure tight input validation and clean API contracts.

---

## Roadmap

### Phase 1 — Current PoC ✅
- [x] Core VM CRUD operations
- [x] State machine enforcement
- [x] Mock provider with realistic simulation
- [x] Input validation with Pydantic
- [x] Auto-generated OpenAPI docs
- [x] Unit and integration tests
- [x] Docker support
- [x] CI/CD pipeline

### Phase 2 — Production Hardening
- [ ] Real OpenStack SDK integration via `openstacksdk`
- [ ] PostgreSQL persistence layer (SQLAlchemy + Alembic migrations)
- [ ] Redis for caching and task queue
- [ ] Celery workers for async long-running operations
- [ ] JWT/Keystone authentication middleware
- [ ] RBAC (Role-Based Access Control)
- [ ] Rate limiting per tenant

### Phase 3 — Observability & Operations
- [ ] Prometheus metrics endpoint (`/metrics`)
- [ ] OpenTelemetry distributed tracing
- [ ] Structured JSON logging with correlation IDs
- [ ] Grafana dashboards
- [ ] PagerDuty/Slack alerting integration
- [ ] Audit logging for compliance

### Phase 4 — Advanced Features
- [ ] Bulk operations (batch create/delete)
- [ ] VM migration (live and cold)
- [ ] Security groups and firewall rules API
- [ ] Volume attachment management
- [ ] Floating IP management
- [ ] Server groups and affinity policies
- [ ] Webhook notifications for state changes
- [ ] Terraform provider compatibility layer

### Phase 5 — Platform
- [ ] Multi-region support
- [ ] Quota management per project
- [ ] Cost tracking and chargeback
- [ ] Self-service portal (React frontend)
- [ ] SDK generation (Python, Go, JS clients)

---

## License

MIT License — see [LICENSE](LICENSE) for details.
