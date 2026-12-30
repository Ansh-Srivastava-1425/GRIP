from types import MappingProxyType

from src.core.task_models import TaskAction, TaskStatus


class InvalidTaskTransitionError(ValueError):
    """Raised when an action attempts an invalid status transition."""


class TaskExecutionManager:
    """Controls the lifecycle of task actions."""

    ALLOWED_TRANSITIONS = MappingProxyType(
        {
            TaskStatus.PENDING: frozenset(
                {
                    TaskStatus.VALIDATED,
                    TaskStatus.BLOCKED,
                }
            ),
            TaskStatus.VALIDATED: frozenset(
                {TaskStatus.EXECUTING}
            ),
            TaskStatus.EXECUTING: frozenset(
                {
                    TaskStatus.COMPLETED,
                    TaskStatus.FAILED,
                    TaskStatus.INTERRUPTED,
                }
            ),
        }
    )

    def transition_action(
        self,
        action: TaskAction,
        new_status: TaskStatus,
    ) -> None:
        if not isinstance(action, TaskAction):
            raise InvalidTaskTransitionError(
                "Action must be a TaskAction instance."
            )

        if not isinstance(new_status, TaskStatus):
            raise InvalidTaskTransitionError(
                "New status must be a valid TaskStatus."
            )

        if not isinstance(action.status, TaskStatus):
            raise InvalidTaskTransitionError(
                "Action must have a valid current TaskStatus."
            )

        allowed_statuses = self.ALLOWED_TRANSITIONS.get(
            action.status,
            frozenset(),
        )

        if new_status not in allowed_statuses:
            raise InvalidTaskTransitionError(
                f"Cannot change action from "
                f"{action.status.value} to {new_status.value}."
            )

        action.status = new_status
