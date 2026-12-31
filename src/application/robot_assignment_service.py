from collections.abc import Mapping

from src.core.task_models import TaskPlan, TaskStatus
from src.robotics.models import RobotStatus
from src.robotics.registry import RobotNotFoundError, RobotRegistry


class RobotAssignmentError(ValueError):
    """Raised when a task's robot assignments are invalid."""


class RobotAssignmentService:
    """Validates and applies explicit robot assignments atomically."""

    def __init__(self, registry: RobotRegistry) -> None:
        if not isinstance(registry, RobotRegistry):
            raise TypeError("Registry must be a RobotRegistry instance.")

        self.registry = registry

    def assign(
        self,
        plan: TaskPlan,
        assignments: Mapping[str, str],
    ) -> TaskPlan:
        """Assign every action to a capable, available robot."""

        if not isinstance(plan, TaskPlan):
            raise TypeError("Plan must be a TaskPlan instance.")

        if plan.status != TaskStatus.VALIDATED:
            raise RobotAssignmentError(
                "Robot assignments can only be changed "
                "while the task is validated."
            )

        if not isinstance(assignments, Mapping):
            raise RobotAssignmentError(
                "Assignments must be a mapping of action IDs to robot IDs."
            )

        actions_by_id = {
            action.action_id: action
            for action in plan.actions
        }
        expected_ids = set(actions_by_id)
        supplied_ids = set(assignments)

        if supplied_ids != expected_ids:
            missing = sorted(expected_ids - supplied_ids)
            unexpected = sorted(supplied_ids - expected_ids)
            details = []

            if missing:
                details.append(f"Missing actions: {missing}")

            if unexpected:
                details.append(f"Unknown actions: {unexpected}")

            raise RobotAssignmentError(
                "Assignments must cover every task action exactly once. "
                + " ".join(details)
            )

        validated_assignments: dict[str, str] = {}

        for action_id in sorted(expected_ids):
            robot_id = assignments[action_id]

            if not isinstance(robot_id, str) or not robot_id.strip():
                raise RobotAssignmentError(
                    f"Action '{action_id}' requires a valid robot ID."
                )

            robot_id = robot_id.strip()
            action = actions_by_id[action_id]

            try:
                robot = self.registry.get(robot_id)
            except RobotNotFoundError as exc:
                raise RobotAssignmentError(
                    f"Robot '{robot_id}' is not registered."
                ) from exc

            if action.capability not in robot.capabilities:
                raise RobotAssignmentError(
                    f"Robot '{robot_id}' does not support "
                    f"action '{action_id}' capability "
                    f"'{action.capability}'."
                )

            if robot.status != RobotStatus.AVAILABLE:
                raise RobotAssignmentError(
                    f"Robot '{robot_id}' is not available "
                    f"(status: '{robot.status.value}')."
                )

            validated_assignments[action_id] = robot_id

        # Mutate only after every assignment has passed validation.
        for action_id, robot_id in validated_assignments.items():
            actions_by_id[action_id].robot_id = robot_id

        return plan
