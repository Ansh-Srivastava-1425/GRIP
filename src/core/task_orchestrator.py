from src.core.task_planner import TaskPlanningEngine
from src.core.action_schema_registry import ActionSchemaRegistry
from src.core.task_execution import TaskExecutionManager
from src.core.task_models import (
    TaskAction,
    TaskFailureReport,
    TaskPlan,
    TaskStatus,
)
from src.core.capability_registry import CapabilityRegistry
from src.core.robot_state_reconciler import (
    ReconciliationResult,
    RobotStateReconciler,
    UnknownStateReconciler,
)
from src.simulation.robot_simulator import RobotSimulator


class TaskOrchestrator:
    """Coordinates task planning, execution, and reconciliation."""

    def __init__(
        self,
        capability_registry: CapabilityRegistry | None = None,
        robot_executor: RobotSimulator | None = None,
        reconciler: RobotStateReconciler | None = None,
        planner: TaskPlanningEngine | None = None,
        action_schema_registry: ActionSchemaRegistry | None = None,
    ):
        self.planner = (
            planner
            if planner is not None
            else TaskPlanningEngine(
                capability_registry=capability_registry,
                action_schema_registry=(
                    action_schema_registry
                    if action_schema_registry is not None
                    else ActionSchemaRegistry()
                ),
            )
        )
        self.execution_manager = TaskExecutionManager()
        self.robot_executor = robot_executor or RobotSimulator()
        self.reconciler = (
            reconciler
            if reconciler is not None
            else UnknownStateReconciler()
        )

        self.reconciliation_results: dict[
            str, ReconciliationResult
        ] = {}

    def _start_action(self, action: TaskAction) -> None:
        self.execution_manager.transition_action(
            action,
            TaskStatus.VALIDATED,
        )
        self.execution_manager.transition_action(
            action,
            TaskStatus.EXECUTING,
        )

    def start_ready_actions(self, plan: TaskPlan):
        ready_actions = self.planner.get_ready_actions(plan)
        started_actions = []

        for action in ready_actions:
            self._start_action(action)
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

    def reconcile_interrupted_action(
        self,
        action: TaskAction,
    ) -> ReconciliationResult:
        """Inspect an interrupted action without changing execution state."""

        if action.status != TaskStatus.INTERRUPTED:
            raise ValueError(
                "Only interrupted actions can be reconciled."
            )

        result = self.reconciler.reconcile(action)

        if not isinstance(result, ReconciliationResult):
            raise TypeError(
                "Reconciler must return a ReconciliationResult."
            )

        self.reconciliation_results[action.action_id] = result

        return result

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
            failure_reason=(
                failed_action.failure_reason
                or "No failure reason provided."
            ),
            blocked_action_ids=[
                action.action_id
                for action in blocked_actions
            ],
        )

    def execute_plan(self, plan: TaskPlan) -> TaskPlan:
        """Execute a task plan while preserving interruption state."""
        if plan.status == TaskStatus.INTERRUPTED:
            raise ValueError(
                "Cannot resume an interrupted task plan without "
                "reconciling the robot's physical state."
            )

        issues = self.planner.validate(plan)

        if issues:
            raise ValueError(
                f"Cannot execute invalid task plan: {issues}"
            )

        plan.status = TaskStatus.EXECUTING

        while True:
            ready_actions = self.planner.get_ready_actions(plan)

            if not ready_actions:
                break

            for action in ready_actions:
                self._start_action(action)

                try:
                    result = self.robot_executor.execute(action)
                except Exception:
                    action.failure_reason = (
                        "Execution was interrupted; the outcome is uncertain "
                        "and requires state reconciliation."
                    )

                    self.execution_manager.transition_action(
                        action,
                        TaskStatus.INTERRUPTED,
                    )

                    self.update_blocked_actions(plan)
                    plan.status = TaskStatus.INTERRUPTED

                    raise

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