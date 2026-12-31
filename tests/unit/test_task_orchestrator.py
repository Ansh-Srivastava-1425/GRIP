import pytest

from src.core.capability_registry import CapabilityRegistry
from src.core.task_models import (
    TaskAction,
    TaskDependency,
    TaskGraph,
    TaskPlan,
    TaskStatus,
)
from src.core.task_orchestrator import TaskOrchestrator
from src.simulation.robot_simulator import (
    RobotSimulator,
    SimulationResult,
)


def test_orchestrator_starts_ready_actions():
    action_1 = TaskAction(
        action_id="action_001",
        capability="object_detection",
        target="red_book",
    )

    action_2 = TaskAction(
        action_id="action_002",
        capability="object_manipulation",
        target="red_book",
        parameters={"operation": "pick"},
    )

    graph = TaskGraph(
        actions={
            "action_001": action_1,
            "action_002": action_2,
        },
        dependencies=[
            TaskDependency("action_001", "action_002"),
        ],
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Find and pick up the red book",
        graph=graph,
    )

    orchestrator = TaskOrchestrator()

    started_actions = orchestrator.start_ready_actions(plan)

    assert [
        action.action_id for action in started_actions
    ] == ["action_001"]

    assert action_1.status == TaskStatus.EXECUTING
    assert action_2.status == TaskStatus.PENDING

def test_orchestrator_handles_successful_action():
    action = TaskAction(
        action_id="action_003",
        capability="object_detection",
        target="red_book",
    )

    orchestrator = TaskOrchestrator()

    orchestrator.execution_manager.transition_action(
        action,
        TaskStatus.VALIDATED,
    )
    orchestrator.execution_manager.transition_action(
        action,
        TaskStatus.EXECUTING,
    )

    orchestrator.report_action_result(action, succeeded=True)

    assert action.status == TaskStatus.COMPLETED


def test_orchestrator_handles_failed_action():
    action = TaskAction(
        action_id="action_004",
        capability="object_manipulation",
        target="red_book",
    )

    orchestrator = TaskOrchestrator()

    orchestrator.execution_manager.transition_action(
        action,
        TaskStatus.VALIDATED,
    )
    orchestrator.execution_manager.transition_action(
        action,
        TaskStatus.EXECUTING,
    )

    orchestrator.report_action_result(action, succeeded=False)

    assert action.status == TaskStatus.FAILED

def test_orchestrator_blocks_dependent_actions_after_failure():
    action_1 = TaskAction(
        action_id="action_001",
        capability="object_detection",
        target="red_book",
    )

    action_2 = TaskAction(
        action_id="action_002",
        capability="object_manipulation",
        target="red_book",
        parameters={"operation": "pick"},
    )

    action_3 = TaskAction(
        action_id="action_003",
        capability="object_manipulation",
        target="bookshelf",
        parameters={
            "operation": "place",
            "object": "red_book",
        },
    )

    graph = TaskGraph(
        actions={
            "action_001": action_1,
            "action_002": action_2,
            "action_003": action_3,
        },
        dependencies=[
            TaskDependency("action_001", "action_002"),
            TaskDependency("action_002", "action_003"),
        ],
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Find, pick up, and place the red book",
        graph=graph,
    )

    orchestrator = TaskOrchestrator()

    orchestrator.start_ready_actions(plan)

    orchestrator.report_action_result(
        action_1,
        succeeded=False,
        failure_reason="Book not detected.",
    )

    blocked_actions = orchestrator.update_blocked_actions(plan)

    assert action_1.status == TaskStatus.FAILED
    assert action_2.status == TaskStatus.BLOCKED
    assert action_3.status == TaskStatus.BLOCKED

    assert len(blocked_actions) == 2

def test_orchestrator_generates_failure_report():
    action_1 = TaskAction(
        action_id="action_001",
        capability="object_detection",
        target="red_book",
    )

    action_2 = TaskAction(
        action_id="action_002",
        capability="object_manipulation",
        target="red_book",
        parameters={"operation": "pick"},
    )

    graph = TaskGraph(
        actions={
            "action_001": action_1,
            "action_002": action_2,
        },
        dependencies=[
            TaskDependency("action_001", "action_002"),
        ],
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Find and pick up the red book",
        graph=graph,
    )

    orchestrator = TaskOrchestrator()

    orchestrator.start_ready_actions(plan)

    orchestrator.report_action_result(
        action_1,
        succeeded=False,
        failure_reason="Book not detected.",
    )

    report = orchestrator.generate_failure_report(
        plan,
        action_1,
    )

    assert report.task_id == "task_001"
    assert report.failed_action_id == "action_001"
    assert report.failure_reason == "Book not detected."
    assert report.blocked_action_ids == ["action_002"]
    assert report.task_status == "failed"

def test_failure_report_updates_task_status():
    action = TaskAction(
        action_id="action_001",
        capability="object_detection",
        target="red_book",
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Find the red book",
        graph=TaskGraph(
            actions={"action_001": action}
        ),
    )

    orchestrator = TaskOrchestrator()

    orchestrator.start_ready_actions(plan)

    orchestrator.report_action_result(
        action,
        succeeded=False,
        failure_reason="Book not detected.",
    )

    orchestrator.generate_failure_report(plan, action)

    assert plan.status == TaskStatus.FAILED

def test_repeated_failure_reports_remain_consistent():
    action_1 = TaskAction(
        action_id="action_001",
        capability="object_detection",
        target="red_book",
    )

    action_2 = TaskAction(
        action_id="action_002",
        capability="object_manipulation",
        target="red_book",
        parameters={"operation": "pick"},
    )

    graph = TaskGraph(
        actions={
            "action_001": action_1,
            "action_002": action_2,
        },
        dependencies=[
            TaskDependency("action_001", "action_002"),
        ],
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Find and pick up the red book",
        graph=graph,
    )

    orchestrator = TaskOrchestrator()

    orchestrator.start_ready_actions(plan)

    orchestrator.report_action_result(
        action_1,
        succeeded=False,
        failure_reason="Book not detected.",
    )

    first_report = orchestrator.generate_failure_report(
        plan, action_1
    )

    second_report = orchestrator.generate_failure_report(
        plan, action_1
    )

    assert first_report.blocked_action_ids == ["action_002"]
    assert second_report.blocked_action_ids == ["action_002"]
    assert second_report.task_status == "failed"
    assert action_2.status == TaskStatus.BLOCKED

def test_orchestrator_rejects_result_for_non_executing_action():
    action = TaskAction(
        action_id="action_005",
        capability="object_detection",
        target="red_book",
    )

    orchestrator = TaskOrchestrator()

    with pytest.raises(ValueError):
        orchestrator.report_action_result(
            action,
            succeeded=True,
        )

    assert action.status == TaskStatus.PENDING


def test_orchestrator_rejects_unsupported_capability():
    registry = CapabilityRegistry()
    registry.register(
        "object_detection",
        ["red_book"],
    )

    action = TaskAction(
        action_id="action_001",
        capability="object_manipulation",
        target="red_book",
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Pick up the red book",
        graph=TaskGraph(
            actions={"action_001": action}
        ),
    )

    orchestrator = TaskOrchestrator(
        capability_registry=registry
    )

    with pytest.raises(ValueError):
        orchestrator.start_ready_actions(plan)

    assert action.status == TaskStatus.PENDING

def test_execute_plan_successfully():
    registry = CapabilityRegistry()
    registry.register("navigation", ["kitchen"])
    registry.register("device_control", ["living_room_light"])

    orchestrator = TaskOrchestrator(
        capability_registry=registry,
        robot_executor=RobotSimulator(simulation_delay=0),
    )

    action1 = TaskAction(
        action_id="1",
        capability="navigation",
        target="kitchen",
    )

    action2 = TaskAction(
        action_id="2",
        capability="device_control",
        target="living_room_light",
        parameters={"operation": "turn_on"},
    )

    plan = TaskPlan(
        task_id="test-task",
        user_instruction="Go to the kitchen and turn on the light.",
        graph=TaskGraph(
            actions={
                "1": action1,
                "2": action2,
            },
            dependencies=[
                TaskDependency("1", "2"),
            ],
        ),
    )

    result = orchestrator.execute_plan(plan)

    assert result.status == TaskStatus.COMPLETED
    assert action1.status == TaskStatus.COMPLETED
    assert action2.status == TaskStatus.COMPLETED


def test_execute_plan_blocks_dependent_action_after_failure():
    registry = CapabilityRegistry()
    registry.register("device_control", ["living_room_light"])
    registry.register("navigation", ["kitchen"])

    class FailingExecutor:
        def execute(self, action):
            return SimulationResult(
                succeeded=False,
                message="Device failed to turn off.",
            )

    orchestrator = TaskOrchestrator(
        capability_registry=registry,
        robot_executor=FailingExecutor(),
    )

    action1 = TaskAction(
        action_id="1",
        capability="device_control",
        target="living_room_light",
        parameters={"operation": "turn_off"},
    )

    action2 = TaskAction(
        action_id="2",
        capability="navigation",
        target="kitchen",
    )

    plan = TaskPlan(
        task_id="failure-task",
        user_instruction="Turn off the light and then go to the kitchen.",
        graph=TaskGraph(
            actions={
                "1": action1,
                "2": action2,
            },
            dependencies=[
                TaskDependency("1", "2"),
            ],
        ),
    )

    result = orchestrator.execute_plan(plan)

    assert result.status == TaskStatus.FAILED
    assert action1.status == TaskStatus.FAILED
    assert action2.status == TaskStatus.BLOCKED
    assert action1.failure_reason == "Device failed to turn off."


def test_execute_plan_continues_independent_actions_after_failure():
    registry = CapabilityRegistry()
    registry.register("navigation", ["kitchen"])
    registry.register("device_control", ["living_room_light"])

    class PartiallyFailingExecutor:
        def __init__(self):
            self.calls = []

        def execute(self, action):
            self.calls.append(action.action_id)

            if action.action_id == "1":
                return SimulationResult(
                    succeeded=False,
                    message="Light operation failed.",
                )

            return SimulationResult(
                succeeded=True,
                message="Navigation completed.",
            )

    executor = PartiallyFailingExecutor()
    orchestrator = TaskOrchestrator(
        capability_registry=registry,
        robot_executor=executor,
    )

    action_1 = TaskAction(
        action_id="1",
        capability="device_control",
        target="living_room_light",
        parameters={"operation": "turn_off"},
    )
    action_2 = TaskAction(
        action_id="2",
        capability="navigation",
        target="kitchen",
    )

    plan = TaskPlan(
        task_id="independent-failure-task",
        user_instruction="Turn off the light and go to the kitchen.",
        graph=TaskGraph(
            actions={"1": action_1, "2": action_2},
        ),
    )

    result = orchestrator.execute_plan(plan)

    assert executor.calls == ["1", "2"]
    assert action_1.status == TaskStatus.FAILED
    assert action_2.status == TaskStatus.COMPLETED
    assert result.status == TaskStatus.FAILED


def test_execute_plan_handles_unexpected_executor_exception():
    registry = CapabilityRegistry()
    registry.register(
        "navigation",
        ["kitchen", "bedroom", "living_room"],
    )

    class FailingExecutor:
        def __init__(self):
            self.calls = []

        def execute(self, action):
            self.calls.append(action.action_id)
            raise RuntimeError("Robot communication lost.")

    executor = FailingExecutor()

    orchestrator = TaskOrchestrator(
        capability_registry=registry,
        robot_executor=executor,
    )

    action1 = TaskAction(
        action_id="1",
        capability="navigation",
        target="kitchen",
    )

    action2 = TaskAction(
        action_id="2",
        capability="navigation",
        target="bedroom",
    )

    action3 = TaskAction(
        action_id="3",
        capability="navigation",
        target="living_room",
    )

    plan = TaskPlan(
        task_id="interruption-task",
        user_instruction="Navigate to the kitchen, bedroom and living room.",
        graph=TaskGraph(
            actions={
                "1": action1,
                "2": action2,
                "3": action3,
            },
            dependencies=[
                TaskDependency("1", "3"),
            ],
        ),
    )

    with pytest.raises(
        RuntimeError,
        match="Robot communication lost.",
    ):
        orchestrator.execute_plan(plan)

    assert action1.status == TaskStatus.INTERRUPTED
    assert action2.status == TaskStatus.PENDING
    assert action3.status == TaskStatus.BLOCKED

    assert plan.status == TaskStatus.INTERRUPTED
    assert action1.failure_reason == (
        "Execution was interrupted; the outcome is uncertain "
        "and requires state reconciliation."
    )
    assert executor.calls == ["1"]


def test_execute_plan_refuses_to_resume_interrupted_plan():
    registry = CapabilityRegistry()
    registry.register("navigation", ["kitchen"])

    class TrackingExecutor:
        def __init__(self):
            self.calls = []

        def execute(self, action):
            self.calls.append(action.action_id)

    executor = TrackingExecutor()

    orchestrator = TaskOrchestrator(
        capability_registry=registry,
        robot_executor=executor,
    )

    action = TaskAction(
        action_id="1",
        capability="navigation",
        target="kitchen",
        status=TaskStatus.INTERRUPTED,
    )

    plan = TaskPlan(
        task_id="resume-safety-task",
        user_instruction="Navigate to the kitchen",
        graph=TaskGraph(actions={"1": action}),
        status=TaskStatus.INTERRUPTED,
    )

    with pytest.raises(
        ValueError,
        match="reconciling the robot's physical state",
    ):
        orchestrator.execute_plan(plan)

    assert executor.calls == []
    assert action.status == TaskStatus.INTERRUPTED


def _build_robot_aware_orchestrator(adapter):
    from src.integrations.simulator.adapter import SimulatorAdapter
    from src.robotics.models import RobotDescriptor, RobotStatus
    from src.robotics.registry import RobotRegistry
    from src.simulation.multi_robot_simulator import MultiRobotSimulator

    capability_registry = CapabilityRegistry()
    capability_registry.register("navigation", ["kitchen", "bedroom"])

    robot_registry = RobotRegistry()
    robot_registry.register(
        RobotDescriptor("robot-001", "Test Robot"),
        adapter,
        ["navigation"],
    )
    robot_registry.set_status("robot-001", RobotStatus.AVAILABLE)

    orchestrator = TaskOrchestrator(
        capability_registry=capability_registry,
        multi_robot_simulator=MultiRobotSimulator(robot_registry),
    )

    return orchestrator, robot_registry


def test_robot_aware_execution_preflights_all_assignments_before_starting():
    from src.robotics.models import RobotStatus
    from src.simulation.robot_simulator import SimulationResult

    class TrackingAdapter:
        robot_id = "robot-001"

        def __init__(self):
            self.calls = []

        def execute(self, action):
            self.calls.append(action.action_id)
            return SimulationResult(True, "Completed.")

    adapter = TrackingAdapter()
    orchestrator, registry = _build_robot_aware_orchestrator(adapter)

    first = TaskAction(
        action_id="first",
        capability="navigation",
        target="kitchen",
        robot_id="robot-001",
    )
    second = TaskAction(
        action_id="second",
        capability="navigation",
        target="bedroom",
    )
    plan = TaskPlan(
        task_id="preflight-task",
        user_instruction="Visit the kitchen and bedroom.",
        graph=TaskGraph(actions={"first": first, "second": second}),
        status=TaskStatus.VALIDATED,
    )

    from src.core.task_orchestrator import RobotAssignmentPreflightError

    with pytest.raises(
        RobotAssignmentPreflightError,
        match="has no assigned robot",
    ):
        orchestrator.execute_plan(plan)

    assert adapter.calls == []
    assert plan.status == TaskStatus.VALIDATED
    assert first.status == TaskStatus.PENDING
    assert second.status == TaskStatus.PENDING
    assert registry.get("robot-001").status == RobotStatus.AVAILABLE


def test_robot_aware_execution_dispatches_and_persists_results():
    from src.simulation.robot_simulator import SimulationResult

    class TrackingAdapter:
        robot_id = "robot-001"

        def __init__(self):
            self.calls = []

        def execute(self, action):
            self.calls.append(action.action_id)
            return SimulationResult(
                True,
                f"Simulated {action.target}.",
            )

    adapter = TrackingAdapter()
    orchestrator, registry = _build_robot_aware_orchestrator(adapter)

    first = TaskAction(
        action_id="first",
        capability="navigation",
        target="kitchen",
        robot_id="robot-001",
    )
    second = TaskAction(
        action_id="second",
        capability="navigation",
        target="bedroom",
        robot_id="robot-001",
    )
    plan = TaskPlan(
        task_id="dispatch-task",
        user_instruction="Visit the kitchen and bedroom.",
        graph=TaskGraph(actions={"first": first, "second": second}),
        status=TaskStatus.VALIDATED,
    )

    result = orchestrator.execute_plan(plan)

    assert result.status == TaskStatus.COMPLETED
    assert adapter.calls == ["first", "second"]
    assert first.robot_id == "robot-001"
    assert second.robot_id == "robot-001"
    assert first.result_message == "Simulated kitchen."
    assert second.result_message == "Simulated bedroom."
    assert first.status == TaskStatus.COMPLETED
    assert second.status == TaskStatus.COMPLETED
    assert registry.get("robot-001").status.value == "available"


def test_robot_aware_execution_persists_simulator_failure():
    from src.simulation.robot_simulator import SimulationResult

    class FailingAdapter:
        robot_id = "robot-001"

        def execute(self, action):
            return SimulationResult(False, "Navigation failed.")

    orchestrator, _ = _build_robot_aware_orchestrator(FailingAdapter())

    action = TaskAction(
        action_id="failed-action",
        capability="navigation",
        target="kitchen",
        robot_id="robot-001",
    )
    plan = TaskPlan(
        task_id="failed-dispatch-task",
        user_instruction="Visit the kitchen.",
        graph=TaskGraph(actions={"failed-action": action}),
        status=TaskStatus.VALIDATED,
    )

    result = orchestrator.execute_plan(plan)

    assert result.status == TaskStatus.FAILED
    assert action.status == TaskStatus.FAILED
    assert action.robot_id == "robot-001"
    assert action.result_message == "Navigation failed."
    assert action.failure_reason == "Navigation failed."


def test_robot_aware_execution_marks_adapter_exception_interrupted():
    from src.robotics.models import RobotStatus

    class InterruptingAdapter:
        robot_id = "robot-001"

        def execute(self, action):
            raise RuntimeError("Simulator connection lost.")

    orchestrator, registry = _build_robot_aware_orchestrator(
        InterruptingAdapter()
    )

    action = TaskAction(
        action_id="interrupted-action",
        capability="navigation",
        target="kitchen",
        robot_id="robot-001",
    )
    plan = TaskPlan(
        task_id="interrupted-dispatch-task",
        user_instruction="Visit the kitchen.",
        graph=TaskGraph(actions={"interrupted-action": action}),
        status=TaskStatus.VALIDATED,
    )

    with pytest.raises(RuntimeError, match="Simulator connection lost"):
        orchestrator.execute_plan(plan)

    assert plan.status == TaskStatus.INTERRUPTED
    assert action.status == TaskStatus.INTERRUPTED
    assert action.robot_id == "robot-001"
    assert action.result_message == action.failure_reason
    assert registry.get("robot-001").status == RobotStatus.ERROR
