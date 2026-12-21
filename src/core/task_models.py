
from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class TaskStatus(Enum):
    PENDING = "pending"
    VALIDATED = "validated"
    EXECUTING = "executing"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class TaskAction:
    action_id: str
    capability: str
    target: str
    parameters: dict[str, Any] = field(default_factory=dict)
    status: TaskStatus = TaskStatus.PENDING


@dataclass
class TaskPlan:
    task_id: str
    user_instruction: str
    actions: list[TaskAction] = field(default_factory=list)
    status: TaskStatus = TaskStatus.PENDING
