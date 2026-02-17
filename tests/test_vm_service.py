"""Unit tests for VMService business logic."""

import pytest

from app.core.exceptions import VMNotFoundException, InvalidStateTransitionError
from app.schemas.vm import VMCreateRequest


pytestmark = pytest.mark.anyio


async def test_create_vm_service(vm_service):
    """Service creates a VM and returns response schema."""
    request = VMCreateRequest(
        name="svc-test",
        image_id="ubuntu-22.04",
        flavor_id="m1.small",
    )
    result = await vm_service.create_vm(request)
    assert result.name == "svc-test"
    assert result.status.value == "BUILDING"


async def test_get_nonexistent_vm_raises(vm_service):
    """Service raises VMNotFoundException for missing VM."""
    with pytest.raises(VMNotFoundException):
        await vm_service.get_vm("does-not-exist")


async def test_list_vms_returns_paginated(vm_service):
    """Service returns paginated list response."""
    request = VMCreateRequest(
        name="list-test",
        image_id="centos-9",
        flavor_id="m1.tiny",
    )
    await vm_service.create_vm(request)

    result = await vm_service.list_vms(limit=10, offset=0)
    assert result.total == 1
    assert len(result.vms) == 1
    assert result.limit == 10
    assert result.offset == 0


async def test_delete_building_vm(vm_service):
    """Service allows deleting a BUILDING VM."""
    request = VMCreateRequest(
        name="delete-me",
        image_id="ubuntu-22.04",
        flavor_id="m1.small",
    )
    vm = await vm_service.create_vm(request)
    result = await vm_service.delete_vm(vm.id)
    assert result.status.value == "DELETED"


async def test_stop_building_vm_fails(vm_service):
    """Service rejects stopping a BUILDING VM."""
    request = VMCreateRequest(
        name="building-vm",
        image_id="ubuntu-22.04",
        flavor_id="m1.small",
    )
    vm = await vm_service.create_vm(request)

    with pytest.raises(InvalidStateTransitionError):
        await vm_service.stop_vm(vm.id)
