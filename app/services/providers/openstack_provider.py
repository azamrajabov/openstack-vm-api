"""
Real OpenStack compute provider using openstacksdk.

This is a stub implementation showing how the real provider would be
wired in. To use in production:

1. pip install openstacksdk
2. Set COMPUTE_PROVIDER=openstack
3. Configure OS_* environment variables

The interface is identical to MockComputeProvider, so the service
layer requires zero changes.
"""

from typing import Any

from app.services.providers.base import ComputeProvider


class OpenStackComputeProvider(ComputeProvider):
    """
    Production OpenStack provider using openstacksdk.

    NOTE: This is a structural stub. Each method shows the SDK calls
    that would be made. Uncomment and install openstacksdk to activate.
    """

    def __init__(
        self,
        auth_url: str,
        username: str,
        password: str,
        project_name: str,
        user_domain_name: str = "Default",
        project_domain_name: str = "Default",
        region_name: str = "RegionOne",
    ) -> None:
        self._auth_url = auth_url
        self._username = username
        self._password = password
        self._project_name = project_name
        # In production:
        # import openstack
        # self._conn = openstack.connect(
        #     auth_url=auth_url,
        #     username=username,
        #     password=password,
        #     project_name=project_name,
        #     user_domain_name=user_domain_name,
        #     project_domain_name=project_domain_name,
        #     region_name=region_name,
        # )

    async def create_vm(self, params: dict[str, Any]) -> dict[str, Any]:
        # server = self._conn.compute.create_server(
        #     name=params["name"],
        #     image_id=params["image_id"],
        #     flavor_id=params["flavor_id"],
        #     networks=[{"uuid": params["network_id"]}],
        #     key_name=params.get("key_name"),
        #     security_groups=params.get("security_groups", []),
        #     user_data=params.get("user_data"),
        #     metadata=params.get("metadata", {}),
        # )
        # return self._server_to_dict(server)
        raise NotImplementedError("OpenStack provider not configured")

    async def get_vm(self, vm_id: str) -> dict[str, Any] | None:
        # server = self._conn.compute.find_server(vm_id)
        # return self._server_to_dict(server) if server else None
        raise NotImplementedError("OpenStack provider not configured")

    async def list_vms(
        self,
        status: str | None = None,
        name: str | None = None,
        limit: int = 20,
        offset: int = 0,
    ) -> tuple[list[dict[str, Any]], int]:
        # servers = list(self._conn.compute.servers(
        #     status=status, name=name, limit=limit, marker=offset
        # ))
        # return [self._server_to_dict(s) for s in servers], len(servers)
        raise NotImplementedError("OpenStack provider not configured")

    async def start_vm(self, vm_id: str) -> dict[str, Any]:
        # self._conn.compute.start_server(vm_id)
        # return await self.get_vm(vm_id)
        raise NotImplementedError("OpenStack provider not configured")

    async def stop_vm(self, vm_id: str) -> dict[str, Any]:
        # self._conn.compute.stop_server(vm_id)
        # return await self.get_vm(vm_id)
        raise NotImplementedError("OpenStack provider not configured")

    async def reboot_vm(
        self, vm_id: str, reboot_type: str = "SOFT"
    ) -> dict[str, Any]:
        # self._conn.compute.reboot_server(vm_id, reboot_type)
        # return await self.get_vm(vm_id)
        raise NotImplementedError("OpenStack provider not configured")

    async def resize_vm(
        self, vm_id: str, flavor_id: str
    ) -> dict[str, Any]:
        # self._conn.compute.resize_server(vm_id, flavor_id)
        # return await self.get_vm(vm_id)
        raise NotImplementedError("OpenStack provider not configured")

    async def snapshot_vm(
        self, vm_id: str, snapshot_name: str
    ) -> dict[str, Any]:
        # image = self._conn.compute.create_server_image(
        #     vm_id, snapshot_name
        # )
        # return {"vm_id": vm_id, "snapshot_id": image.id, ...}
        raise NotImplementedError("OpenStack provider not configured")

    async def delete_vm(self, vm_id: str) -> bool:
        # self._conn.compute.delete_server(vm_id)
        # return True
        raise NotImplementedError("OpenStack provider not configured")

    async def get_console(self, vm_id: str) -> dict[str, Any]:
        # console = self._conn.compute.create_console(
        #     vm_id, console_type="novnc"
        # )
        # return {"id": vm_id, "console_type": "novnc", "url": console.url}
        raise NotImplementedError("OpenStack provider not configured")
