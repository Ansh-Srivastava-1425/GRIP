from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class TaskStatus(Enum):
    PENDING = "pending"
    VALIDATED = "validated"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"
    BLOCKED = "blocked"
    INTERRUPTED = "interrupted"


@dataclass
class TaskAction:
    action_id: str
    capability: str
    target: str
    parameters: dict[str, Any] = field(default_factory=dict)
    status: TaskStatus = TaskStatus.PENDING
    failure_reason: str | None = None
    robot_id: str | None = None
    result_message: str | None = None


@dataclass
class TaskDependency:
    prerequisite_action_id: str
    dependent_action_id: str


@dataclass
class TaskGraph:
    actions: dict[str, TaskAction] = field(default_factory=dict)
    dependencies: list[TaskDependency] = field(default_factory=list)


@dataclass
class TaskPlan:
    task_id: str
    user_instruction: str
    graph: TaskGraph = field(default_factory=TaskGraph)
    status: TaskStatus = TaskStatus.PENDING

    @property
    def actions(self) -> list[TaskAction]:
        return list(self.graph.actions.values())


@dataclass
class PlanValidationIssue:
    code: str
    message: str
    action_id: str | None = None


@dataclass
class TaskFailureReport:
    task_id: str
    failed_action_id: str
    failure_reason: str
    blocked_action_ids: list[str] = field(default_factory=list)
    task_status: str = "incomplete"
