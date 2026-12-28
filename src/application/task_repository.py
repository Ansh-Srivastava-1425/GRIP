from threading import RLock

from src.core.task_models import TaskPlan


class DuplicateTaskError(Exception):
    """Raised when a task ID is already registered."""


class TaskRepository:
    """Thread-safe in-memory repository for application-owned task plans."""

    def __init__(self) -> None:
        self._tasks: dict[str, TaskPlan] = {}
        self._lock = RLock()

    def add(self, plan: TaskPlan) -> None:
        """Register a task plan without taking ownership of its state."""
        if not isinstance(plan, TaskPlan):
            raise TypeError("plan must be a TaskPlan instance.")

        with self._lock:
            if plan.task_id in self._tasks:
                raise DuplicateTaskError(
                    f"Task '{plan.task_id}' is already registered."
                )

            self._tasks[plan.task_id] = plan

    def get(self, task_id: str) -> TaskPlan | None:
        """Return the original task plan, or None when it is not registered."""
        with self._lock:
            return self._tasks.get(task_id)

    def list_all(self) -> list[TaskPlan]:
        """Return a snapshot of registered task-plan references."""
        with self._lock:
            return list(self._tasks.values())

    def __len__(self) -> int:
        with self._lock:
            return len(self._tasks)
