import pytest

from src.core.task_models import TaskAction
from src.integrations.simulator.adapter import SimulatorAdapter
from src.robotics.interfaces import RobotAdapter, RobotExecutionResult
from src.simulation.robot_simulator import RobotSimulator, SimulationResult


@pytest.fixture
def adapter():
    return SimulatorAdapter("robot-001", RobotSimulator(simulation_delay=0))


def test_adapter_exposes_normalized_robot_identity():
    adapter = SimulatorAdapter(" robot-001 ")
    assert adapter.robot_id == "robot-001"


def test_adapter_implements_robot_adapter_protocol(adapter):
    assert isinstance(adapter, RobotAdapter)


def test_adapter_delegates_execution_to_simulator(adapter):
    action = TaskAction("action-001", "navigation", "kitchen")

    result = adapter.execute(action)

    assert isinstance(result, SimulationResult)
    assert isinstance(result, RobotExecutionResult)
    assert result.succeeded is True
    assert "kitchen" in result.message


@pytest.mark.parametrize("robot_id", ["", " ", None, 123])
def test_adapter_rejects_invalid_robot_id(robot_id):
    with pytest.raises(ValueError, match="Robot ID"):
        SimulatorAdapter(robot_id)


@pytest.mark.parametrize("simulator", [object(), "simulator"])
def test_adapter_rejects_invalid_simulator(simulator):
    with pytest.raises(TypeError, match="exact RobotSimulator"):
        SimulatorAdapter("robot-001", simulator)


def test_adapter_rejects_simulator_subclasses():
    class CustomSimulator(RobotSimulator):
        def execute(self, action):
            return SimulationResult(True, "Custom execution.")

    with pytest.raises(TypeError, match="exact RobotSimulator"):
        SimulatorAdapter("robot-001", CustomSimulator(simulation_delay=0))


@pytest.mark.parametrize("action", [None, "invalid", 123])
def test_adapter_rejects_invalid_action(adapter, action):
    with pytest.raises(TypeError, match="TaskAction"):
        adapter.execute(action)


def test_adapter_preserves_simulator_failure_results(adapter):
    action = TaskAction("action-002", "unsupported", "unknown")

    result = adapter.execute(action)

    assert result.succeeded is False
    assert "Unsupported capability" in result.message
