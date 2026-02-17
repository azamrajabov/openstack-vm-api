"""
Mock compute provider for development and testing.

Simulates OpenStack Nova behavior with:
- In-memory storage
- Realistic state transitions with simulated delays
- IP address assignment
- Snapshot creation
- Console URL generation

This allows full API testing without an OpenStack cluster.
"""

import asyncio
import uuid
from datetime import datetime, timezone
from typing import Any

from app.core.logging_config import get_logger
from app.models.vm import VMStatus
from app.services.providers.base import ComputeProvider

logger = get_logger(__name__)


class MockComputeProvider(ComputeProvider):
    """In-memory mock implementation of the compute provider."""

    def __init__(self) -> None:
        self._vms: dict[str, dict[str, Any]] = {}
        self._snapshots: dict[str, dict[str, Any]] = {}

    def _generate_id(self) -> str:
        return f"vm-{uuid.uuid4().hex[:8]}"

    def _generate_ip(self) -> str:
        import random

        return f"10.0.{random.randint(1, 254)}.{random.randint(2, 254)}"

    def _now(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    async def create_vm(self, params: dict[str, Any]) -> dict[str, Any]:
        vm_id = self._generate_id()
        now = self._now()

        vm = {
            "id": vm_id,
            "name": params["name"],
            "status": VMStatus.BUILDING.value,
            "image_id": params["image_id"],
            "flavor_id": params["flavor_id"],
            "network_id": params.get("network_id", "default"),
            "key_name": params.get("key_name"),
            "security_groups": params.get("security_groups", ["default"]),
            "addresses": {},
            "metadata": params.get("metadata", {}),
            "created_at": now,
            "updated_at": now,
            "task_state": "spawning",
        }

        self._vms[vm_id] = vm
        logger.info("Creating VM %s (%s)", vm_id, params["name"])

        # Simulate async build process
        asyncio.create_task(self._simulate_build(vm_id))

        return vm

    async def _simulate_build(self, vm_id: str) -> None:
        """Simulate the VM build process with a short delay."""
        await asyncio.sleep(2)  # Simulate provisioning
        if vm_id in self._vms:
            ip = self._generate_ip()
            self._vms[vm_id].update(
                {
                    "status": VMStatus.ACTIVE.value,
                    "task_state": None,
                    "addresses": {
                        "private": [
                            {"addr": ip, "version": 4, "type": "fixed"}
                        ]
                    },
                    "updated_at": self._now(),
                }
            )
            logger.info("VM %s is now ACTIVE (ip=%s)", vm_id, ip)

    async def get_vm(self, vm_id: str) -> dict[str, Any] | None:
        vm = self._vms.get(vm_id)
        if vm and vm["status"] == VMStatus.DELETED.value:
            return None
        return vm

    async def list_vms(
        self,
        status: str | None = None,
        name: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        vms = [
            v
            for v in self._vms.values()
            if v["status"] != VMStatus.DELETED.value
        ]

        # Apply filters
        if status:
            vms = [v for v in vms if v["status"] == status.upper()]
        if name:
            vms = [v for v in vms if name.lower() in v["name"].lower()]

        # Sort by created_at descending
        vms.sort(key=lambda v: v["created_at"], reverse=True)

        total = len(vms)
        paginated = vms[offset : offset + limit]
        return paginated, total

    async def start_vm(self, vm_id: str) -> dict[str, Any]:
        vm = self._vms[vm_id]
        vm["status"] = VMStatus.ACTIVE.value
        vm["task_state"] = None
        vm["updated_at"] = self._now()
        if not vm["addresses"]:
            vm["addresses"] = {
                "private": [
                    {"addr": self._generate_ip(), "version": 4, "type": "fixed"}
                ]
            }
        logger.info("VM %s started", vm_id)
        return vm

    async def stop_vm(self, vm_id: str) -> dict[str, Any]:
        vm = self._vms[vm_id]
        vm["status"] = VMStatus.SHUTOFF.value
        vm["task_state"] = None
        vm["updated_at"] = self._now()
        logger.info("VM %s stopped", vm_id)
        return vm

    async def reboot_vm(
        self, vm_id: str, reboot_type: str = "SOFT"
    ) -> dict[str, Any]:
        vm = self._vms[vm_id]
        vm["status"] = VMStatus.REBOOTING.value
        vm["task_state"] = "rebooting"
        vm["updated_at"] = self._now()
        logger.info("VM %s rebooting (%s)", vm_id, reboot_type)

        # Simulate reboot delay then return to ACTIVE
        asyncio.create_task(self._simulate_reboot(vm_id))
        return vm

    async def _simulate_reboot(self, vm_id: str) -> None:
        await asyncio.sleep(1)
        if vm_id in self._vms:
            self._vms[vm_id].update(
                {
                    "status": VMStatus.ACTIVE.value,
                    "task_state": None,
                    "updated_at": self._now(),
                }
            )

    async def resize_vm(
        self, vm_id: str, flavor_id: str
    ) -> dict[str, Any]:
        vm = self._vms[vm_id]
        vm["status"] = VMStatus.RESIZING.value
        vm["task_state"] = "resize_prep"
        vm["updated_at"] = self._now()
        logger.info("VM %s resizing to %s", vm_id, flavor_id)

        # Simulate resize then transition to ACTIVE with new flavor
        asyncio.create_task(self._simulate_resize(vm_id, flavor_id))
        return vm

    async def _simulate_resize(self, vm_id: str, flavor_id: str) -> None:
        await asyncio.sleep(3)
        if vm_id in self._vms:
            self._vms[vm_id].update(
                {
                    "status": VMStatus.ACTIVE.value,
                    "flavor_id": flavor_id,
                    "task_state": None,
                    "updated_at": self._now(),
                }
            )
            logger.info("VM %s resize complete (flavor=%s)", vm_id, flavor_id)

    async def snapshot_vm(
        self, vm_id: str, snapshot_name: str
    ) -> dict[str, Any]:
        snapshot_id = f"snap-{uuid.uuid4().hex[:8]}"
        now = self._now()

        snapshot = {
            "vm_id": vm_id,
            "snapshot_id": snapshot_id,
            "snapshot_name": snapshot_name,
            "status": "creating",
            "created_at": now,
        }
        self._snapshots[snapshot_id] = snapshot

        # Brief snapshotting state
        vm = self._vms[vm_id]
        original_status = vm["status"]
        vm["task_state"] = "image_snapshot"
        vm["updated_at"] = now

        asyncio.create_task(
            self._simulate_snapshot(vm_id, snapshot_id, original_status)
        )

        logger.info("Creating snapshot %s for VM %s", snapshot_id, vm_id)
        return snapshot

    async def _simulate_snapshot(
        self, vm_id: str, snapshot_id: str, restore_status: str
    ) -> None:
        await asyncio.sleep(2)
        if vm_id in self._vms:
            self._vms[vm_id]["task_state"] = None
            self._vms[vm_id]["updated_at"] = self._now()
        if snapshot_id in self._snapshots:
            self._snapshots[snapshot_id]["status"] = "active"

    async def delete_vm(self, vm_id: str) -> bool:
        if vm_id in self._vms:
            self._vms[vm_id]["status"] = VMStatus.DELETED.value
            self._vms[vm_id]["updated_at"] = self._now()
            logger.info("VM %s deleted", vm_id)
            return True
        return False

    async def get_console(self, vm_id: str) -> dict[str, Any]:
        return {
            "id": vm_id,
            "console_type": "novnc",
            "url": f"http://console.example.com/vnc_auto.html?token={uuid.uuid4().hex}",
        }
