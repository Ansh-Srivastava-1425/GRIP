import pytest

from src.core.task_models import TaskAction
from src.simulation.robot_simulator import RobotSimulator


@pytest.fixture
def simulator():
    return RobotSimulator(simulation_delay=0)


def test_device_control_turn_on(simulator):
    action = TaskAction(
        action_id="1",
        capability="device_control",
        target="living_room_light",
        parameters={"operation": "turn_on"},
    )

    result = simulator.execute(action)

    assert result.succeeded is True
    assert "turn on" in result.message


def test_device_control_turn_off(simulator):
    action = TaskAction(
        action_id="2",
        capability="device_control",
        target="living_room_light",
        parameters={"operation": "turn_off"},
    )

    result = simulator.execute(action)

    assert result.succeeded is True
    assert "turn off" in result.message


def test_navigation(simulator):
    action = TaskAction(
        action_id="3",
        capability="navigation",
        target="kitchen",
    )

    result = simulator.execute(action)

    assert result.succeeded is True
    assert "kitchen" in result.message


def test_object_detection(simulator):
    action = TaskAction(
        action_id="4",
        capability="object_detection",
        target="red_book",
    )

    result = simulator.execute(action)

    assert result.succeeded is True
    assert "red_book" in result.message


def test_object_manipulation_pick(simulator):
    action = TaskAction(
        action_id="5",
        capability="object_manipulation",
        target="red_book",
        parameters={"operation": "pick"},
    )

    result = simulator.execute(action)

    assert result.succeeded is True


def test_object_manipulation_place(simulator):
    action = TaskAction(
        action_id="6",
        capability="object_manipulation",
        target="dining_table",
        parameters={
            "operation": "place",
            "object": "red_cup",
        },
    )

    result = simulator.execute(action)

    assert result.succeeded is True
    assert "red_cup" in result.message
    assert "dining_table" in result.message


def test_object_manipulation_place_without_object(simulator):
    action = TaskAction(
        action_id="10",
        capability="object_manipulation",
        target="dining_table",
        parameters={"operation": "place"},
    )

    result = simulator.execute(action)

    assert result.succeeded is False
    assert "Placement requires an object name" in result.message


def test_unsupported_capability(simulator):
    action = TaskAction(
        action_id="7",
        capability="flying",
        target="kitchen",
    )

    result = simulator.execute(action)

    assert result.succeeded is False
    assert "Unsupported capability" in result.message


def test_unsupported_device_operation(simulator):
    action = TaskAction(
        action_id="8",
        capability="device_control",
        target="living_room_light",
        parameters={"operation": "restart"},
    )

    result = simulator.execute(action)

    assert result.succeeded is False
    assert "Unsupported device operation" in result.message


def test_unsupported_manipulation_operation(simulator):
    action = TaskAction(
        action_id="9",
        capability="object_manipulation",
        target="red_book",
        parameters={"operation": "throw"},
    )

    result = simulator.execute(action)

    assert result.succeeded is False
    assert "Unsupported manipulation operation" in result.message