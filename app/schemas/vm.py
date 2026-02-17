"""
Pydantic schemas for VM API request/response validation.

Separating request schemas (what the client sends) from response schemas
(what we return) keeps the API contract clean and explicit.
"""

from datetime import datetime
from pydantic import BaseModel, Field

from app.models.vm import VMStatus, RebootType


# ─── Request Schemas ────────────────────────────────────────


class VMCreateRequest(BaseModel):
    """Request body for creating a new VM."""

    name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Human-readable VM name",
        examples=["web-server-01"],
    )
    image_id: str = Field(
        ...,
        description="ID of the boot image (e.g., Ubuntu 22.04)",
        examples=["ubuntu-22.04"],
    )
    flavor_id: str = Field(
        ...,
        description="Instance type / flavor (e.g., m1.medium)",
        examples=["m1.medium"],
    )
    network_id: str = Field(
        default="default",
        description="Network to attach the VM to",
        examples=["private-net"],
    )
    key_name: str | None = Field(
        default=None,
        description="SSH keypair name for access",
        examples=["my-keypair"],
    )
    security_groups: list[str] = Field(
        default=["default"],
        description="Security groups to assign",
    )
    user_data: str | None = Field(
        default=None,
        description="Cloud-init user data (base64 encoded)",
    )
    metadata: dict[str, str] = Field(
        default_factory=dict,
        description="Key-value metadata tags",
        examples=[{"environment": "staging"}],
    )


class VMRebootRequest(BaseModel):
    """Request body for rebooting a VM."""

    reboot_type: RebootType = Field(
        default=RebootType.SOFT,
        description="Type of reboot: SOFT (graceful) or HARD (forced)",
    )


class VMResizeRequest(BaseModel):
    """Request body for resizing a VM."""

    flavor_id: str = Field(
        ...,
        description="Target flavor for the resize",
        examples=["m1.large"],
    )


class VMSnapshotRequest(BaseModel):
    """Request body for creating a VM snapshot."""

    snapshot_name: str = Field(
        ...,
        min_length=1,
        max_length=255,
        description="Name for the snapshot",
        examples=["before-upgrade-2026-02-16"],
    )


# ─── Response Schemas ───────────────────────────────────────


class VMResponse(BaseModel):
    """Full VM representation returned by the API."""

    id: str = Field(description="Unique VM identifier")
    name: str = Field(description="VM name")
    status: VMStatus = Field(description="Current VM state")
    image_id: str = Field(description="Boot image ID")
    flavor_id: str = Field(description="Instance flavor")
    network_id: str = Field(description="Attached network")
    key_name: str | None = Field(description="SSH keypair name")
    security_groups: list[str] = Field(description="Security groups")
    addresses: dict = Field(description="Network addresses")
    metadata: dict[str, str] = Field(description="Metadata tags")
    created_at: datetime = Field(description="Creation timestamp")
    updated_at: datetime = Field(description="Last update timestamp")
    task_state: str | None = Field(
        default=None,
        description="Current task (e.g., 'spawning', 'rebooting')",
    )

    model_config = {"from_attributes": True}


class VMListResponse(BaseModel):
    """Paginated list of VMs."""

    vms: list[VMResponse]
    total: int = Field(description="Total matching VMs")
    limit: int = Field(description="Page size")
    offset: int = Field(description="Page offset")


class VMActionResponse(BaseModel):
    """Response for VM lifecycle actions."""

    id: str
    status: VMStatus
    message: str
    previous_status: VMStatus | None = None


class VMConsoleResponse(BaseModel):
    """VNC console URL response."""

    id: str
    console_type: str = "novnc"
    url: str


class SnapshotResponse(BaseModel):
    """Snapshot creation response."""

    vm_id: str
    snapshot_id: str
    snapshot_name: str
    status: str = "creating"
    created_at: datetime


class ErrorResponse(BaseModel):
    """Standard error response body."""

    error: str
    detail: str
    status_code: int


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "healthy"
    version: str
    environment: str
    provider: str
