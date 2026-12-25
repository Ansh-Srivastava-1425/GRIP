import pytest

from src.core.recovery_policy import (
    RecoveryContext,
    RecoveryDecision,
    RecoveryPolicyEngine,
)
from src.core.robot_state_reconciler import (
    ReconciliationOutcome,
    ReconciliationResult,
)
from src.core.task_models import TaskAction, TaskStatus


def create_context(
    outcome,
    prerequisites_satisfied=True,
    postconditions_verified=False,
    status=TaskStatus.INTERRUPTED,
):
    action = TaskAction(
        action_id="action_001",
        capability="navigation",
        target="kitchen",
        status=status,
    )

    reconciliation = ReconciliationResult(
        outcome=outcome,
        evidence="Test evidence.",
    )

    return RecoveryContext(
        action=action,
        reconciliation=reconciliation,
        prerequisites_satisfied=prerequisites_satisfied,
        postconditions_verified=postconditions_verified,
    )


def test_unknown_outcome_requires_human_intervention():
    engine = RecoveryPolicyEngine()
    context = create_context(ReconciliationOutcome.UNKNOWN)

    result = engine.evaluate(context)

    assert result.decision == RecoveryDecision.HUMAN_INTERVENTION
    assert result.requires_human_approval is True


def test_completed_action_requires_verified_postconditions():
    engine = RecoveryPolicyEngine()
    context = create_context(
        ReconciliationOutcome.COMPLETED,
        postconditions_verified=False,
    )

    result = engine.evaluate(context)

    assert result.decision == RecoveryDecision.HUMAN_INTERVENTION


def test_verified_completion_requires_approval():
    engine = RecoveryPolicyEngine()
    context = create_context(
        ReconciliationOutcome.COMPLETED,
        postconditions_verified=True,
    )

    result = engine.evaluate(context)

    assert (
        result.decision
        == RecoveryDecision.COMPLETION_REQUIRES_APPROVAL
    )
    assert result.requires_human_approval is True


def test_not_completed_action_requires_approval_before_retry():
    engine = RecoveryPolicyEngine()
    context = create_context(ReconciliationOutcome.NOT_COMPLETED)

    result = engine.evaluate(context)

    assert result.decision == RecoveryDecision.RETRY_REQUIRES_APPROVAL
    assert result.requires_human_approval is True


def test_unsatisfied_prerequisites_block_retry():
    engine = RecoveryPolicyEngine()
    context = create_context(
        ReconciliationOutcome.NOT_COMPLETED,
        prerequisites_satisfied=False,
    )

    result = engine.evaluate(context)

    assert result.decision == RecoveryDecision.HUMAN_INTERVENTION


def test_non_interrupted_action_is_rejected_for_recovery():
    engine = RecoveryPolicyEngine()
    context = create_context(
        ReconciliationOutcome.NOT_COMPLETED,
        status=TaskStatus.COMPLETED,
    )

    result = engine.evaluate(context)

    assert result.decision == RecoveryDecision.HUMAN_INTERVENTION


def test_invalid_context_type_is_rejected():
    engine = RecoveryPolicyEngine()

    with pytest.raises(TypeError):
        engine.evaluate("invalid context")


def test_recovery_recommendation_does_not_change_action_status():
    engine = RecoveryPolicyEngine()
    context = create_context(ReconciliationOutcome.NOT_COMPLETED)

    engine.evaluate(context)

    assert context.action.status == TaskStatus.INTERRUPTED


def test_recovery_recommendations_are_immutable():
    engine = RecoveryPolicyEngine()
    context = create_context(ReconciliationOutcome.UNKNOWN)

    result = engine.evaluate(context)

    with pytest.raises(AttributeError):
        result.decision = RecoveryDecision.COMPLETION_REQUIRES_APPROVAL
