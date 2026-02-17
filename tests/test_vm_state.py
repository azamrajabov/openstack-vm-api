"""Unit tests for VM state machine logic."""

import pytest

from app.models.vm import VMStatus, VMAction, can_transition, get_target_status


class TestStateMachine:
    """Test valid and invalid VM state transitions."""

    def test_start_from_shutoff(self):
        assert can_transition(VMStatus.SHUTOFF, VMAction.START)
        assert get_target_status(VMStatus.SHUTOFF, VMAction.START) == VMStatus.ACTIVE

    def test_start_from_active_invalid(self):
        assert not can_transition(VMStatus.ACTIVE, VMAction.START)

    def test_stop_from_active(self):
        assert can_transition(VMStatus.ACTIVE, VMAction.STOP)
        assert get_target_status(VMStatus.ACTIVE, VMAction.STOP) == VMStatus.SHUTOFF

    def test_stop_from_shutoff_invalid(self):
        assert not can_transition(VMStatus.SHUTOFF, VMAction.STOP)

    def test_reboot_from_active(self):
        assert can_transition(VMStatus.ACTIVE, VMAction.REBOOT)
        assert get_target_status(VMStatus.ACTIVE, VMAction.REBOOT) == VMStatus.REBOOTING

    def test_reboot_from_shutoff_invalid(self):
        assert not can_transition(VMStatus.SHUTOFF, VMAction.REBOOT)

    def test_resize_from_active(self):
        assert can_transition(VMStatus.ACTIVE, VMAction.RESIZE)

    def test_resize_from_shutoff(self):
        assert can_transition(VMStatus.SHUTOFF, VMAction.RESIZE)

    def test_snapshot_from_active(self):
        assert can_transition(VMStatus.ACTIVE, VMAction.SNAPSHOT)

    def test_delete_from_any_valid_state(self):
        deletable = [
            VMStatus.ACTIVE,
            VMStatus.SHUTOFF,
            VMStatus.ERROR,
            VMStatus.PAUSED,
            VMStatus.SUSPENDED,
            VMStatus.BUILDING,
        ]
        for status in deletable:
            assert can_transition(status, VMAction.DELETE), (
                f"Should be able to delete from {status}"
            )

    def test_delete_from_deleted_invalid(self):
        assert not can_transition(VMStatus.DELETED, VMAction.DELETE)

    def test_pause_unpause_cycle(self):
        assert can_transition(VMStatus.ACTIVE, VMAction.PAUSE)
        assert get_target_status(VMStatus.ACTIVE, VMAction.PAUSE) == VMStatus.PAUSED
        assert can_transition(VMStatus.PAUSED, VMAction.UNPAUSE)
        assert get_target_status(VMStatus.PAUSED, VMAction.UNPAUSE) == VMStatus.ACTIVE

    def test_suspend_resume_cycle(self):
        assert can_transition(VMStatus.ACTIVE, VMAction.SUSPEND)
        assert can_transition(VMStatus.SUSPENDED, VMAction.RESUME)

    def test_invalid_transition_returns_none(self):
        assert get_target_status(VMStatus.BUILDING, VMAction.START) is None
