"""
Abstract base class for compute providers.

This defines the contract that any backend (Mock, OpenStack, AWS, etc.)
must implement. The service layer programs against this interface,
making the backend completely interchangeable.
"""

from abc import ABC, abstractmethod
from typing import Any


class ComputeProvider(ABC):
    """Abstract interface for VM compute operations."""

    @abstractmethod
    async def create_vm(self, params: dict[str, Any]) -> dict[str, Any]:
        """Create a new VM and return its initial state."""
        ...

    @abstractmethod
    async def get_vm(self, vm_id: str) -> dict[str, Any] | None:
        """Get a VM by ID. Returns None if not found."""
        ...

    @abstractmethod
    async def list_vms(
        self,
        status: str | None = None,
        name: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        """List VMs with optional filtering. Returns (vms, total_count)."""
        ...

    @abstractmethod
    async def start_vm(self, vm_id: str) -> dict[str, Any]:
        """Start (power on) a stopped VM."""
        ...

    @abstractmethod
    async def stop_vm(self, vm_id: str) -> dict[str, Any]:
        """Stop (power off) a running VM."""
        ...

    @abstractmethod
    async def reboot_vm(
        self, vm_id: str, reboot_type: str = "SOFT"
    ) -> dict[str, Any]:
        """Reboot a VM."""
        ...

    @abstractmethod
    async def resize_vm(
        self, vm_id: str, flavor_id: str
    ) -> dict[str, Any]:
        """Resize a VM to a new flavor."""
        ...

    @abstractmethod
    async def snapshot_vm(
        self, vm_id: str, snapshot_name: str
    ) -> dict[str, Any]:
        """Create a snapshot of a VM."""
        ...

    @abstractmethod
    async def delete_vm(self, vm_id: str) -> bool:
        """Delete a VM. Returns True if deleted."""
        ...

    @abstractmethod
    async def get_console(self, vm_id: str) -> dict[str, Any]:
        """Get VNC console URL for a VM."""
        ...
