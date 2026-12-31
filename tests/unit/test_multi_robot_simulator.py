from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event, Lock

import pytest

from src.core.task_models import TaskAction
from src.integrations.simulator.adapter import SimulatorAdapter
from src.robotics.models import RobotDescriptor, RobotStatus
from src.robotics.registry import (
    RobotCapabilityError,
    RobotNotFoundError,
    RobotRegistry,
    RobotUnavailableError,
)
from src.simulation.multi_robot_simulator import (
    MultiRobotSimulator,
    RobotDispatchResult,
)
from src.simulation.robot_simulator import RobotSimulator, SimulationResult

@pytest.fixture
def registry():
    selected = RobotRegistry()

    selected.register(
        RobotDescriptor("robot-001", "Robot One"),
        SimulatorAdapter("robot-001", RobotSimulator(simulation_delay=0)),
        ["navigation", "device_control"],
    )
    selected.register(
        RobotDescriptor("robot-002", "Robot Two"),
        SimulatorAdapter("robot-002", RobotSimulator(simulation_delay=0)),
        ["navigation", "object_detection"],
    )

    selected.set_status("robot-001", RobotStatus.AVAILABLE)
    selected.set_status("robot-002", RobotStatus.AVAILABLE)

    return selected

@pytest.fixture
def dispatcher(registry):
    return MultiRobotSimulator(registry)

def test_dispatch_executes_action_on_selected_robot(dispatcher, registry):
    action = TaskAction("action-001", "navigation", "kitchen")

    result = dispatcher.dispatch("robot-001", action)

    assert isinstance(result, RobotDispatchResult)
    assert result.robot_id == "robot-001"
    assert result.action_id == "action-001"
    assert result.succeeded is True
    assert "kitchen" in result.message
    assert registry.get("robot-001").status == RobotStatus.AVAILABLE

def test_dispatch_uses_independent_registered_robots(dispatcher, registry):
    first = TaskAction("action-001", "navigation", "kitchen")
    second = TaskAction("action-002", "object_detection", "red_book")

    first_result = dispatcher.dispatch("robot-001", first)
    second_result = dispatcher.dispatch("robot-002", second)

    assert first_result.robot_id == "robot-001"
    assert second_result.robot_id == "robot-002"
    assert first_result.succeeded is True
    assert second_result.succeeded is True
    assert registry.get("robot-001").status == RobotStatus.AVAILABLE
    assert registry.get("robot-002").status == RobotStatus.AVAILABLE

def test_dispatch_rejects_unsupported_robot_capability(dispatcher, registry):
    action = TaskAction("action-003", "object_detection", "red_book")

    with pytest.raises(RobotCapabilityError):
        dispatcher.dispatch("robot-001", action)

    assert registry.get("robot-001").status == RobotStatus.AVAILABLE

def test_dispatch_rejects_unavailable_robot(dispatcher, registry):
    registry.set_status("robot-001", RobotStatus.OFFLINE)
    action = TaskAction("action-004", "navigation", "kitchen")

    with pytest.raises(RobotUnavailableError):
        dispatcher.dispatch("robot-001", action)

    assert registry.get("robot-001").status == RobotStatus.OFFLINE

def test_dispatch_preserves_simulation_failure_result(dispatcher, registry):
    action = TaskAction(
        "action-005",
        "device_control",
        "living_room_light",
        parameters={"operation": "restart"},
    )

    result = dispatcher.dispatch("robot-001", action)

    assert result.succeeded is False
    assert result.message
    assert registry.get("robot-001").status == RobotStatus.AVAILABLE

def test_dispatch_marks_robot_error_when_adapter_returns_invalid_result(
    registry,
):
    class InvalidResultAdapter:
        @property
        def robot_id(self):
            return "robot-003"

        def execute(self, action):
            return object()

    registry.register(
        RobotDescriptor("robot-003", "Robot Three"),
        InvalidResultAdapter(),
        ["navigation"],
    )
    registry.set_status("robot-003", RobotStatus.AVAILABLE)

    dispatcher = MultiRobotSimulator(registry)
    action = TaskAction("action-015", "navigation", "kitchen")

    with pytest.raises(TypeError, match="invalid execution result"):
        dispatcher.dispatch("robot-003", action)

    assert registry.get("robot-003").status == RobotStatus.ERROR

def test_dispatch_marks_robot_error_when_adapter_raises(registry):
    class FailingAdapter:
        @property
        def robot_id(self):
            return "robot-003"

        def execute(self, action):
            raise RuntimeError("Simulated adapter failure.")

    registry.register(
        RobotDescriptor("robot-003", "Robot Three"),
        FailingAdapter(),
        ["navigation"],
    )
    registry.set_status("robot-003", RobotStatus.AVAILABLE)

    dispatcher = MultiRobotSimulator(registry)
    action = TaskAction("action-006", "navigation", "kitchen")

    with pytest.raises(RuntimeError, match="Simulated adapter failure"):
        dispatcher.dispatch("robot-003", action)

    assert registry.get("robot-003").status == RobotStatus.ERROR

@pytest.mark.parametrize("robot_id", ["", " ", None, 123])
def test_dispatch_rejects_invalid_robot_id(dispatcher, robot_id):
    action = TaskAction("action-007", "navigation", "kitchen")

    with pytest.raises(RobotNotFoundError):
        dispatcher.dispatch(robot_id, action)

@pytest.mark.parametrize("action", [None, "invalid", 123])
def test_dispatch_rejects_invalid_action(dispatcher, action):
    with pytest.raises(TypeError, match="TaskAction"):
        dispatcher.dispatch("robot-001", action)

def test_dispatch_rejects_non_registry():
    with pytest.raises(TypeError, match="RobotRegistry"):
        MultiRobotSimulator(object())

def test_dispatch_does_not_overwrite_external_status_change(registry):
    class OfflineDuringExecutionAdapter:
        @property
        def robot_id(self):
            return "robot-003"

        def execute(self, action):
            registry.set_status("robot-003", RobotStatus.OFFLINE)
            return SimulationResult(True, "Simulated.")

    registry.register(
        RobotDescriptor("robot-003", "Robot Three"),
        OfflineDuringExecutionAdapter(),
        ["navigation"],
    )
    registry.set_status("robot-003", RobotStatus.AVAILABLE)

    dispatcher = MultiRobotSimulator(registry)
    action = TaskAction("action-008", "navigation", "kitchen")

    result = dispatcher.dispatch("robot-003", action)

    assert result.succeeded is True
    assert registry.get("robot-003").status == RobotStatus.OFFLINE

@pytest.mark.parametrize(
    "kwargs",
    [
        {"robot_id": "", "action_id": "a", "succeeded": True, "message": "ok"},
        {"robot_id": "r", "action_id": "", "succeeded": True, "message": "ok"},
        {"robot_id": "r", "action_id": "a", "succeeded": 1, "message": "ok"},
        {"robot_id": "r", "action_id": "a", "succeeded": True, "message": ""},
    ],
)
def test_dispatch_result_rejects_invalid_values(kwargs):
    with pytest.raises(ValueError):
        RobotDispatchResult(**kwargs)

def test_dispatch_rejects_concurrent_execution_on_same_robot(registry):
    execution_started = Event()
    release_execution = Event()

    class BlockingAdapter:
        @property
        def robot_id(self):
            return "robot-003"

        def execute(self, action):
            execution_started.set()
            assert release_execution.wait(timeout=5)
            return SimulationResult(True, "Completed.")

    registry.register(
        RobotDescriptor("robot-003", "Robot Three"),
        BlockingAdapter(),
        ["navigation"],
    )
    registry.set_status("robot-003", RobotStatus.AVAILABLE)

    dispatcher = MultiRobotSimulator(registry)
    action_one = TaskAction("action-009", "navigation", "kitchen")
    action_two = TaskAction("action-010", "navigation", "bedroom")

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(
                dispatcher.dispatch,
                "robot-003",
                action_one,
            )

            assert execution_started.wait(timeout=5)

            with pytest.raises(RobotUnavailableError):
                dispatcher.dispatch("robot-003", action_two)

            release_execution.set()
            result = first.result(timeout=5)

        assert result.succeeded is True
        assert registry.get("robot-003").status == RobotStatus.AVAILABLE
    finally:
        release_execution.set()

def test_stale_dispatch_cannot_finish_a_newer_dispatch(registry):
    first_started = Event()
    second_started = Event()
    release_first = Event()
    release_second = Event()
    counter_lock = Lock()
    execution_count = 0

    class ReusableBlockingAdapter:
        @property
        def robot_id(self):
            return "robot-003"

        def execute(self, action):
            nonlocal execution_count

            with counter_lock:
                execution_count += 1
                current_execution = execution_count

            if current_execution == 1:
                first_started.set()
                assert release_first.wait(timeout=5)
            elif current_execution == 2:
                second_started.set()
                assert release_second.wait(timeout=5)
            else:
                raise AssertionError("Unexpected additional execution.")

            return SimulationResult(True, "Completed.")

    registry.register(
        RobotDescriptor("robot-003", "Robot Three"),
        ReusableBlockingAdapter(),
        ["navigation"],
    )
    registry.set_status("robot-003", RobotStatus.AVAILABLE)

    dispatcher = MultiRobotSimulator(registry)
    first_action = TaskAction("action-013", "navigation", "kitchen")
    second_action = TaskAction("action-014", "navigation", "bedroom")

    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            first = executor.submit(
                dispatcher.dispatch,
                "robot-003",
                first_action,
            )

            assert first_started.wait(timeout=5)

            registry.set_status("robot-003", RobotStatus.OFFLINE)
            registry.set_status("robot-003", RobotStatus.AVAILABLE)

            second = executor.submit(
                dispatcher.dispatch,
                "robot-003",
                second_action,
            )

            assert second_started.wait(timeout=5)

            release_first.set()
            first_result = first.result(timeout=5)

            assert first_result.succeeded is True
            assert registry.get("robot-003").status == RobotStatus.BUSY

            release_second.set()
            second_result = second.result(timeout=5)

        assert second_result.succeeded is True
        assert registry.get("robot-003").status == RobotStatus.AVAILABLE
    finally:
        release_first.set()
        release_second.set()

def test_dispatch_allows_different_robots_to_execute_concurrently(registry):
    barrier = Barrier(2, timeout=5)

    class ConcurrentAdapter:
        def __init__(self, robot_id):
            self._robot_id = robot_id

        @property
        def robot_id(self):
            return self._robot_id

        def execute(self, action):
            barrier.wait()
            return SimulationResult(True, "Completed concurrently.")

    registry.register(
        RobotDescriptor("robot-003", "Robot Three"),
        ConcurrentAdapter("robot-003"),
        ["navigation"],
    )
    registry.register(
        RobotDescriptor("robot-004", "Robot Four"),
        ConcurrentAdapter("robot-004"),
        ["navigation"],
    )

    registry.set_status("robot-003", RobotStatus.AVAILABLE)
    registry.set_status("robot-004", RobotStatus.AVAILABLE)

    dispatcher = MultiRobotSimulator(registry)

    actions = [
        ("robot-003", TaskAction("action-011", "navigation", "kitchen")),
        ("robot-004", TaskAction("action-012", "navigation", "bedroom")),
    ]

    with ThreadPoolExecutor(max_workers=2) as executor:
        futures = [
            executor.submit(dispatcher.dispatch, robot_id, action)
            for robot_id, action in actions
        ]
        results = [future.result(timeout=10) for future in futures]

    assert all(result.succeeded for result in results)
    assert {result.robot_id for result in results} == {
        "robot-003",
        "robot-004",
    }
    assert registry.get("robot-003").status == RobotStatus.AVAILABLE
    assert registry.get("robot-004").status == RobotStatus.AVAILABLE
