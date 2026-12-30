from unittest.mock import Mock

import pytest

from src.core.task_models import (
    TaskAction,
    TaskDependency,
    TaskGraph,
    TaskPlan,
)
from src.core.task_orchestrator import TaskOrchestrator


def test_orchestrator_rejects_circular_plan_before_execution():
    action_1 = TaskAction(
        action_id="action_001",
        capability="navigation",
        target="kitchen",
    )

    action_2 = TaskAction(
        action_id="action_002",
        capability="device_control",
        target="living_room_light",
    )

    executor = Mock()

    plan = TaskPlan(
        task_id="task_circular",
        user_instruction="Execute a circular task plan",
        graph=TaskGraph(
            actions={
                "action_001": action_1,
                "action_002": action_2,
            },
            dependencies=[
                TaskDependency("action_001", "action_002"),
                TaskDependency("action_002", "action_001"),
            ],
        ),
    )

    orchestrator = TaskOrchestrator(
        robot_executor=executor,
    )

    with pytest.raises(ValueError, match="invalid task plan"):
        orchestrator.execute_plan(plan)

    executor.execute.assert_not_called()


def test_orchestrator_rejects_empty_plan_before_execution():
    executor = Mock()

    plan = TaskPlan(
        task_id="task_empty",
        user_instruction="Hello, how are you?",
        graph=TaskGraph(
            actions={},
            dependencies=[],
        ),
    )

    orchestrator = TaskOrchestrator(
        robot_executor=executor,
    )

    with pytest.raises(ValueError, match="EMPTY_PLAN"):
        orchestrator.execute_plan(plan)

    executor.execute.assert_not_called()

def test_orchestrator_rejects_invalid_action_before_execution():
    executor = Mock()

    action = TaskAction(
        action_id="action_invalid",
        capability="device_control",
        target="living_room_light",
        parameters={"operation": "restart"},
    )

    plan = TaskPlan(
        task_id="task_invalid_action",
        user_instruction="Restart the living room light.",
        graph=TaskGraph(
            actions={"action_invalid": action},
            dependencies=[],
        ),
    )

    orchestrator = TaskOrchestrator(
        robot_executor=executor,
    )

    with pytest.raises(ValueError, match="invalid task plan"):
        orchestrator.execute_plan(plan)

    executor.execute.assert_not_called()
    assert action.status.value == "pending"
