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

    def __post_init__(self) -> None:
        if not isinstance(self.outcome, ReconciliationOutcome):
            raise ValueError(
                "Outcome must be a valid ReconciliationOutcome."
            )

        if not isinstance(self.evidence, str) or not self.evidence.strip():
            raise ValueError(
                "Evidence must be a non-empty string."
            )

        if self.reason is not None:
            if not isinstance(self.reason, str) or not self.reason.strip():
                raise ValueError(
                    "Reason must be None or a non-empty string."
                )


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