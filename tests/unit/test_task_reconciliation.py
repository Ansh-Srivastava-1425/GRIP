import pytest

from src.core.robot_state_reconciler import (
    ReconciliationOutcome,
    ReconciliationResult,
    RobotStateReconciler,
)
from src.core.task_models import TaskAction, TaskStatus
from src.core.task_orchestrator import TaskOrchestrator


class FakeReconciler(RobotStateReconciler):
    def __init__(self, result):
        self.result = result
        self.calls = []

    def reconcile(self, action):
        self.calls.append(action.action_id)
        return self.result


def create_interrupted_action():
    return TaskAction(
        action_id="action_001",
        capability="navigation",
        target="kitchen",
        status=TaskStatus.INTERRUPTED,
        failure_reason="Robot communication lost.",
    )


@pytest.mark.parametrize(
    "outcome",
    [
        ReconciliationOutcome.COMPLETED,
        ReconciliationOutcome.NOT_COMPLETED,
        ReconciliationOutcome.UNKNOWN,
    ],
)
def test_reconciliation_preserves_interrupted_status(outcome):
    action = create_interrupted_action()

    result = ReconciliationResult(
        outcome=outcome,
        evidence="Test evidence.",
    )

    reconciler = FakeReconciler(result)
    orchestrator = TaskOrchestrator(reconciler=reconciler)

    returned_result = orchestrator.reconcile_interrupted_action(action)

    assert returned_result is result
    assert action.status == TaskStatus.INTERRUPTED
    assert action.failure_reason == "Robot communication lost."
    assert reconciler.calls == ["action_001"]

    assert (
        orchestrator.reconciliation_results["action_001"]
        is result
    )


def test_default_reconciler_returns_unknown():
    action = create_interrupted_action()

    orchestrator = TaskOrchestrator()

    result = orchestrator.reconcile_interrupted_action(action)

    assert result.outcome == ReconciliationOutcome.UNKNOWN
    assert action.status == TaskStatus.INTERRUPTED
    assert orchestrator.reconciliation_results["action_001"] == result


@pytest.mark.parametrize(
    "status",
    [
        TaskStatus.PENDING,
        TaskStatus.VALIDATED,
        TaskStatus.EXECUTING,
        TaskStatus.COMPLETED,
        TaskStatus.FAILED,
        TaskStatus.BLOCKED,
    ],
)
def test_reconciliation_rejects_non_interrupted_actions(status):
    action = TaskAction(
        action_id="action_002",
        capability="navigation",
        target="kitchen",
        status=status,
    )

    orchestrator = TaskOrchestrator()

    with pytest.raises(
        ValueError,
        match="Only interrupted actions can be reconciled",
    ):
        orchestrator.reconcile_interrupted_action(action)

    assert action.status == status
    assert orchestrator.reconciliation_results == {}


def test_reconciliation_rejects_invalid_reconciler_result():
    class InvalidReconciler:
        def reconcile(self, action):
            return "completed"

    action = create_interrupted_action()

    orchestrator = TaskOrchestrator(
        reconciler=InvalidReconciler()
    )

    with pytest.raises(
        TypeError,
        match="Reconciler must return a ReconciliationResult",
    ):
        orchestrator.reconcile_interrupted_action(action)

    assert action.status == TaskStatus.INTERRUPTED
    assert orchestrator.reconciliation_results == {}


def test_reconciliation_does_not_retry_action():
    action = create_interrupted_action()

    result = ReconciliationResult(
        outcome=ReconciliationOutcome.NOT_COMPLETED,
        evidence="Robot position confirms it did not reach the kitchen.",
    )

    reconciler = FakeReconciler(result)
    orchestrator = TaskOrchestrator(reconciler=reconciler)

    orchestrator.reconcile_interrupted_action(action)

    assert reconciler.calls == ["action_001"]
    assert action.status == TaskStatus.INTERRUPTED
