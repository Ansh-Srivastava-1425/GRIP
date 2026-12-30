from src.ai.llm_task_interpreter import LLMTaskInterpreter
from src.application.task_repository import TaskRepository
from src.core.task_models import PlanValidationIssue, TaskPlan, TaskStatus
from src.core.task_planner import TaskPlanningEngine


class TaskValidationError(Exception):
    """Raised when an interpreted task plan fails validation."""

    def __init__(self, issues: list[PlanValidationIssue]):
        self.issues = list(issues)

        message = "; ".join(
            f"{issue.code}: {issue.message}"
            for issue in self.issues
        )

        super().__init__(f"Task plan validation failed: {message}")


class TaskService:
    """Coordinates AI interpretation, validation and task storage."""

    def __init__(
        self,
        interpreter: LLMTaskInterpreter,
        planner: TaskPlanningEngine,
        repository: TaskRepository,
    ):
        self.interpreter = interpreter
        self.planner = planner
        self.repository = repository

    def plan_task(self, instruction: str) -> TaskPlan:
        """Interpret, validate and store a natural-language task plan."""

        plan = self.interpreter.interpret(instruction)

        issues = self.planner.validate(plan)

        if issues:
            raise TaskValidationError(issues)

        # Store first so a failed registration cannot mark the plan validated.
        self.repository.add(plan)
        plan.status = TaskStatus.VALIDATED

        return plan
