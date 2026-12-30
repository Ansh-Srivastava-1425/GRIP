from collections import deque

from src.core.capability_registry import CapabilityRegistry
from src.core.action_schema_registry import ActionSchemaRegistry
from src.core.task_models import (
    PlanValidationIssue,
    TaskAction,
    TaskDependency,
    TaskGraph,
    TaskPlan,
    TaskStatus,
)


class TaskPlanningEngine:
    """Validates task plans and determines which actions can execute."""

    def __init__(
        self,
        capability_registry: CapabilityRegistry | None = None,
        action_schema_registry: ActionSchemaRegistry | None = None,
    ):
        self.capability_registry = capability_registry
        self.action_schema_registry = action_schema_registry

    @staticmethod
    def _issue(
        code: str,
        message: str,
        action_id: str | None = None,
    ) -> PlanValidationIssue:
        return PlanValidationIssue(
            code=code,
            message=message,
            action_id=action_id,
        )

    def _has_circular_dependency(self, plan: TaskPlan) -> bool:
        actions = plan.graph.actions

        in_degree = {
            action_id: 0
            for action_id in actions
        }

        adjacency = {
            action_id: []
            for action_id in actions
        }

        for dependency in plan.graph.dependencies:
            prerequisite = dependency.prerequisite_action_id
            dependent = dependency.dependent_action_id

            if prerequisite in actions and dependent in actions:
                adjacency[prerequisite].append(dependent)
                in_degree[dependent] += 1

        ready_actions = deque(
            action_id
            for action_id, degree in in_degree.items()
            if degree == 0
        )

        processed_count = 0

        while ready_actions:
            current_action = ready_actions.popleft()
            processed_count += 1

            for dependent in adjacency[current_action]:
                in_degree[dependent] -= 1

                if in_degree[dependent] == 0:
                    ready_actions.append(dependent)

        return processed_count != len(actions)

    def get_execution_order(self, plan: TaskPlan):
        issues = self.validate(plan)

        if issues:
            raise ValueError(
                "Cannot determine execution order for an invalid task plan."
            )

        in_degree = {
            action_id: 0
            for action_id in plan.graph.actions
        }

        adjacency = {
            action_id: []
            for action_id in plan.graph.actions
        }

        for dependency in plan.graph.dependencies:
            prerequisite = dependency.prerequisite_action_id
            dependent = dependency.dependent_action_id

            adjacency[prerequisite].append(dependent)
            in_degree[dependent] += 1

        ready_actions = deque(
            action_id
            for action_id, degree in in_degree.items()
            if degree == 0
        )

        execution_order = []

        while ready_actions:
            current_action = ready_actions.popleft()

            execution_order.append(
                plan.graph.actions[current_action]
            )

            for dependent in adjacency[current_action]:
                in_degree[dependent] -= 1

                if in_degree[dependent] == 0:
                    ready_actions.append(dependent)

        return execution_order

    def get_ready_actions(self, plan: TaskPlan):
        issues = self.validate(plan)

        if issues:
            raise ValueError(
                "Cannot find ready actions in an invalid task plan."
            )

        prerequisites = {
            action_id: []
            for action_id in plan.graph.actions
        }

        for dependency in plan.graph.dependencies:
            prerequisites[dependency.dependent_action_id].append(
                dependency.prerequisite_action_id
            )

        ready_actions = []

        for action in plan.actions:
            if action.status != TaskStatus.PENDING:
                continue

            prerequisites_completed = all(
                plan.graph.actions[prerequisite_id].status
                == TaskStatus.COMPLETED
                for prerequisite_id in prerequisites[action.action_id]
            )

            if prerequisites_completed:
                ready_actions.append(action)

        return ready_actions

    def get_blocked_actions(self, plan: TaskPlan):
        issues = self.validate(plan)

        if issues:
            raise ValueError(
                "Cannot find blocked actions in an invalid task plan."
            )

        blocked_ids = set()
        queue = deque(
            action.action_id
            for action in plan.actions
            if action.status in {
                TaskStatus.FAILED,
                TaskStatus.BLOCKED,
                TaskStatus.INTERRUPTED,
            }
        )

        dependents = {
            action_id: []
            for action_id in plan.graph.actions
        }

        for dependency in plan.graph.dependencies:
            dependents[dependency.prerequisite_action_id].append(
                dependency.dependent_action_id
            )

        while queue:
            prerequisite_id = queue.popleft()

            for dependent_id in dependents[prerequisite_id]:
                dependent = plan.graph.actions[dependent_id]

                if dependent.status not in {
                    TaskStatus.PENDING,
                    TaskStatus.BLOCKED,
                }:
                    continue

                if dependent_id in blocked_ids:
                    continue

                blocked_ids.add(dependent_id)
                queue.append(dependent_id)

        return [
            action
            for action in plan.actions
            if action.action_id in blocked_ids
        ]

    def validate(self, plan: TaskPlan) -> list[PlanValidationIssue]:
        issues = []

        if not isinstance(plan, TaskPlan):
            return [
                self._issue(
                    "INVALID_TASK_PLAN",
                    "Input must be a TaskPlan instance.",
                )
            ]

        if not isinstance(plan.graph, TaskGraph):
            return [
                self._issue(
                    "INVALID_TASK_GRAPH",
                    "Task plan graph must be a TaskGraph instance.",
                )
            ]

        graph = plan.graph

        if not isinstance(graph.actions, dict):
            return [
                self._issue(
                    "INVALID_ACTION_COLLECTION",
                    "Task graph actions must be a dictionary.",
                )
            ]

        if not isinstance(graph.dependencies, list):
            return [
                self._issue(
                    "INVALID_DEPENDENCY_COLLECTION",
                    "Task graph dependencies must be a list.",
                )
            ]

        if not graph.actions:
            issues.append(
                self._issue(
                    "EMPTY_PLAN",
                    "Task plan contains no actions.",
                )
            )

        valid_actions = []

        for graph_action_id, action in graph.actions.items():
            if not isinstance(action, TaskAction):
                issues.append(
                    self._issue(
                        "INVALID_ACTION_TYPE",
                        "Task graph entries must be TaskAction instances.",
                    )
                )
                continue

            valid_actions.append(action)

            action_id = (
                action.action_id
                if isinstance(action.action_id, str)
                else None
            )

            if not isinstance(action.action_id, str):
                issues.append(
                    self._issue(
                        "INVALID_FIELD_TYPE",
                        "Action ID must be a string.",
                    )
                )
            elif not action.action_id.strip():
                issues.append(
                    self._issue(
                        "EMPTY_ACTION_ID",
                        "Action ID cannot be empty.",
                        action_id,
                    )
                )

            if not isinstance(action.capability, str):
                issues.append(
                    self._issue(
                        "INVALID_FIELD_TYPE",
                        "Action capability must be a string.",
                        action_id,
                    )
                )
            elif not action.capability.strip():
                issues.append(
                    self._issue(
                        "EMPTY_CAPABILITY",
                        "Action capability cannot be empty.",
                        action_id,
                    )
                )
            elif action.capability != action.capability.strip():
                issues.append(
                    self._issue(
                        "INVALID_CAPABILITY",
                        "Action capability cannot contain surrounding whitespace.",
                        action_id,
                    )
                )

            if not isinstance(action.target, str):
                issues.append(
                    self._issue(
                        "INVALID_FIELD_TYPE",
                        "Action target must be a string.",
                        action_id,
                    )
                )
            elif not action.target.strip():
                issues.append(
                    self._issue(
                        "EMPTY_TARGET",
                        "Action target cannot be empty.",
                        action_id,
                    )
                )

            if not isinstance(action.parameters, dict):
                issues.append(
                    self._issue(
                        "INVALID_PARAMETER_TYPE",
                        "Action parameters must be a dictionary.",
                        action_id,
                    )
                )

            if not isinstance(action.status, TaskStatus):
                issues.append(
                    self._issue(
                        "INVALID_FIELD_TYPE",
                        "Action status must be a TaskStatus value.",
                        action_id,
                    )
                )

            if action_id is not None and graph_action_id != action_id:
                issues.append(
                    self._issue(
                        "ACTION_ID_MISMATCH",
                        (
                            f"Graph key '{graph_action_id}' does not match "
                            f"action ID '{action_id}'."
                        ),
                        action_id,
                    )
                )

        if self.action_schema_registry is not None:
            for action in valid_actions:
                if (
                    isinstance(action.capability, str)
                    and action.capability == action.capability.strip()
                ):
                    issues.extend(
                        self.action_schema_registry.validate(action)
                    )

        if self.capability_registry is not None:
            for action in valid_actions:
                if (
                    not isinstance(action.capability, str)
                    or not action.capability.strip()
                    or action.capability != action.capability.strip()
                    or not isinstance(action.target, str)
                    or not action.target.strip()
                ):
                    continue

                if not self.capability_registry.supports(
                    action.capability,
                    action.target,
                ):
                    issues.append(
                        self._issue(
                            "UNSUPPORTED_ACTION",
                            (
                                f"Capability '{action.capability}' "
                                f"is not supported for target "
                                f"'{action.target}'."
                            ),
                            (
                                action.action_id
                                if isinstance(action.action_id, str)
                                else None
                            ),
                        )
                    )

        seen_dependencies = set()
        invalid_dependency_references = False

        for dependency in graph.dependencies:
            if not isinstance(dependency, TaskDependency):
                issues.append(
                    self._issue(
                        "INVALID_DEPENDENCY_TYPE",
                        "Task graph dependencies must be TaskDependency instances.",
                    )
                )
                invalid_dependency_references = True
                continue

            prerequisite_id = dependency.prerequisite_action_id
            dependent_id = dependency.dependent_action_id

            if (
                not isinstance(prerequisite_id, str)
                or not isinstance(dependent_id, str)
            ):
                issues.append(
                    self._issue(
                        "INVALID_DEPENDENCY_ENDPOINT_TYPE",
                        "Dependency endpoint IDs must be strings.",
                    )
                )
                invalid_dependency_references = True
                continue

            dependency_key = (
                prerequisite_id,
                dependent_id,
            )

            if dependency_key in seen_dependencies:
                issues.append(
                    self._issue(
                        "DUPLICATE_DEPENDENCY",
                        "Duplicate task dependency detected.",
                    )
                )
                invalid_dependency_references = True
                continue

            seen_dependencies.add(dependency_key)

            if prerequisite_id == dependent_id:
                issues.append(
                    self._issue(
                        "SELF_DEPENDENCY",
                        "An action cannot depend on itself.",
                        dependent_id,
                    )
                )
                invalid_dependency_references = True
                continue

            if (
                prerequisite_id not in graph.actions
                or dependent_id not in graph.actions
            ):
                issues.append(
                    self._issue(
                        "MISSING_ACTION",
                        "Dependency references an action that does not exist.",
                    )
                )
                invalid_dependency_references = True

        if not invalid_dependency_references:
            if self._has_circular_dependency(plan):
                issues.append(
                    self._issue(
                        "CIRCULAR_DEPENDENCY",
                        "Task graph contains a circular dependency.",
                    )
                )

        return issues
