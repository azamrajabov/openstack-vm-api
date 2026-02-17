# Architecture & Design Document

## 1. Overview

This document describes the architecture, design decisions, and trade-offs made for the OpenStack VM Lifecycle Management API.

The system is a REST API that abstracts OpenStack Nova compute operations behind a clean, versioned interface. It is designed as a proof-of-concept that can be promoted to production with minimal changes.

---

## 2. Architecture Layers

### 2.1 API Layer (`app/api/`)

The API layer is responsible for HTTP concerns only: request parsing, response serialization, status codes, and routing. It delegates all business logic to the service layer.

**Why FastAPI?**

- **Native async/await** — Infrastructure APIs often involve waiting on remote calls (OpenStack SDK, database). Async enables high concurrency without threads.
- **Automatic OpenAPI documentation** — Swagger UI and ReDoc are generated from type hints and Pydantic models. This eliminates documentation drift.
- **Pydantic integration** — Request validation, response serialization, and schema generation from a single source of truth.
- **Performance** — FastAPI on Uvicorn is one of the fastest Python web frameworks, comparable to Go/Node.js for I/O-bound workloads.

### 2.2 Service Layer (`app/services/`)

The service layer contains business logic:

- **State machine enforcement** — Before any action is sent to the provider, the service validates the transition using the state machine. This catches invalid operations early with clear error messages.
- **Schema mapping** — Converts between provider dicts and Pydantic response models.
- **Error handling** — Raises typed exceptions that the API layer translates to HTTP status codes.

### 2.3 Provider Layer (`app/services/providers/`)

The provider layer implements the `ComputeProvider` abstract base class. This is the key architectural decision:

```
ComputeProvider (ABC)
├── MockComputeProvider   — In-memory, for PoC and tests
└── OpenStackComputeProvider — Real openstacksdk, for production
```

**Benefits:**
- Test the entire API stack without an OpenStack cluster
- Swap backends without touching API or service code
- Add new backends (AWS EC2, Azure, etc.) by implementing the interface

---

## 3. Domain Model

### 3.1 VM State Machine

The state machine mirrors OpenStack Nova's server status lifecycle. Valid transitions are defined as a dictionary mapping `(current_state, action) → target_state`.

```
                    ┌──────────┐
        ┌───────────│ BUILDING │───────────┐
        │           └─────┬────┘           │
        │ (delete)        │ (auto)         │
        ▼                 ▼                │
   ┌─────────┐      ┌─────────┐           │
   │ DELETED │◄─────│  ACTIVE │───┐       │
   └─────────┘      └────┬────┘   │       │
        ▲                 │        │       │
        │   ┌─────────────┼────┐   │       │
        │   │ stop   reboot│   │resize    │
        │   ▼              ▼   │   ▼       │
        │ ┌──────┐  ┌─────────┐│ ┌────────┐│
        ├─│SHUTOFF│  │REBOOTING││ │RESIZING││
        │ └──┬───┘  └─────────┘│ └────────┘│
        │    │ start            │           │
        │    └──────────────────┘           │
        │                                   │
        └───────────────────────────────────┘
```

**Why enforce at the service layer?** OpenStack itself enforces these transitions, but catching them early means:
1. Faster error responses (no round-trip to OpenStack)
2. Consistent behavior across providers (mock behaves like production)
3. Clear, actionable error messages

### 3.2 Data Flow

```
Client Request
    │
    ▼
[FastAPI Route] ─── validates request body (Pydantic)
    │
    ▼
[VMService] ─── validates state transition
    │             maps request to provider params
    ▼
[ComputeProvider] ─── executes operation
    │                  returns raw dict
    ▼
[VMService] ─── maps dict to response schema
    │
    ▼
[FastAPI Route] ─── serializes to JSON, sets status code
    │
    ▼
Client Response
```

---

## 4. Key Design Decisions

### 4.1 Actions as Sub-Resources (POST /vms/{id}/start)

We use `POST /vms/{id}/action` rather than `PATCH /vms/{id}` with a status field. This is the standard pattern for OpenStack APIs and provides:
- Explicit intent (start vs. stop vs. reboot)
- Different request bodies per action (reboot needs type, resize needs flavor)
- Better audit logging (action verbs in URL)

### 4.2 Async Operations with 202 Accepted

Long-running operations (create, resize, snapshot) return HTTP 202 immediately. The client can poll `GET /vms/{id}` to check when the operation completes. This prevents timeouts and follows cloud API conventions.

**Future enhancement:** Add a `/vms/{id}/actions` endpoint that returns action history with timestamps and status.

### 4.3 In-Memory Storage for PoC

The mock provider uses a Python dict as storage. This is intentional:
- Zero dependencies (no database to set up)
- Fast tests (no I/O)
- Clear upgrade path (add SQLAlchemy + PostgreSQL behind the same service interface)

### 4.4 Dependency Injection

FastAPI's `Depends()` mechanism wires singletons:

```python
@router.post("/vms")
async def create_vm(
    request: VMCreateRequest,
    service: VMService = Depends(get_vm_service),  # injected
)
```

This makes testing trivial — override the dependency with a test fixture.

### 4.5 Error Handling Strategy

Errors are modeled as a typed exception hierarchy:

| Exception | HTTP Code | When |
|-----------|-----------|------|
| `VMNotFoundException` | 404 | VM ID doesn't exist |
| `InvalidStateTransitionError` | 409 | Action conflicts with current state |
| `VMAlreadyExistsError` | 409 | Duplicate VM name |
| `ProviderError` | 502 | Backend failure |
| `ValidationError` | 422 | Business rule violation |

A global exception handler in `main.py` catches these and returns consistent JSON error responses.

---

## 5. Security Considerations

### Current PoC
- No authentication (acceptable for local PoC)
- CORS open to all origins

### Production Requirements
- **Authentication:** Integrate with OpenStack Keystone tokens or JWT
- **Authorization:** RBAC — project-scoped access (users can only manage their own VMs)
- **Rate Limiting:** Per-tenant rate limits to prevent abuse
- **Input Sanitization:** Pydantic handles this, but add additional checks for metadata values
- **Audit Logging:** Log all lifecycle actions with user identity, timestamp, and result
- **TLS:** Terminate at load balancer; enforce HTTPS redirects

---

## 6. Scalability & Production Readiness

### Horizontal Scaling
- FastAPI + Uvicorn supports multiple workers
- Stateless design — any instance can handle any request
- Add Redis for shared state if needed (e.g., rate limiting counters)

### Observability
- Structured logging with correlation IDs
- Prometheus `/metrics` endpoint
- OpenTelemetry traces for cross-service debugging
- Health check endpoint for load balancer probes

### Reliability
- Circuit breaker pattern for OpenStack API calls
- Retry with exponential backoff for transient failures
- Graceful degradation (return cached data if provider is down)

---

## 7. Trade-offs & Limitations

| Decision | Trade-off |
|----------|-----------|
| In-memory storage | Data lost on restart (acceptable for PoC) |
| Mock provider | No real OpenStack validation (intentional) |
| No auth | Insecure (acceptable for PoC, critical for prod) |
| Single process | No distributed task queue (add Celery for prod) |
| No database | No persistence, audit trail, or history |
| Sync state transitions | Mock simulates with `asyncio.sleep` |

---

## 8. SDLC Process Followed

1. **Requirements Analysis** — Identified core VM lifecycle operations from OpenStack Nova API
2. **API Design** — Defined endpoints, verbs, status codes, and schemas before coding
3. **Architecture** — Designed layered architecture with pluggable providers
4. **Implementation** — Built bottom-up: models → providers → services → routes
5. **Testing** — Unit tests (state machine), integration tests (API endpoints)
6. **Documentation** — README, architecture doc, inline docstrings, OpenAPI auto-docs
7. **CI/CD** — GitHub Actions pipeline for lint, test, and Docker build
8. **Review** — Code follows PEP 8, type hints throughout, consistent patterns
