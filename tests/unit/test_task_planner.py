from src.core.task_models import (
    TaskAction,
    TaskDependency,
    TaskGraph,
    TaskPlan,
    TaskStatus,
)

from src.core.task_planner import TaskPlanningEngine
from src.core.task_execution import TaskExecutionManager
from src.core.capability_registry import CapabilityRegistry

def test_empty_task_plan_is_invalid():
    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Test empty plan",
        graph=TaskGraph(),
    )

    planner = TaskPlanningEngine()
    issues = planner.validate(plan)

    assert len(issues) == 1
    assert issues[0].code == "EMPTY_PLAN"


def test_task_plan_stores_action_dependencies():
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

    dependency = TaskDependency(
        prerequisite_action_id="action_001",
        dependent_action_id="action_002",
    )

    graph = TaskGraph(
        actions={
            "action_001": action_1,
            "action_002": action_2,
        },
        dependencies=[dependency],
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Pick up the book and place it on the shelf",
        graph=graph,
    )

    assert len(plan.actions) == 2
    assert len(plan.graph.dependencies) == 1

def test_planner_rejects_empty_plan():
    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Test empty plan",
        graph=TaskGraph(),
    )

    planner = TaskPlanningEngine()
    issues = planner.validate(plan)

    assert len(issues) == 1
    assert issues[0].code == "EMPTY_PLAN"

def test_planner_detects_missing_dependency_action():
    action = TaskAction(
        action_id="action_001",
        capability="object_manipulation",
        target="red_book",
    )

    dependency = TaskDependency(
        prerequisite_action_id="action_999",
        dependent_action_id="action_001",
    )

    graph = TaskGraph(
        actions={"action_001": action},
        dependencies=[dependency],
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Pick up the book",
        graph=graph,
    )

    planner = TaskPlanningEngine()
    issues = planner.validate(plan)

    assert any(issue.code == "MISSING_ACTION" for issue in issues)

def test_planner_detects_self_dependency():
    action = TaskAction(
        action_id="action_001",
        capability="object_manipulation",
        target="red_book",
    )

    dependency = TaskDependency(
        prerequisite_action_id="action_001",
        dependent_action_id="action_001",
    )

    graph = TaskGraph(
        actions={"action_001": action},
        dependencies=[dependency],
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Pick up the book",
        graph=graph,
    )

    planner = TaskPlanningEngine()
    issues = planner.validate(plan)

    assert any(issue.code == "SELF_DEPENDENCY" for issue in issues)

def test_planner_detects_circular_dependency():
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

    action_3 = TaskAction(
        action_id="action_003",
        capability="device_control",
        target="living_room_light",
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
            TaskDependency("action_003", "action_001"),
        ],
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Test circular dependencies",
        graph=graph,
    )

    planner = TaskPlanningEngine()
    issues = planner.validate(plan)

    assert any(issue.code == "CIRCULAR_DEPENDENCY" for issue in issues)


def test_planner_accepts_valid_task_plan():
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

    dependency = TaskDependency(
        prerequisite_action_id="action_001",
        dependent_action_id="action_002",
    )

    graph = TaskGraph(
        actions={
            "action_001": action_1,
            "action_002": action_2,
        },
        dependencies=[dependency],
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Find and pick up the red book",
        graph=graph,
    )

    planner = TaskPlanningEngine()
    issues = planner.validate(plan)

    assert issues == []

def test_planner_returns_correct_execution_order():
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
        capability="object_manipulation",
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
        user_instruction="Find, pick up and place the book",
        graph=graph,
    )

    planner = TaskPlanningEngine()
    ordered_actions = planner.get_execution_order(plan)

    assert [
        action.action_id for action in ordered_actions
    ] == [
        "action_001",
        "action_002",
        "action_003",
    ]

def test_planner_identifies_ready_actions():
    action_1 = TaskAction(
        action_id="action_001",
        capability="object_detection",
        target="red_book",
        status=TaskStatus.COMPLETED,
    )

    action_2 = TaskAction(
        action_id="action_002",
        capability="object_manipulation",
        target="red_book",
    )

    action_3 = TaskAction(
        action_id="action_003",
        capability="object_manipulation",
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
        user_instruction="Find, pick up and place the book",
        graph=graph,
    )

    planner = TaskPlanningEngine()
    ready_actions = planner.get_ready_actions(plan)

    assert [
        action.action_id for action in ready_actions
    ] == ["action_002"]

def test_completing_action_unlocks_next_action():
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

    planner = TaskPlanningEngine()
    manager = TaskExecutionManager()

    # Initially, only the first action is ready.
    ready_actions = planner.get_ready_actions(plan)

    assert [
        action.action_id for action in ready_actions
    ] == ["action_001"]

    # Complete the first action.
    manager.transition_action(action_1, TaskStatus.VALIDATED)
    manager.transition_action(action_1, TaskStatus.EXECUTING)
    manager.transition_action(action_1, TaskStatus.COMPLETED)

    # Now the second action should become ready.
    ready_actions = planner.get_ready_actions(plan)

    assert [
        action.action_id for action in ready_actions
    ] == ["action_002"]


def test_planner_blocks_transitive_dependents():
    action_1 = TaskAction(
        action_id="action_001",
        capability="object_detection",
        target="red_book",
        status=TaskStatus.FAILED,
    )

    action_2 = TaskAction(
        action_id="action_002",
        capability="object_manipulation",
        target="red_book",
    )

    action_3 = TaskAction(
        action_id="action_003",
        capability="object_manipulation",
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
        user_instruction="Find, pick up and place the book",
        graph=graph,
    )

    planner = TaskPlanningEngine()
    blocked_actions = planner.get_blocked_actions(plan)

    assert [
        action.action_id for action in blocked_actions
    ] == ["action_002", "action_003"]

def test_planner_accepts_supported_capability():
    registry = CapabilityRegistry()
    registry.register(
        capability="navigation",
        targets=["kitchen", "bedroom"],
    )

    action = TaskAction(
        action_id="action_001",
        capability="navigation",
        target="kitchen",
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Move to the kitchen",
        graph=TaskGraph(actions={"action_001": action}),
    )

    planner = TaskPlanningEngine(capability_registry=registry)
    issues = planner.validate(plan)

    assert not any(issue.code == "UNSUPPORTED_ACTION" for issue in issues)


def test_planner_rejects_unsupported_capability():
    registry = CapabilityRegistry()
    registry.register(
        capability="navigation",
        targets=["kitchen"],
    )

    action = TaskAction(
        action_id="action_001",
        capability="object_manipulation",
        target="red_book",
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Pick up the book",
        graph=TaskGraph(actions={"action_001": action}),
    )

    planner = TaskPlanningEngine(capability_registry=registry)
    issues = planner.validate(plan)

    assert any(issue.code == "UNSUPPORTED_ACTION" for issue in issues)


def test_planner_rejects_unsupported_target():
    registry = CapabilityRegistry()
    registry.register(
        capability="navigation",
        targets=["kitchen"],
    )

    action = TaskAction(
        action_id="action_001",
        capability="navigation",
        target="mars",
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Move to Mars",
        graph=TaskGraph(actions={"action_001": action}),
    )

    planner = TaskPlanningEngine(capability_registry=registry)
    issues = planner.validate(plan)

    assert any(issue.code == "UNSUPPORTED_ACTION" for issue in issues)


def test_planner_detects_action_id_key_mismatch():
    action = TaskAction(
        action_id="action_001",
        capability="navigation",
        target="kitchen",
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Move to the kitchen",
        graph=TaskGraph(
            actions={
                "wrong_key": action,
            }
        ),
    )

    planner = TaskPlanningEngine()
    issues = planner.validate(plan)

    assert any(
        issue.code == "ACTION_ID_MISMATCH"
        for issue in issues
    )


def test_planner_detects_duplicate_dependencies():
    action_1 = TaskAction(
        action_id="action_001",
        capability="navigation",
        target="kitchen",
    )

    action_2 = TaskAction(
        action_id="action_002",
        capability="object_detection",
        target="red_cup",
    )

    dependency = TaskDependency(
        prerequisite_action_id="action_001",
        dependent_action_id="action_002",
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Navigate to the kitchen and detect a red cup",
        graph=TaskGraph(
            actions={
                "action_001": action_1,
                "action_002": action_2,
            },
            dependencies=[
                dependency,
                dependency,
            ],
        ),
    )

    planner = TaskPlanningEngine()
    issues = planner.validate(plan)

    assert any(
        issue.code == "DUPLICATE_DEPENDENCY"
        for issue in issues
    )


def test_planner_detects_empty_action_id():
    action = TaskAction(
        action_id="",
        capability="navigation",
        target="kitchen",
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Navigate to the kitchen",
        graph=TaskGraph(
            actions={"": action},
        ),
    )

    planner = TaskPlanningEngine()
    issues = planner.validate(plan)

    assert any(
        issue.code == "EMPTY_ACTION_ID"
        for issue in issues
    )


def test_planner_detects_empty_capability():
    action = TaskAction(
        action_id="action_001",
        capability="",
        target="kitchen",
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Perform a task in the kitchen",
        graph=TaskGraph(
            actions={"action_001": action},
        ),
    )

    planner = TaskPlanningEngine()
    issues = planner.validate(plan)

    assert any(
        issue.code == "EMPTY_CAPABILITY"
        for issue in issues
    )


def test_planner_detects_empty_target():
    action = TaskAction(
        action_id="action_001",
        capability="move_to",
        target="",
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Move to the kitchen",
        graph=TaskGraph(
            actions={"action_001": action},
        ),
    )

    planner = TaskPlanningEngine()
    issues = planner.validate(plan)

    assert any(
        issue.code == "EMPTY_TARGET"
        for issue in issues
    )

def test_planner_blocks_transitive_dependents_of_interrupted_action():
    action_1 = TaskAction(
        action_id="action_001",
        capability="object_detection",
        target="red_book",
        status=TaskStatus.INTERRUPTED,
    )

    action_2 = TaskAction(
        action_id="action_002",
        capability="object_manipulation",
        target="red_book",
    )

    action_3 = TaskAction(
        action_id="action_003",
        capability="object_manipulation",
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
        user_instruction="Find, pick up and place the book",
        graph=graph,
    )

    planner = TaskPlanningEngine()
    blocked_actions = planner.get_blocked_actions(plan)

    assert [
        action.action_id for action in blocked_actions
    ] == ["action_002", "action_003"]
