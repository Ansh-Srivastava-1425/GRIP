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
from src.core.action_schema_registry import ActionSchemaRegistry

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

def test_planner_requires_all_prerequisites_to_be_completed():
    action_1 = TaskAction(
        action_id="action_001",
        capability="object_detection",
        target="red_book",
        status=TaskStatus.COMPLETED,
    )

    action_2 = TaskAction(
        action_id="action_002",
        capability="navigation",
        target="bookshelf",
    )

    action_3 = TaskAction(
        action_id="action_003",
        capability="object_manipulation",
        target="red_book",
    )

    plan = TaskPlan(
        task_id="task_multiple_prerequisites",
        user_instruction="Find the book, navigate to the shelf, and pick it up.",
        graph=TaskGraph(
            actions={
                "action_001": action_1,
                "action_002": action_2,
                "action_003": action_3,
            },
            dependencies=[
                TaskDependency("action_001", "action_003"),
                TaskDependency("action_002", "action_003"),
            ],
        ),
    )

    ready_actions = TaskPlanningEngine().get_ready_actions(plan)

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


def test_planner_rejects_unsupported_action_operation():
    action = TaskAction(
        action_id="action_001",
        capability="device_control",
        target="living_room_light",
        parameters={"operation": "restart"},
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Restart the living room light",
        graph=TaskGraph(actions={"action_001": action}),
    )

    planner = TaskPlanningEngine(
        action_schema_registry=ActionSchemaRegistry(),
    )

    issues = planner.validate(plan)

    assert any(issue.code == "UNSUPPORTED_OPERATION" for issue in issues)


def test_planner_rejects_unexpected_action_parameters():
    action = TaskAction(
        action_id="action_001",
        capability="navigation",
        target="kitchen",
        parameters={"speed": "fast"},
    )

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Navigate to the kitchen quickly",
        graph=TaskGraph(actions={"action_001": action}),
    )

    planner = TaskPlanningEngine(
        action_schema_registry=ActionSchemaRegistry(),
    )

    issues = planner.validate(plan)

    assert any(issue.code == "UNEXPECTED_PARAMETER" for issue in issues)


def test_planner_rejects_non_string_action_id():
    action = TaskAction(
        action_id=123,
        capability="navigation",
        target="kitchen",
    )
    plan = TaskPlan(
        task_id="task_invalid_id",
        user_instruction="Navigate to kitchen",
        graph=TaskGraph(actions={"action_001": action}),
    )

    planner = TaskPlanningEngine(
        capability_registry=CapabilityRegistry(),
        action_schema_registry=ActionSchemaRegistry(),
    )

    issues = planner.validate(plan)

    assert any(
        issue.code == "INVALID_FIELD_TYPE"
        and issue.message == "Action ID must be a string."
        for issue in issues
    )


def test_planner_rejects_non_string_capability():
    action = TaskAction(
        action_id="action_001",
        capability=123,
        target="kitchen",
    )
    plan = TaskPlan(
        task_id="task_invalid_capability",
        user_instruction="Navigate to kitchen",
        graph=TaskGraph(actions={"action_001": action}),
    )

    planner = TaskPlanningEngine(
        capability_registry=CapabilityRegistry(),
        action_schema_registry=ActionSchemaRegistry(),
    )

    issues = planner.validate(plan)

    assert any(
        issue.code == "INVALID_FIELD_TYPE"
        and issue.message == "Action capability must be a string."
        for issue in issues
    )


def test_planner_rejects_non_string_target():
    action = TaskAction(
        action_id="action_001",
        capability="navigation",
        target=123,
    )
    plan = TaskPlan(
        task_id="task_invalid_target",
        user_instruction="Navigate to kitchen",
        graph=TaskGraph(actions={"action_001": action}),
    )

    planner = TaskPlanningEngine(
        capability_registry=CapabilityRegistry(),
        action_schema_registry=ActionSchemaRegistry(),
    )

    issues = planner.validate(plan)

    assert any(
        issue.code == "INVALID_FIELD_TYPE"
        and issue.message == "Action target must be a string."
        for issue in issues
    )


def test_planner_rejects_non_task_plan():
    planner = TaskPlanningEngine()

    issues = planner.validate({"task": "invalid"})

    assert any(issue.code == "INVALID_TASK_PLAN" for issue in issues)


def test_planner_rejects_invalid_graph():
    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Invalid graph",
    )
    plan.graph = None

    issues = TaskPlanningEngine().validate(plan)

    assert any(issue.code == "INVALID_TASK_GRAPH" for issue in issues)


def test_planner_rejects_non_dictionary_action_collection():
    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Invalid actions",
    )
    plan.graph.actions = []

    issues = TaskPlanningEngine().validate(plan)

    assert any(
        issue.code == "INVALID_ACTION_COLLECTION"
        for issue in issues
    )


def test_planner_rejects_non_task_action_graph_member():
    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Invalid action",
        graph=TaskGraph(actions={"action_001": "invalid"}),
    )

    issues = TaskPlanningEngine().validate(plan)

    assert any(issue.code == "INVALID_ACTION_TYPE" for issue in issues)


def test_planner_rejects_non_list_dependency_collection():
    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Invalid dependencies",
    )
    plan.graph.dependencies = {}

    issues = TaskPlanningEngine().validate(plan)

    assert any(
        issue.code == "INVALID_DEPENDENCY_COLLECTION"
        for issue in issues
    )


def test_planner_rejects_non_task_dependency_member():
    action = TaskAction(
        action_id="action_001",
        capability="navigation",
        target="kitchen",
    )
    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Invalid dependency",
        graph=TaskGraph(
            actions={"action_001": action},
            dependencies=["invalid"],
        ),
    )

    issues = TaskPlanningEngine().validate(plan)

    assert any(
        issue.code == "INVALID_DEPENDENCY_TYPE"
        for issue in issues
    )


def test_planner_rejects_non_string_dependency_endpoints():
    action = TaskAction(
        action_id="action_001",
        capability="navigation",
        target="kitchen",
    )
    dependency = TaskDependency(
        prerequisite_action_id=123,
        dependent_action_id="action_001",
    )
    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Invalid dependency endpoints",
        graph=TaskGraph(
            actions={"action_001": action},
            dependencies=[dependency],
        ),
    )

    issues = TaskPlanningEngine().validate(plan)

    assert any(
        issue.code == "INVALID_DEPENDENCY_ENDPOINT_TYPE"
        for issue in issues
    )


def test_planner_rejects_unhashable_dependency_endpoints():
    action = TaskAction(
        action_id="action_001",
        capability="navigation",
        target="kitchen",
    )
    dependency = TaskDependency(
        prerequisite_action_id=["action_001"],
        dependent_action_id="action_001",
    )
    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Unhashable dependency endpoint",
        graph=TaskGraph(
            actions={"action_001": action},
            dependencies=[dependency],
        ),
    )

    issues = TaskPlanningEngine().validate(plan)

    assert any(
        issue.code == "INVALID_DEPENDENCY_ENDPOINT_TYPE"
        for issue in issues
    )


def test_planner_rejects_non_dictionary_action_parameters():
    action = TaskAction(
        action_id="action_001",
        capability="navigation",
        target="kitchen",
        parameters=["invalid"],
    )
    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Invalid parameters",
        graph=TaskGraph(actions={"action_001": action}),
    )

    issues = TaskPlanningEngine().validate(plan)

    assert any(issue.code == "INVALID_PARAMETER_TYPE" for issue in issues)


def test_planner_rejects_invalid_action_status():
    action = TaskAction(
        action_id="action_001",
        capability="navigation",
        target="kitchen",
    )
    action.status = "pending"

    plan = TaskPlan(
        task_id="task_001",
        user_instruction="Invalid status",
        graph=TaskGraph(actions={"action_001": action}),
    )

    issues = TaskPlanningEngine().validate(plan)

    assert any(
        issue.code == "INVALID_FIELD_TYPE"
        and "status" in issue.message.lower()
        for issue in issues
    )


def test_planner_handles_long_dependency_chain():
    action_count = 1500
    actions = {
        f"action_{index:04d}": TaskAction(
            action_id=f"action_{index:04d}",
            capability="navigation",
            target="kitchen",
        )
        for index in range(action_count)
    }
    dependencies = [
        TaskDependency(
            prerequisite_action_id=f"action_{index:04d}",
            dependent_action_id=f"action_{index + 1:04d}",
        )
        for index in range(action_count - 1)
    ]
    plan = TaskPlan(
        task_id="task_long_chain",
        user_instruction="Test a long dependency chain",
        graph=TaskGraph(actions=actions, dependencies=dependencies),
    )

    execution_order = TaskPlanningEngine().get_execution_order(plan)

    assert len(execution_order) == action_count
    assert execution_order[0].action_id == "action_0000"
    assert execution_order[-1].action_id == f"action_{action_count - 1:04d}"


def test_planner_detects_cycle_in_large_dependency_graph():
    action_count = 1500
    actions = {
        f"action_{index:04d}": TaskAction(
            action_id=f"action_{index:04d}",
            capability="navigation",
            target="kitchen",
        )
        for index in range(action_count)
    }
    dependencies = [
        TaskDependency(
            prerequisite_action_id=f"action_{index:04d}",
            dependent_action_id=f"action_{index + 1:04d}",
        )
        for index in range(action_count - 1)
    ]
    dependencies.append(
        TaskDependency(
            prerequisite_action_id=f"action_{action_count - 1:04d}",
            dependent_action_id="action_0000",
        )
    )
    plan = TaskPlan(
        task_id="task_large_cycle",
        user_instruction="Test a large circular dependency",
        graph=TaskGraph(actions=actions, dependencies=dependencies),
    )

    issues = TaskPlanningEngine().validate(plan)

    assert any(issue.code == "CIRCULAR_DEPENDENCY" for issue in issues)


def test_planner_rejects_whitespace_padded_capability_without_registries():
    action = TaskAction(
        action_id="action_001",
        capability=" navigation ",
        target="kitchen",
    )
    plan = TaskPlan(
        task_id="task_padded_capability",
        user_instruction="Navigate to the kitchen",
        graph=TaskGraph(actions={"action_001": action}),
    )

    issues = TaskPlanningEngine().validate(plan)

    assert [issue.code for issue in issues] == ["INVALID_CAPABILITY"]


def test_planner_rejects_whitespace_padded_capability_without_duplicate_registry_issues():
    from src.core.action_schema_registry import ActionSchemaRegistry
    from src.core.capability_registry import CapabilityRegistry

    registry = CapabilityRegistry()
    registry.register(
        capability="navigation",
        targets=["kitchen"],
    )
    action = TaskAction(
        action_id="action_001",
        capability=" navigation ",
        target="kitchen",
    )
    plan = TaskPlan(
        task_id="task_padded_capability_registry",
        user_instruction="Navigate to the kitchen",
        graph=TaskGraph(actions={"action_001": action}),
    )

    planner = TaskPlanningEngine(
        capability_registry=registry,
        action_schema_registry=ActionSchemaRegistry(),
    )
    issues = planner.validate(plan)

    assert [issue.code for issue in issues] == ["INVALID_CAPABILITY"]
