from typing import Protocol, runtime_checkable

from src.core.task_models import TaskAction


@runtime_checkable
class RobotExecutionResult(Protocol):
    @property
    def succeeded(self) -> bool:
        ...

    @property
    def message(self) -> str:
        ...


@runtime_checkable
class RobotAdapter(Protocol):
    @property
    def robot_id(self) -> str:
        ...

    def execute(self, action: TaskAction) -> RobotExecutionResult:
        ...
