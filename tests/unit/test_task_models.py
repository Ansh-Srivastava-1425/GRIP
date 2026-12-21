
from src.core.task_models import TaskAction, TaskPlan, TaskStatus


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
        actions=[action]
    )

    assert plan.task_id == "task_001"
    assert len(plan.actions) == 1
    assert plan.actions[0].target == "living_room_light"
    assert plan.status == TaskStatus.PENDING
