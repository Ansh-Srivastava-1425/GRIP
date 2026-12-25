
from src.core.capability_registry import CapabilityRegistry
from src.core.task_models import (
    PlanValidationIssue,
    TaskPlan,
    TaskStatus,
)


class TaskPlanningEngine:
    """Validates task plans and determines which actions can run."""

    def __init__(
        self,
        capability_registry: CapabilityRegistry | None = None,
    ):
        self.capability_registry = capability_registry

    def _has_circular_dependency(self, plan: TaskPlan) -> bool:
        graph = plan.graph.actions
        visited = set()
        visiting = set()

        def visit(action_id: str) -> bool:
            if action_id in visiting:
                return True

            if action_id in visited:
                return False

            visiting.add(action_id)

            for dependency in plan.graph.dependencies:
                if dependency.prerequisite_action_id == action_id:
                    next_action = dependency.dependent_action_id

                    if next_action in graph:
                        if visit(next_action):
                            return True

            visiting.remove(action_id)
            visited.add(action_id)

            return False

        for action_id in graph:
            if visit(action_id):
                return True

        return False

    def get_execution_order(self, plan: TaskPlan):
        issues = self.validate(plan)

        if issues:
            raise ValueError(
                "Cannot determine execution order for an invalid task plan."
            )

        dependencies = {
            action_id: 0
            for action_id in plan.graph.actions
        }

        for dependency in plan.graph.dependencies:
            dependencies[dependency.dependent_action_id] += 1

        ready_actions = [
            action_id
            for action_id, count in dependencies.items()
            if count == 0
        ]

        execution_order = []

        while ready_actions:
            current_action = ready_actions.pop(0)

            execution_order.append(
                plan.graph.actions[current_action]
            )

            for dependency in plan.graph.dependencies:
                if dependency.prerequisite_action_id == current_action:
                    next_action = dependency.dependent_action_id

                    dependencies[next_action] -= 1

                    if dependencies[next_action] == 0:
                        ready_actions.append(next_action)

        return execution_order

    def get_ready_actions(self, plan: TaskPlan):
        issues = self.validate(plan)

        if issues:
            raise ValueError(
                "Cannot find ready actions in an invalid task plan."
            )

        ready_actions = []

        for action in plan.actions:
            if action.status != TaskStatus.PENDING:
                continue

            prerequisites_completed = True

            for dependency in plan.graph.dependencies:
                if dependency.dependent_action_id == action.action_id:
                    prerequisite = plan.graph.actions[
                        dependency.prerequisite_action_id
                    ]

                    if prerequisite.status != TaskStatus.COMPLETED:
                        prerequisites_completed = False
                        break

            if prerequisites_completed:
                ready_actions.append(action)

        return ready_actions

    def get_blocked_actions(self, plan: TaskPlan):
        issues = self.validate(plan)

        if issues:
            raise ValueError(
                "Cannot identify blocked actions in an invalid task plan."
            )

        blocked_ids = set()

        changed = True

        while changed:
            changed = False

            for dependency in plan.graph.dependencies:
                prerequisite = plan.graph.actions[
                    dependency.prerequisite_action_id
                ]

                dependent = plan.graph.actions[
                    dependency.dependent_action_id
                ]

                if (
                    prerequisite.status
                    in {
                        TaskStatus.FAILED,
                        TaskStatus.BLOCKED,
                        TaskStatus.INTERRUPTED,
                    }
                    or prerequisite.action_id in blocked_ids
                ):
                    if dependent.status in {
                        TaskStatus.PENDING,
                        TaskStatus.BLOCKED,
                    }:
                        if dependent.action_id not in blocked_ids:
                            blocked_ids.add(dependent.action_id)
                            changed = True

        return [
            action
            for action in plan.actions
            if action.action_id in blocked_ids
        ]

    def validate(self, plan: TaskPlan) -> list[PlanValidationIssue]:
        issues = []

        if not plan.actions:
            issues.append(
                PlanValidationIssue(
                    code="EMPTY_PLAN",
                    message="Task plan contains no actions.",
                )
            )

        for action_id, action in plan.graph.actions.items():
            if not action.capability.strip():
                issues.append(
                    PlanValidationIssue(
                        code="EMPTY_CAPABILITY",
                        message="Action capability cannot be empty.",
                        action_id=action.action_id,
                    )
                )
            if not action.target.strip():
                issues.append(
                    PlanValidationIssue(
                        code="EMPTY_TARGET",
                        message="Action target cannot be empty.",
                        action_id=action.action_id,
                    )
                )
            if not action.action_id.strip():
                issues.append(
                    PlanValidationIssue(
                        code="EMPTY_ACTION_ID",
                        message="Action ID cannot be empty.",
                        action_id=action.action_id,
                    )
                )
            if action_id != action.action_id:
                issues.append(
                    PlanValidationIssue(
                        code="ACTION_ID_MISMATCH",
                        message=(
                            f"Graph key '{action_id}' does not match "
                            f"action ID '{action.action_id}'."
                        ),
                        action_id=action.action_id,
                    )
                )

        if self.capability_registry is not None:
            for action in plan.actions:
                if not self.capability_registry.supports(
                    action.capability,
                    action.target,
                ):
                    issues.append(
                        PlanValidationIssue(
                            code="UNSUPPORTED_ACTION",
                            message=(
                                f"Capability '{action.capability}' "
                                f"is not supported for target "
                                f"'{action.target}'."
                            ),
                            action_id=action.action_id,
                        )
                    )

        seen_dependencies = set()

        for dependency in plan.graph.dependencies:
            dependency_key = (
                dependency.prerequisite_action_id,
                dependency.dependent_action_id,
            )

            if dependency_key in seen_dependencies:
                issues.append(
                    PlanValidationIssue(
                        code="DUPLICATE_DEPENDENCY",
                        message=(
                            f"Duplicate dependency found: "
                            f"'{dependency.prerequisite_action_id}' -> "
                            f"'{dependency.dependent_action_id}'."
                        ),
                        action_id=dependency.dependent_action_id,
                    )
                )
            else:
                seen_dependencies.add(dependency_key)

            if (
                dependency.prerequisite_action_id
                == dependency.dependent_action_id
            ):
                issues.append(
                    PlanValidationIssue(
                        code="SELF_DEPENDENCY",
                        message="An action cannot depend on itself.",
                        action_id=dependency.prerequisite_action_id,
                    )
                )

            prerequisite_exists = (
                dependency.prerequisite_action_id in plan.graph.actions
            )

            dependent_exists = (
                dependency.dependent_action_id in plan.graph.actions
            )

            if not prerequisite_exists or not dependent_exists:
                issues.append(
                    PlanValidationIssue(
                        code="MISSING_ACTION",
                        message=(
                            "Dependency refers to an action "
                            "that does not exist."
                        ),
                    )
                )

        invalid_references = any(
            issue.code in {"MISSING_ACTION", "SELF_DEPENDENCY"}
            for issue in issues
        )

        if not invalid_references and self._has_circular_dependency(plan):
            issues.append(
                PlanValidationIssue(
                    code="CIRCULAR_DEPENDENCY",
                    message="Task plan contains circular dependencies.",
                )
            )

        return issues
