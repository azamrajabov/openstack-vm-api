"""
VM domain model and state machine.

Defines valid VM states and allowed transitions, mirroring
OpenStack Nova's server status lifecycle.
"""

from enum import Enum


class VMStatus(str, Enum):
    """VM lifecycle states (mirrors OpenStack Nova statuses)."""

    BUILDING = "BUILDING"
    ACTIVE = "ACTIVE"
    SHUTOFF = "SHUTOFF"
    PAUSED = "PAUSED"
    SUSPENDED = "SUSPENDED"
    RESCUED = "RESCUED"
    RESIZING = "RESIZING"
    VERIFY_RESIZE = "VERIFY_RESIZE"
    REBOOTING = "REBOOTING"
    SNAPSHOTTING = "SNAPSHOTTING"
    DELETED = "DELETED"
    ERROR = "ERROR"


class VMAction(str, Enum):
    """Actions that can be performed on a VM."""

    START = "start"
    STOP = "stop"
    REBOOT = "reboot"
    RESIZE = "resize"
    SNAPSHOT = "snapshot"
    DELETE = "delete"
    PAUSE = "pause"
    UNPAUSE = "unpause"
    SUSPEND = "suspend"
    RESUME = "resume"


class RebootType(str, Enum):
    """Type of reboot operation."""

    SOFT = "SOFT"
    HARD = "HARD"


# State machine: maps (current_status, action) → target_status
# This enforces valid transitions and prevents inconsistent states.
VALID_TRANSITIONS: dict[tuple[VMStatus, VMAction], VMStatus] = {
    # Start: only from SHUTOFF
    (VMStatus.SHUTOFF, VMAction.START): VMStatus.ACTIVE,
    # Stop: from ACTIVE, REBOOTING, or ERROR
    (VMStatus.ACTIVE, VMAction.STOP): VMStatus.SHUTOFF,
    (VMStatus.REBOOTING, VMAction.STOP): VMStatus.SHUTOFF,
    (VMStatus.ERROR, VMAction.STOP): VMStatus.SHUTOFF,
    # Reboot: from ACTIVE or ERROR
    (VMStatus.ACTIVE, VMAction.REBOOT): VMStatus.REBOOTING,
    (VMStatus.ERROR, VMAction.REBOOT): VMStatus.REBOOTING,
    # Resize: from ACTIVE or SHUTOFF
    (VMStatus.ACTIVE, VMAction.RESIZE): VMStatus.RESIZING,
    (VMStatus.SHUTOFF, VMAction.RESIZE): VMStatus.RESIZING,
    # Snapshot: from ACTIVE or SHUTOFF
    (VMStatus.ACTIVE, VMAction.SNAPSHOT): VMStatus.SNAPSHOTTING,
    (VMStatus.SHUTOFF, VMAction.SNAPSHOT): VMStatus.SNAPSHOTTING,
    # Pause/Unpause
    (VMStatus.ACTIVE, VMAction.PAUSE): VMStatus.PAUSED,
    (VMStatus.PAUSED, VMAction.UNPAUSE): VMStatus.ACTIVE,
    # Suspend/Resume
    (VMStatus.ACTIVE, VMAction.SUSPEND): VMStatus.SUSPENDED,
    (VMStatus.SUSPENDED, VMAction.RESUME): VMStatus.ACTIVE,
    # Delete: from any non-deleted state
    (VMStatus.ACTIVE, VMAction.DELETE): VMStatus.DELETED,
    (VMStatus.SHUTOFF, VMAction.DELETE): VMStatus.DELETED,
    (VMStatus.ERROR, VMAction.DELETE): VMStatus.DELETED,
    (VMStatus.PAUSED, VMAction.DELETE): VMStatus.DELETED,
    (VMStatus.SUSPENDED, VMAction.DELETE): VMStatus.DELETED,
    (VMStatus.BUILDING, VMAction.DELETE): VMStatus.DELETED,
}


def can_transition(current: VMStatus, action: VMAction) -> bool:
    """Check if a state transition is valid."""
    return (current, action) in VALID_TRANSITIONS


def get_target_status(current: VMStatus, action: VMAction) -> VMStatus | None:
    """Get the target status for a transition, or None if invalid."""
    return VALID_TRANSITIONS.get((current, action))
