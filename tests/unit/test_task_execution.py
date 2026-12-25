import pytest

from src.core.task_execution import (
    InvalidTaskTransitionError,
    TaskExecutionManager,
)

from src.core.task_models import TaskAction, TaskStatus


def test_valid_action_lifecycle():
    action = TaskAction(
        action_id="action_001",
        capability="object_detection",
        target="red_book",
    )

    manager = TaskExecutionManager()

    manager.transition_action(action, TaskStatus.VALIDATED)
    assert action.status == TaskStatus.VALIDATED

    manager.transition_action(action, TaskStatus.EXECUTING)
    assert action.status == TaskStatus.EXECUTING

    manager.transition_action(action, TaskStatus.COMPLETED)
    assert action.status == TaskStatus.COMPLETED


def test_action_can_fail_during_execution():
    action = TaskAction(
        action_id="action_002",
        capability="object_manipulation",
        target="red_book",
        status=TaskStatus.EXECUTING,
    )

    manager = TaskExecutionManager()

    manager.transition_action(action, TaskStatus.FAILED)

    assert action.status == TaskStatus.FAILED


def test_invalid_status_transition_is_rejected():
    action = TaskAction(
        action_id="action_003",
        capability="object_detection",
        target="red_book",
    )

    manager = TaskExecutionManager()

    with pytest.raises(InvalidTaskTransitionError):
        manager.transition_action(action, TaskStatus.COMPLETED)

    assert action.status == TaskStatus.PENDING

def test_pending_action_can_be_blocked():
    action = TaskAction(
        action_id="action_004",
        capability="object_manipulation",
        target="red_book",
    )

    manager = TaskExecutionManager()

    manager.transition_action(action, TaskStatus.BLOCKED)

    assert action.status == TaskStatus.BLOCKED

def test_action_can_be_interrupted_during_execution():
    action = TaskAction(
        action_id="action_005",
        capability="navigation",
        target="kitchen",
        status=TaskStatus.EXECUTING,
    )

    manager = TaskExecutionManager()
    manager.transition_action(action, TaskStatus.INTERRUPTED)

    assert action.status == TaskStatus.INTERRUPTED


def test_interrupted_action_cannot_be_restarted():
    action = TaskAction(
        action_id="action_006",
        capability="navigation",
        target="kitchen",
        status=TaskStatus.INTERRUPTED,
    )

    manager = TaskExecutionManager()

    with pytest.raises(InvalidTaskTransitionError):
        manager.transition_action(action, TaskStatus.PENDING)

    assert action.status == TaskStatus.INTERRUPTED
