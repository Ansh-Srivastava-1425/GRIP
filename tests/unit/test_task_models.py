
from src.core.task_models import (
    TaskAction,
    TaskDependency,
    TaskGraph,
    TaskPlan,
    TaskStatus,
)

def test_task_action_creation():
    action = TaskAction(
        action_id="action_001",
        capability="device_control",
        target="living_room_light"
    )

    assert action.action_id == "action_001"
    assert action.capability == "device_control"
    assert action.target == "living_room_light"
    assert action.status == TaskStatus.PENDING
    assert action.parameters == {}


def test_task_plan_creation():
    action = TaskAction(
        action_id="action_001",
        capability="device_control",
        target="living_room_light",
        parameters={"operation": "turn_off"}
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Turn off the living room lights",
        graph=TaskGraph(
            actions={action.action_id: action}
        )
    )
    assert plan.task_id == "task_001"
    assert len(plan.actions) == 1
    assert plan.actions[0].target == "living_room_light"
    assert plan.status == TaskStatus.PENDING

def test_task_graph_creation():
    action_1 = TaskAction(
        action_id="action_001",
        capability="object_manipulation",
        target="red_book",
    )

    action_2 = TaskAction(
        action_id="action_002",
        capability="object_manipulation",
        target="bookshelf",
    )

    graph = TaskGraph(
        actions={
            action_1.action_id: action_1,
            action_2.action_id: action_2,
        }
    )

    assert len(graph.actions) == 2


def test_task_dependency_creation():
    dependency = TaskDependency(
        prerequisite_action_id="action_001",
        dependent_action_id="action_002",
    )

    assert dependency.prerequisite_action_id == "action_001"
    assert dependency.dependent_action_id == "action_002"

def test_task_action_status_can_be_updated():
    action = TaskAction(
        action_id="action_001",
        capability="object_detection",
        target="red_book",
    )

    action.status = TaskStatus.VALIDATED

    assert action.status == TaskStatus.VALIDATED