from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

from src.core.task_models import TaskAction


class ReconciliationOutcome(Enum):
    COMPLETED = "completed"
    NOT_COMPLETED = "not_completed"
    UNKNOWN = "unknown"


@dataclass(frozen=True)
class ReconciliationResult:
    outcome: ReconciliationOutcome
    evidence: str
    reason: str | None = None


class RobotStateReconciler(ABC):
    """Interface for verifying the physical outcome of robot actions."""

    @abstractmethod
    def reconcile(
        self,
        action: TaskAction,
    ) -> ReconciliationResult:
        """Determine the physical outcome using reliable state evidence."""
        raise NotImplementedError


class UnknownStateReconciler(RobotStateReconciler):
    """Safe fallback when no physical-state source is available."""

    def reconcile(
        self,
        action: TaskAction,
    ) -> ReconciliationResult:
        return ReconciliationResult(
            outcome=ReconciliationOutcome.UNKNOWN,
            evidence="No reliable robot-state evidence is available.",
            reason=(
                f"The physical outcome of action "
                f"'{action.action_id}' could not be verified."
            ),
        )
