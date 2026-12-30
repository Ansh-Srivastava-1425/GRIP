import pytest

from src.core.robot_state_reconciler import (
    ReconciliationOutcome,
    ReconciliationResult,
    RobotStateReconciler,
    UnknownStateReconciler,
)
from src.core.task_models import TaskAction


def test_unknown_reconciler_returns_unknown_outcome():
    action = TaskAction(
        action_id="action_001",
        capability="navigation",
        target="kitchen",
    )

    reconciler = UnknownStateReconciler()

    result = reconciler.reconcile(action)

    assert result.outcome == ReconciliationOutcome.UNKNOWN
    assert result.evidence == (
        "No reliable robot-state evidence is available."
    )
    assert "action_001" in result.reason


def test_reconciliation_result_is_immutable():
    result = ReconciliationResult(
        outcome=ReconciliationOutcome.COMPLETED,
        evidence="Robot position confirms arrival.",
    )

    with pytest.raises(AttributeError):
        result.outcome = ReconciliationOutcome.UNKNOWN

@pytest.mark.parametrize(
    "outcome",
    [None, "completed", "unknown", 123],
)
def test_reconciliation_result_rejects_invalid_outcome(outcome):
    with pytest.raises(ValueError, match="valid ReconciliationOutcome"):
        ReconciliationResult(
            outcome=outcome,
            evidence="Robot state inspected.",
        )


@pytest.mark.parametrize(
    "evidence",
    ["", "   ", "\n\t", None, 123],
)
def test_reconciliation_result_rejects_invalid_evidence(evidence):
    with pytest.raises(ValueError, match="non-empty string"):
        ReconciliationResult(
            outcome=ReconciliationOutcome.UNKNOWN,
            evidence=evidence,
        )


@pytest.mark.parametrize(
    "reason",
    ["", "   ", "\n\t", 123],
)
def test_reconciliation_result_rejects_invalid_reason(reason):
    with pytest.raises(ValueError, match="Reason must be None"):
        ReconciliationResult(
            outcome=ReconciliationOutcome.UNKNOWN,
            evidence="Robot state inspected.",
            reason=reason,
        )


def test_reconciler_interface_cannot_be_instantiated_directly():
    with pytest.raises(TypeError):
        RobotStateReconciler()


def test_reconciliation_outcomes_have_expected_values():
    assert ReconciliationOutcome.COMPLETED.value == "completed"
    assert ReconciliationOutcome.NOT_COMPLETED.value == "not_completed"
    assert ReconciliationOutcome.UNKNOWN.value == "unknown"
