from src.core.task_planner import TaskPlanningEngine
from src.core.task_execution import TaskExecutionManager
from src.core.task_models import (
    TaskAction,
    TaskFailureReport,
    TaskPlan,
    TaskStatus,
)
from src.core.capability_registry import CapabilityRegistry
from src.simulation.robot_simulator import RobotSimulator


class TaskOrchestrator:
    """Coordinates task planning and action execution."""

    def __init__(
        self,
        capability_registry: CapabilityRegistry | None = None,
        robot_executor: RobotSimulator | None = None,
    ):
        self.planner = TaskPlanningEngine(
            capability_registry=capability_registry
        )
        self.execution_manager = TaskExecutionManager()
        self.robot_executor = robot_executor or RobotSimulator()
    def start_ready_actions(self, plan: TaskPlan):
        ready_actions = self.planner.get_ready_actions(plan)

        started_actions = []

        for action in ready_actions:
            self.execution_manager.transition_action(
                action,
                TaskStatus.VALIDATED,
            )

            self.execution_manager.transition_action(
                action,
                TaskStatus.EXECUTING,
            )

            started_actions.append(action)

        return started_actions

    def report_action_result(
        self,
        action: TaskAction,
        succeeded: bool,
        failure_reason: str | None = None,
     ):
        if action.status != TaskStatus.EXECUTING:
            raise ValueError(
                "Cannot report a result for an action "
                "that is not executing."
            )

        if succeeded:
            new_status = TaskStatus.COMPLETED
            action.failure_reason = None
        else:
            new_status = TaskStatus.FAILED
            action.failure_reason = (
                failure_reason
                or "Execution failed without a supplied reason."
            )

        self.execution_manager.transition_action(
            action,
            new_status,
        )

        return action

    def update_blocked_actions(self, plan: TaskPlan):
        blocked_actions = self.planner.get_blocked_actions(plan)

        for action in blocked_actions:
            if action.status == TaskStatus.PENDING:
                self.execution_manager.transition_action(
                    action,
                    TaskStatus.BLOCKED,
                )

        return blocked_actions

    def generate_failure_report(
        self,
        plan: TaskPlan,
        failed_action: TaskAction,
    ) -> TaskFailureReport:

        blocked_actions = self.update_blocked_actions(plan)
        plan.status = TaskStatus.FAILED

        return TaskFailureReport(
            task_id=plan.task_id,
            task_status=plan.status.value,
            failed_action_id=failed_action.action_id,
            failure_reason=failed_action.failure_reason
            or "No failure reason provided.",
            blocked_action_ids=[
                action.action_id
                for action in blocked_actions
            ],
        )

    def execute_plan(self, plan: TaskPlan) -> TaskPlan:
        """Execute a complete task plan using the configured robot executor."""

        issues = self.planner.validate(plan)

        if issues:
            raise ValueError(
                f"Cannot execute invalid task plan: {issues}"
            )

        while True:
            ready_actions = self.start_ready_actions(plan)

            if not ready_actions:
                break

            for action in ready_actions:
                result = self.robot_executor.execute(action)

                self.report_action_result(
                    action=action,
                    succeeded=result.succeeded,
                    failure_reason=(
                        None if result.succeeded else result.message
                    ),
                )

            self.update_blocked_actions(plan)

        if any(
            action.status in {
                TaskStatus.FAILED,
                TaskStatus.BLOCKED,
            }
            for action in plan.actions
        ):
            plan.status = TaskStatus.FAILED

        elif all(
            action.status == TaskStatus.COMPLETED
            for action in plan.actions
        ):
            plan.status = TaskStatus.COMPLETED

        return plan