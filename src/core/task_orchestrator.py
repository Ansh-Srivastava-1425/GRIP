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
from src.simulation.multi_robot_simulator import MultiRobotSimulator
from src.robotics.models import RobotStatus


class RobotAssignmentPreflightError(ValueError):
    """Raised when robot assignments fail before execution starts."""


class TaskOrchestrator:
    """Coordinates task planning, execution, and reconciliation."""

    def __init__(
        self,
        capability_registry: CapabilityRegistry | None = None,
        robot_executor: RobotSimulator | None = None,
        reconciler: RobotStateReconciler | None = None,
        planner: TaskPlanningEngine | None = None,
        action_schema_registry: ActionSchemaRegistry | None = None,
        multi_robot_simulator: MultiRobotSimulator | None = None,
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
        if multi_robot_simulator is not None and not isinstance(
            multi_robot_simulator, MultiRobotSimulator
        ):
            raise TypeError(
                "Multi-robot simulator must be a MultiRobotSimulator."
            )
        self.multi_robot_simulator = multi_robot_simulator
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
        result_message: str | None = None,
    ):
        if action.status != TaskStatus.EXECUTING:
            raise ValueError(
                "Cannot report a result for an action "
                "that is not executing."
            )

        if result_message is not None:
            action.result_message = result_message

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

    def _preflight_robot_assignments(self, plan: TaskPlan) -> None:
        """Validate every robot assignment before starting any action."""

        if self.multi_robot_simulator is None:
            return

        registry = self.multi_robot_simulator.registry

        for action in plan.actions:
            if not action.robot_id:
                raise RobotAssignmentPreflightError(
                    f"Action '{action.action_id}' has no assigned robot."
                )

            try:
                robot = registry.get(action.robot_id)
            except KeyError as exc:
                raise RobotAssignmentPreflightError(
                    f"Action '{action.action_id}' references an "
                    f"unregistered robot '{action.robot_id}'."
                ) from exc

            if action.capability not in robot.capabilities:
                raise RobotAssignmentPreflightError(
                    f"Robot '{action.robot_id}' does not support "
                    f"'{action.capability}' for action '{action.action_id}'."
                )

            if robot.status != RobotStatus.AVAILABLE:
                raise RobotAssignmentPreflightError(
                    f"Robot '{action.robot_id}' is not available "
                    f"(status: '{robot.status.value}')."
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

        self._preflight_robot_assignments(plan)

        plan.status = TaskStatus.EXECUTING

        while True:
            ready_actions = self.planner.get_ready_actions(plan)

            if not ready_actions:
                break

            for action in ready_actions:
                self._start_action(action)

                try:
                    if self.multi_robot_simulator is not None:
                        result = self.multi_robot_simulator.dispatch(
                            action.robot_id,
                            action,
                        )
                    else:
                        result = self.robot_executor.execute(action)
                except Exception:
                    action.failure_reason = (
                        "Execution was interrupted; the outcome is uncertain "
                        "and requires state reconciliation."
                    )
                    action.result_message = action.failure_reason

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
                    result_message=result.message,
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