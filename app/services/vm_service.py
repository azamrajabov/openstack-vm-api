"""
VM Service — business logic layer.

Sits between the API routes and the compute provider.
Responsibilities:
- Validate state transitions before delegating to the provider
- Enforce business rules
- Map between schemas and provider data
"""

from datetime import datetime, timezone

from app.core.exceptions import (
    InvalidStateTransitionError,
    VMNotFoundException,
)
from app.core.logging_config import get_logger
from app.models.vm import VMAction, VMStatus, can_transition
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
from app.services.providers.base import ComputeProvider

logger = get_logger(__name__)


class VMService:
    """Business logic for VM lifecycle operations."""

    def __init__(self, provider: ComputeProvider) -> None:
        self._provider = provider

    # ─── Helpers ─────────────────────────────────────────

    async def _get_or_404(self, vm_id: str) -> dict:
        """Fetch a VM or raise 404."""
        vm = await self._provider.get_vm(vm_id)
        if vm is None:
            raise VMNotFoundException(vm_id)
        return vm

    def _to_response(self, vm: dict) -> VMResponse:
        """Convert provider dict to API response schema."""
        return VMResponse(
            id=vm["id"],
            name=vm["name"],
            status=VMStatus(vm["status"]),
            image_id=vm["image_id"],
            flavor_id=vm["flavor_id"],
            network_id=vm.get("network_id", "default"),
            key_name=vm.get("key_name"),
            security_groups=vm.get("security_groups", ["default"]),
            addresses=vm.get("addresses", {}),
            metadata=vm.get("metadata", {}),
            created_at=datetime.fromisoformat(vm["created_at"]),
            updated_at=datetime.fromisoformat(vm["updated_at"]),
            task_state=vm.get("task_state"),
        )

    def _validate_transition(
        self, vm: dict, action: VMAction
    ) -> VMStatus:
        """Validate and return the current status, or raise 409."""
        current = VMStatus(vm["status"])
        if not can_transition(current, action):
            raise InvalidStateTransitionError(
                vm_id=vm["id"],
                current_state=current.value,
                action=action.value,
            )
        return current

    # ─── CRUD ────────────────────────────────────────────

    async def create_vm(self, request: VMCreateRequest) -> VMResponse:
        """Create a new VM."""
        logger.info("Creating VM: %s", request.name)
        vm = await self._provider.create_vm(request.model_dump())
        return self._to_response(vm)

    async def get_vm(self, vm_id: str) -> VMResponse:
        """Get a single VM by ID."""
        vm = await self._get_or_404(vm_id)
        return self._to_response(vm)

    async def list_vms(
        self,
        status: str | None = None,
        name: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> VMListResponse:
        """List VMs with optional filtering and pagination."""
        vms, total = await self._provider.list_vms(
            status=status, name=name, limit=limit, offset=offset
        )
        return VMListResponse(
            vms=[self._to_response(v) for v in vms],
            total=total,
            limit=limit,
            offset=offset,
        )

    # ─── Lifecycle Actions ───────────────────────────────

    async def start_vm(self, vm_id: str) -> VMActionResponse:
        """Start a stopped VM."""
        vm = await self._get_or_404(vm_id)
        previous = self._validate_transition(vm, VMAction.START)
        updated = await self._provider.start_vm(vm_id)
        return VMActionResponse(
            id=vm_id,
            status=VMStatus(updated["status"]),
            message="VM start initiated",
            previous_status=previous,
        )

    async def stop_vm(self, vm_id: str) -> VMActionResponse:
        """Stop a running VM."""
        vm = await self._get_or_404(vm_id)
        previous = self._validate_transition(vm, VMAction.STOP)
        updated = await self._provider.stop_vm(vm_id)
        return VMActionResponse(
            id=vm_id,
            status=VMStatus(updated["status"]),
            message="VM stop initiated",
            previous_status=previous,
        )

    async def reboot_vm(
        self, vm_id: str, request: VMRebootRequest
    ) -> VMActionResponse:
        """Reboot a VM."""
        vm = await self._get_or_404(vm_id)
        previous = self._validate_transition(vm, VMAction.REBOOT)
        updated = await self._provider.reboot_vm(
            vm_id, request.reboot_type.value
        )
        return VMActionResponse(
            id=vm_id,
            status=VMStatus(updated["status"]),
            message=f"VM {request.reboot_type.value} reboot initiated",
            previous_status=previous,
        )

    async def resize_vm(
        self, vm_id: str, request: VMResizeRequest
    ) -> VMActionResponse:
        """Resize a VM to a new flavor."""
        vm = await self._get_or_404(vm_id)
        previous = self._validate_transition(vm, VMAction.RESIZE)
        updated = await self._provider.resize_vm(
            vm_id, request.flavor_id
        )
        return VMActionResponse(
            id=vm_id,
            status=VMStatus(updated["status"]),
            message=f"VM resize to {request.flavor_id} initiated",
            previous_status=previous,
        )

    async def snapshot_vm(
        self, vm_id: str, request: VMSnapshotRequest
    ) -> SnapshotResponse:
        """Create a snapshot of a VM."""
        vm = await self._get_or_404(vm_id)
        self._validate_transition(vm, VMAction.SNAPSHOT)
        snapshot = await self._provider.snapshot_vm(
            vm_id, request.snapshot_name
        )
        return SnapshotResponse(
            vm_id=snapshot["vm_id"],
            snapshot_id=snapshot["snapshot_id"],
            snapshot_name=snapshot["snapshot_name"],
            status=snapshot["status"],
            created_at=datetime.fromisoformat(snapshot["created_at"]),
        )

    async def delete_vm(self, vm_id: str) -> VMActionResponse:
        """Delete a VM."""
        vm = await self._get_or_404(vm_id)
        previous = self._validate_transition(vm, VMAction.DELETE)
        await self._provider.delete_vm(vm_id)
        return VMActionResponse(
            id=vm_id,
            status=VMStatus.DELETED,
            message="VM deletion initiated",
            previous_status=previous,
        )

    async def get_console(self, vm_id: str) -> VMConsoleResponse:
        """Get VNC console URL for a VM."""
        await self._get_or_404(vm_id)
        console = await self._provider.get_console(vm_id)
        return VMConsoleResponse(**console)
