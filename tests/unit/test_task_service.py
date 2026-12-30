import pytest
from unittest.mock import Mock

from src.ai.llm_task_interpreter import LLMTaskInterpreter
from src.application.task_repository import DuplicateTaskError, TaskRepository
from src.application.task_service import TaskService, TaskValidationError
from src.core.capability_registry import CapabilityRegistry
from src.core.action_schema_registry import ActionSchemaRegistry
from src.core.task_models import TaskAction, TaskGraph, TaskPlan, TaskStatus
from src.core.task_planner import TaskPlanningEngine


def create_plan(
    capability="device_control",
    target="living_room_light",
):
    action = TaskAction(
        action_id="action_001",
        capability=capability,
        target=target,
        parameters=(
            {"operation": "turn_off"}
            if capability == "device_control"
            else {}
        ),
    )

    return TaskPlan(
        task_id="task_001",
        user_instruction="Turn off the living room light",
        graph=TaskGraph(actions={"action_001": action}),
    )


def create_service(plan):
    interpreter = Mock(spec=LLMTaskInterpreter)
    interpreter.interpret.return_value = plan

    registry = CapabilityRegistry()
    registry.register(
        "device_control",
        ["living_room_light"],
    )

    planner = TaskPlanningEngine(
        capability_registry=registry,
        action_schema_registry=ActionSchemaRegistry(),
    )
    repository = TaskRepository()

    service = TaskService(
        interpreter=interpreter,
        planner=planner,
        repository=repository,
    )

    return service, interpreter, repository


def test_plan_task_interprets_validates_and_stores_plan():
    plan = create_plan()
    service, interpreter, repository = create_service(plan)

    result = service.plan_task("Turn off the living room light")

    interpreter.interpret.assert_called_once_with(
        "Turn off the living room light"
    )
    assert result is plan
    assert result.status == TaskStatus.VALIDATED
    assert repository.get(plan.task_id) is plan


def test_plan_task_rejects_unsupported_capability_target():
    plan = create_plan(
        capability="navigation",
        target="kitchen",
    )
    service, _, repository = create_service(plan)

    with pytest.raises(TaskValidationError) as exc_info:
        service.plan_task("Go to the kitchen")

    assert exc_info.value.issues
    assert plan.status == TaskStatus.PENDING
    assert len(repository) == 0


def test_plan_task_does_not_store_plan_when_validation_fails():
    plan = create_plan(target="unknown_device")
    service, _, repository = create_service(plan)

    with pytest.raises(TaskValidationError):
        service.plan_task("Turn off the unknown device")

    assert repository.get(plan.task_id) is None
    assert len(repository) == 0


def test_plan_task_propagates_interpreter_errors():
    service, interpreter, repository = create_service(create_plan())
    interpreter.interpret.side_effect = RuntimeError("Interpreter failed")

    with pytest.raises(RuntimeError, match="Interpreter failed"):
        service.plan_task("Turn off the living room light")

    assert len(repository) == 0


def test_plan_task_rejects_duplicate_repository_task_id():
    plan = create_plan()
    service, _, repository = create_service(plan)
    repository.add(plan)

    with pytest.raises(DuplicateTaskError):
        service.plan_task("Turn off the living room light")

    assert len(repository) == 1
    assert plan.status == TaskStatus.PENDING



def test_plan_task_keeps_plan_pending_when_repository_storage_fails():
    plan = create_plan()
    service, _, repository = create_service(plan)

    repository.add = Mock(side_effect=RuntimeError("Storage unavailable"))

    with pytest.raises(RuntimeError, match="Storage unavailable"):
        service.plan_task("Turn off the living room light")

    assert plan.status == TaskStatus.PENDING
    assert len(repository) == 0


def test_plan_task_rejects_invalid_action_schema_without_storing():
    action = TaskAction(
        action_id="action_001",
        capability="device_control",
        target="living_room_light",
        parameters={"operation": "restart"},
    )
    plan = TaskPlan(
        task_id="task_002",
        user_instruction="Restart the living room light",
        graph=TaskGraph(actions={"action_001": action}),
    )

    interpreter = Mock(spec=LLMTaskInterpreter)
    interpreter.interpret.return_value = plan

    registry = CapabilityRegistry()
    registry.register("device_control", ["living_room_light"])

    planner = TaskPlanningEngine(
        capability_registry=registry,
        action_schema_registry=ActionSchemaRegistry(),
    )
    repository = TaskRepository()

    service = TaskService(
        interpreter=interpreter,
        planner=planner,
        repository=repository,
    )

    with pytest.raises(TaskValidationError) as exc_info:
        service.plan_task("Restart the living room light")

    assert any(
        issue.code == "UNSUPPORTED_OPERATION"
        for issue in exc_info.value.issues
    )
    assert plan.status == TaskStatus.PENDING
    assert repository.get(plan.task_id) is None
    assert len(repository) == 0
