from dataclasses import dataclass
from enum import Enum

from src.core.robot_state_reconciler import (
    ReconciliationOutcome,
    ReconciliationResult,
)
from src.core.task_models import TaskAction, TaskStatus


class RecoveryDecision(Enum):
    COMPLETION_REQUIRES_APPROVAL = "completion_requires_approval"
    RETRY_REQUIRES_APPROVAL = "retry_requires_approval"
    HUMAN_INTERVENTION = "human_intervention"


@dataclass(frozen=True)
class RecoveryContext:
    action: TaskAction
    reconciliation: ReconciliationResult
    prerequisites_satisfied: bool
    postconditions_verified: bool = False


@dataclass(frozen=True)
class RecoveryRecommendation:
    decision: RecoveryDecision
    reason: str
    requires_human_approval: bool


class RecoveryPolicyEngine:
    """Makes conservative recovery recommendations."""

    def evaluate(
        self,
        context: RecoveryContext,
    ) -> RecoveryRecommendation:

        if not isinstance(context, RecoveryContext):
            raise TypeError(
                "Expected a RecoveryContext instance."
            )

        if context.action.status != TaskStatus.INTERRUPTED:
            return RecoveryRecommendation(
                decision=RecoveryDecision.HUMAN_INTERVENTION,
                reason="Only interrupted actions can enter recovery.",
                requires_human_approval=True,
            )

        outcome = context.reconciliation.outcome

        if outcome == ReconciliationOutcome.UNKNOWN:
            return RecoveryRecommendation(
                decision=RecoveryDecision.HUMAN_INTERVENTION,
                reason="Physical action outcome remains unknown.",
                requires_human_approval=True,
            )

        if outcome == ReconciliationOutcome.COMPLETED:
            if context.postconditions_verified:
                return RecoveryRecommendation(
                    decision=RecoveryDecision.COMPLETION_REQUIRES_APPROVAL,
                    reason=(
                        "Postconditions are verified. "
                        "Human approval is required before finalizing "
                        "the action's execution state."
                    ),
                    requires_human_approval=True,
                )

            return RecoveryRecommendation(
                decision=RecoveryDecision.HUMAN_INTERVENTION,
                reason="Action completion lacks verified postconditions.",
                requires_human_approval=True,
            )

        if outcome == ReconciliationOutcome.NOT_COMPLETED:
            if not context.prerequisites_satisfied:
                return RecoveryRecommendation(
                    decision=RecoveryDecision.HUMAN_INTERVENTION,
                    reason="Action prerequisites are not satisfied.",
                    requires_human_approval=True,
                )

            return RecoveryRecommendation(
                decision=RecoveryDecision.RETRY_REQUIRES_APPROVAL,
                reason=(
                    "Action was not completed. "
                    "A retry requires explicit human approval."
                ),
                requires_human_approval=True,
            )

        return RecoveryRecommendation(
            decision=RecoveryDecision.HUMAN_INTERVENTION,
            reason="Unrecognized reconciliation outcome.",
            requires_human_approval=True,
        )