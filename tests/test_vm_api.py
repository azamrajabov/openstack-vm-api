"""API integration tests for VM endpoints."""

import asyncio
import pytest


pytestmark = pytest.mark.anyio


async def test_health_check(client):
    """Health endpoint returns 200 with expected fields."""
    resp = await client.get("/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "healthy"
    assert "version" in data
    assert "provider" in data


async def test_create_vm(client, sample_vm_payload):
    """POST /api/v1/vms creates a VM and returns 201."""
    resp = await client.post("/api/v1/vms", json=sample_vm_payload)
    assert resp.status_code == 201
    data = resp.json()
    assert data["name"] == "test-server-01"
    assert data["status"] == "BUILDING"
    assert data["image_id"] == "ubuntu-22.04"
    assert data["flavor_id"] == "m1.medium"
    assert "id" in data


async def test_create_vm_validation_error(client):
    """POST /api/v1/vms rejects invalid payload."""
    resp = await client.post("/api/v1/vms", json={"name": ""})
    assert resp.status_code == 422


async def test_list_vms_empty(client):
    """GET /api/v1/vms returns empty list when no VMs exist."""
    resp = await client.get("/api/v1/vms")
    assert resp.status_code == 200
    data = resp.json()
    assert data["vms"] == []
    assert data["total"] == 0


async def test_list_vms_with_data(client, sample_vm_payload):
    """GET /api/v1/vms returns created VMs."""
    await client.post("/api/v1/vms", json=sample_vm_payload)
    resp = await client.get("/api/v1/vms")
    assert resp.status_code == 200
    data = resp.json()
    assert data["total"] == 1
    assert len(data["vms"]) == 1


async def test_get_vm(client, sample_vm_payload):
    """GET /api/v1/vms/{id} returns VM details."""
    create_resp = await client.post("/api/v1/vms", json=sample_vm_payload)
    vm_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/vms/{vm_id}")
    assert resp.status_code == 200
    assert resp.json()["id"] == vm_id


async def test_get_vm_not_found(client):
    """GET /api/v1/vms/{id} returns 404 for missing VM."""
    resp = await client.get("/api/v1/vms/nonexistent")
    assert resp.status_code == 404


async def test_stop_active_vm(client, sample_vm_payload):
    """POST /api/v1/vms/{id}/stop on ACTIVE VM returns 202."""
    create_resp = await client.post("/api/v1/vms", json=sample_vm_payload)
    vm_id = create_resp.json()["id"]

    # Wait for VM to become ACTIVE
    await asyncio.sleep(2.5)

    resp = await client.post(f"/api/v1/vms/{vm_id}/stop")
    assert resp.status_code == 202
    data = resp.json()
    assert data["status"] == "SHUTOFF"
    assert data["previous_status"] == "ACTIVE"


async def test_start_stopped_vm(client, sample_vm_payload):
    """POST /api/v1/vms/{id}/start on SHUTOFF VM returns 202."""
    create_resp = await client.post("/api/v1/vms", json=sample_vm_payload)
    vm_id = create_resp.json()["id"]

    await asyncio.sleep(2.5)
    await client.post(f"/api/v1/vms/{vm_id}/stop")

    resp = await client.post(f"/api/v1/vms/{vm_id}/start")
    assert resp.status_code == 202
    assert resp.json()["status"] == "ACTIVE"


async def test_start_active_vm_fails(client, sample_vm_payload):
    """POST /api/v1/vms/{id}/start on ACTIVE VM returns 409."""
    create_resp = await client.post("/api/v1/vms", json=sample_vm_payload)
    vm_id = create_resp.json()["id"]

    await asyncio.sleep(2.5)

    resp = await client.post(f"/api/v1/vms/{vm_id}/start")
    assert resp.status_code == 409


async def test_reboot_vm(client, sample_vm_payload):
    """POST /api/v1/vms/{id}/reboot on ACTIVE VM returns 202."""
    create_resp = await client.post("/api/v1/vms", json=sample_vm_payload)
    vm_id = create_resp.json()["id"]

    await asyncio.sleep(2.5)

    resp = await client.post(
        f"/api/v1/vms/{vm_id}/reboot",
        json={"reboot_type": "SOFT"},
    )
    assert resp.status_code == 202
    assert resp.json()["message"] == "VM SOFT reboot initiated"


async def test_resize_vm(client, sample_vm_payload):
    """POST /api/v1/vms/{id}/resize changes flavor."""
    create_resp = await client.post("/api/v1/vms", json=sample_vm_payload)
    vm_id = create_resp.json()["id"]

    await asyncio.sleep(2.5)

    resp = await client.post(
        f"/api/v1/vms/{vm_id}/resize",
        json={"flavor_id": "m1.large"},
    )
    assert resp.status_code == 202


async def test_snapshot_vm(client, sample_vm_payload):
    """POST /api/v1/vms/{id}/snapshot creates snapshot."""
    create_resp = await client.post("/api/v1/vms", json=sample_vm_payload)
    vm_id = create_resp.json()["id"]

    await asyncio.sleep(2.5)

    resp = await client.post(
        f"/api/v1/vms/{vm_id}/snapshot",
        json={"snapshot_name": "test-snap"},
    )
    assert resp.status_code == 202
    data = resp.json()
    assert data["snapshot_name"] == "test-snap"
    assert "snapshot_id" in data


async def test_delete_vm(client, sample_vm_payload):
    """DELETE /api/v1/vms/{id} returns 202 and VM becomes unreachable."""
    create_resp = await client.post("/api/v1/vms", json=sample_vm_payload)
    vm_id = create_resp.json()["id"]

    await asyncio.sleep(2.5)

    resp = await client.delete(f"/api/v1/vms/{vm_id}")
    assert resp.status_code == 202
    assert resp.json()["status"] == "DELETED"

    # VM should no longer be accessible
    get_resp = await client.get(f"/api/v1/vms/{vm_id}")
    assert get_resp.status_code == 404


async def test_get_console(client, sample_vm_payload):
    """GET /api/v1/vms/{id}/console returns VNC URL."""
    create_resp = await client.post("/api/v1/vms", json=sample_vm_payload)
    vm_id = create_resp.json()["id"]

    resp = await client.get(f"/api/v1/vms/{vm_id}/console")
    assert resp.status_code == 200
    data = resp.json()
    assert data["console_type"] == "novnc"
    assert "url" in data


async def test_list_vms_pagination(client, sample_vm_payload):
    """GET /api/v1/vms respects limit and offset."""
    for i in range(5):
        payload = {**sample_vm_payload, "name": f"server-{i:02d}"}
        await client.post("/api/v1/vms", json=payload)

    resp = await client.get("/api/v1/vms?limit=2&offset=0")
    data = resp.json()
    assert len(data["vms"]) == 2
    assert data["total"] == 5

    resp2 = await client.get("/api/v1/vms?limit=2&offset=4")
    data2 = resp2.json()
    assert len(data2["vms"]) == 1


async def test_list_vms_filter_by_name(client, sample_vm_payload):
    """GET /api/v1/vms?name= filters by name substring."""
    await client.post(
        "/api/v1/vms",
        json={**sample_vm_payload, "name": "web-server"},
    )
    await client.post(
        "/api/v1/vms",
        json={**sample_vm_payload, "name": "db-server"},
    )

    resp = await client.get("/api/v1/vms?name=web")
    data = resp.json()
    assert data["total"] == 1
    assert data["vms"][0]["name"] == "web-server"
