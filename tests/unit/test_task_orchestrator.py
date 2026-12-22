from src.core.capability_registry import CapabilityRegistry
from src.core.task_models import (
    TaskAction,
    TaskDependency,
    TaskGraph,
    TaskPlan,
    TaskStatus,
)

from src.core.task_orchestrator import TaskOrchestrator
import pytest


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
    )

    action_3 = TaskAction(
        action_id="action_003",
        capability="object_placement",
        target="bookshelf",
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
