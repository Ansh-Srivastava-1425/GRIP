import pytest

from src.application.robot_assignment_service import (
    RobotAssignmentError,
    RobotAssignmentService,
)
from src.core.task_models import TaskAction, TaskGraph, TaskPlan, TaskStatus
from src.integrations.simulator.adapter import SimulatorAdapter
from src.robotics.models import RobotDescriptor, RobotStatus
from src.robotics.registry import RobotRegistry
from src.simulation.robot_simulator import RobotSimulator


def create_registry():
    registry = RobotRegistry()
    simulator = RobotSimulator()

    registry.register(
        RobotDescriptor("robot-nav", "Navigation Robot"),
        SimulatorAdapter("robot-nav", simulator),
        capabilities=["navigation"],
    )
    registry.register(
        RobotDescriptor("robot-device", "Device Robot"),
        SimulatorAdapter("robot-device", simulator),
        capabilities=["device_control"],
    )

    registry.set_status("robot-nav", RobotStatus.AVAILABLE)
    registry.set_status("robot-device", RobotStatus.AVAILABLE)
    return registry


def create_plan():
    return TaskPlan(
        task_id="task-001",
        user_instruction="Navigate and switch off the light",
        status=TaskStatus.VALIDATED,
        graph=TaskGraph(
            actions={
                "action-nav": TaskAction(
                    "action-nav",
                    "navigation",
                    "kitchen",
                ),
                "action-device": TaskAction(
                    "action-device",
                    "device_control",
                    "kitchen_light",
                    {"operation": "turn_off"},
                ),
            }
        ),
    )


def test_assigns_all_actions_to_capable_available_robots():
    plan = create_plan()
    service = RobotAssignmentService(create_registry())

    result = service.assign(
        plan,
        {
            "action-nav": "robot-nav",
            "action-device": "robot-device",
        },
    )

    assert result is plan
    assert plan.graph.actions["action-nav"].robot_id == "robot-nav"
    assert plan.graph.actions["action-device"].robot_id == "robot-device"


def test_rejects_incomplete_assignments_without_mutating_plan():
    plan = create_plan()
    service = RobotAssignmentService(create_registry())

    with pytest.raises(RobotAssignmentError, match="every task action"):
        service.assign(plan, {"action-nav": "robot-nav"})

    assert all(action.robot_id is None for action in plan.actions)


def test_rejects_unknown_action_ids_without_mutating_plan():
    plan = create_plan()
    service = RobotAssignmentService(create_registry())

    with pytest.raises(RobotAssignmentError, match="Unknown actions"):
        service.assign(
            plan,
            {
                "action-nav": "robot-nav",
                "unexpected-action": "robot-device",
            },
        )

    assert all(action.robot_id is None for action in plan.actions)


def test_rejects_unregistered_robot_without_mutating_any_action():
    plan = create_plan()
    service = RobotAssignmentService(create_registry())

    with pytest.raises(RobotAssignmentError, match="not registered"):
        service.assign(
            plan,
            {
                "action-nav": "robot-nav",
                "action-device": "missing-robot",
            },
        )

    assert all(action.robot_id is None for action in plan.actions)


def test_rejects_robot_without_required_capability_atomically():
    plan = create_plan()
    service = RobotAssignmentService(create_registry())

    with pytest.raises(RobotAssignmentError, match="does not support"):
        service.assign(
            plan,
            {
                "action-nav": "robot-nav",
                "action-device": "robot-nav",
            },
        )

    assert all(action.robot_id is None for action in plan.actions)


def test_rejects_registered_but_unavailable_robot_atomically():
    registry = create_registry()
    registry.set_status("robot-device", RobotStatus.OFFLINE)
    plan = create_plan()
    service = RobotAssignmentService(registry)

    with pytest.raises(RobotAssignmentError, match="not available"):
        service.assign(
            plan,
            {
                "action-nav": "robot-nav",
                "action-device": "robot-device",
            },
        )

    assert all(action.robot_id is None for action in plan.actions)


def test_rejects_assignment_when_task_is_not_validated():
    plan = create_plan()
    plan.status = TaskStatus.EXECUTING
    service = RobotAssignmentService(create_registry())

    with pytest.raises(RobotAssignmentError, match="only be changed"):
        service.assign(
            plan,
            {
                "action-nav": "robot-nav",
                "action-device": "robot-device",
            },
        )

    assert all(action.robot_id is None for action in plan.actions)


def test_reassignment_is_allowed_while_task_remains_validated():
    plan = create_plan()
    service = RobotAssignmentService(create_registry())

    service.assign(
        plan,
        {
            "action-nav": "robot-nav",
            "action-device": "robot-device",
        },
    )
    service.assign(
        plan,
        {
            "action-nav": "robot-nav",
            "action-device": "robot-device",
        },
    )

    assert plan.graph.actions["action-nav"].robot_id == "robot-nav"
    assert plan.graph.actions["action-device"].robot_id == "robot-device"


def test_reassignment_replaces_previous_robot_assignment():
    registry = create_registry()
    simulator = RobotSimulator()

    registry.register(
        RobotDescriptor("robot-nav-2", "Second Navigation Robot"),
        SimulatorAdapter("robot-nav-2", simulator),
        capabilities=["navigation"],
    )
    registry.set_status("robot-nav-2", RobotStatus.AVAILABLE)

    plan = create_plan()
    service = RobotAssignmentService(registry)

    service.assign(
        plan,
        {
            "action-nav": "robot-nav",
            "action-device": "robot-device",
        },
    )

    service.assign(
        plan,
        {
            "action-nav": "robot-nav-2",
            "action-device": "robot-device",
        },
    )

    assert plan.graph.actions["action-nav"].robot_id == "robot-nav-2"
    assert plan.graph.actions["action-device"].robot_id == "robot-device"
