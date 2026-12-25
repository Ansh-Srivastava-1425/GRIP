from src.core.task_models import TaskAction, TaskStatus


class InvalidTaskTransitionError(ValueError):
    """Raised when an action attempts an invalid status transition."""


class TaskExecutionManager:
    """Controls the lifecycle of task actions."""

    ALLOWED_TRANSITIONS = {
        TaskStatus.PENDING: {
            TaskStatus.VALIDATED,
            TaskStatus.BLOCKED,
        },
        TaskStatus.VALIDATED: {TaskStatus.EXECUTING},
        TaskStatus.EXECUTING: {
            TaskStatus.COMPLETED,
            TaskStatus.FAILED,
            TaskStatus.INTERRUPTED,
        },
    }

    def transition_action(
        self,
        action: TaskAction,
        new_status: TaskStatus,
    ) -> None:
        allowed_statuses = self.ALLOWED_TRANSITIONS.get(
            action.status,
            set(),
        )

        if new_status not in allowed_statuses:
            raise InvalidTaskTransitionError(
                f"Cannot change action from "
                f"{action.status.value} to {new_status.value}."
            )

        action.status = new_status
