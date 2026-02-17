"""
VM lifecycle management API routes.

All endpoints follow RESTful conventions:
- Nouns for resources (GET /vms, GET /vms/{id})
- POST for actions (POST /vms/{id}/start)
- Proper HTTP status codes (201 Created, 202 Accepted, 404 Not Found)
"""

from fastapi import APIRouter, Depends, Query, status

from app.api.dependencies import get_vm_service
from app.schemas.vm import (
    VMCreateRequest,
    VMRebootRequest,
    VMResizeRequest,
    VMSnapshotRequest,
    VMResponse,
    VMListResponse,
    VMActionResponse,
    VMConsoleResponse,
    SnapshotResponse,
)
from app.services.vm_service import VMService

router = APIRouter(prefix="/vms", tags=["Virtual Machines"])


@router.post(
    "",
    response_model=VMResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new VM",
    description="Provision a new virtual machine. Returns immediately with BUILDING status.",
)
async def create_vm(
    request: VMCreateRequest,
    service: VMService = Depends(get_vm_service),
) -> VMResponse:
    return await service.create_vm(request)


@router.get(
    "",
    response_model=VMListResponse,
    summary="List VMs",
    description="List all virtual machines with optional filtering and pagination.",
)
async def list_vms(
    status_filter: str | None = Query(
        None, alias="status", description="Filter by VM status"
    ),
    name: str | None = Query(
        None, description="Filter by name (substring match)"
    ),
    limit: int = Query(20, ge=1, le=100, description="Page size"),
    offset: int = Query(0, ge=0, description="Page offset"),
    service: VMService = Depends(get_vm_service),
) -> VMListResponse:
    return await service.list_vms(
        status=status_filter, name=name, limit=limit, offset=offset
    )


@router.get(
    "/{vm_id}",
    response_model=VMResponse,
    summary="Get VM details",
    description="Retrieve detailed information about a specific VM.",
)
async def get_vm(
    vm_id: str,
    service: VMService = Depends(get_vm_service),
) -> VMResponse:
    return await service.get_vm(vm_id)


@router.post(
    "/{vm_id}/start",
    response_model=VMActionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start a VM",
    description="Power on a stopped virtual machine.",
)
async def start_vm(
    vm_id: str,
    service: VMService = Depends(get_vm_service),
) -> VMActionResponse:
    return await service.start_vm(vm_id)


@router.post(
    "/{vm_id}/stop",
    response_model=VMActionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Stop a VM",
    description="Gracefully shut down a running virtual machine.",
)
async def stop_vm(
    vm_id: str,
    service: VMService = Depends(get_vm_service),
) -> VMActionResponse:
    return await service.stop_vm(vm_id)


@router.post(
    "/{vm_id}/reboot",
    response_model=VMActionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Reboot a VM",
    description="Reboot a running VM. Supports SOFT (graceful) and HARD (forced) reboots.",
)
async def reboot_vm(
    vm_id: str,
    request: VMRebootRequest = VMRebootRequest(),
    service: VMService = Depends(get_vm_service),
) -> VMActionResponse:
    return await service.reboot_vm(vm_id, request)


@router.post(
    "/{vm_id}/resize",
    response_model=VMActionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Resize a VM",
    description="Change the flavor (CPU/RAM/disk) of a virtual machine.",
)
async def resize_vm(
    vm_id: str,
    request: VMResizeRequest,
    service: VMService = Depends(get_vm_service),
) -> VMActionResponse:
    return await service.resize_vm(vm_id, request)


@router.post(
    "/{vm_id}/snapshot",
    response_model=SnapshotResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Snapshot a VM",
    description="Create a point-in-time snapshot of a virtual machine.",
)
async def snapshot_vm(
    vm_id: str,
    request: VMSnapshotRequest,
    service: VMService = Depends(get_vm_service),
) -> SnapshotResponse:
    return await service.snapshot_vm(vm_id, request)


@router.delete(
    "/{vm_id}",
    response_model=VMActionResponse,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Delete a VM",
    description="Terminate and remove a virtual machine.",
)
async def delete_vm(
    vm_id: str,
    service: VMService = Depends(get_vm_service),
) -> VMActionResponse:
    return await service.delete_vm(vm_id)


@router.get(
    "/{vm_id}/console",
    response_model=VMConsoleResponse,
    summary="Get VM console",
    description="Get a VNC console URL for remote access to a VM.",
)
async def get_console(
    vm_id: str,
    service: VMService = Depends(get_vm_service),
) -> VMConsoleResponse:
    return await service.get_console(vm_id)
