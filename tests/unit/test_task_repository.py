import pytest

from src.application.task_repository import (
    DuplicateTaskError,
    TaskRepository,
)
from src.core.task_models import TaskAction, TaskGraph, TaskPlan, TaskStatus


def create_plan(task_id="task_001"):
    action = TaskAction(
        action_id="action_001",
        capability="device_control",
        target="living_room_light",
    )
    return TaskPlan(
        task_id=task_id,
        user_instruction="Turn off the living room lights",
        graph=TaskGraph(actions={"action_001": action}),
    )


def test_repository_stores_and_retrieves_original_plan():
    repository = TaskRepository()
    plan = create_plan()

    repository.add(plan)

    assert repository.get(plan.task_id) is plan


def test_repository_reflects_execution_state_changes():
    repository = TaskRepository()
    plan = create_plan()

    repository.add(plan)
    plan.actions[0].status = TaskStatus.COMPLETED

    assert repository.get(plan.task_id).actions[0].status == TaskStatus.COMPLETED


def test_repository_rejects_duplicate_task_ids():
    repository = TaskRepository()
    original = create_plan()
    replacement = create_plan()

    repository.add(original)

    with pytest.raises(DuplicateTaskError):
        repository.add(replacement)

    assert repository.get(original.task_id) is original


def test_repository_returns_none_for_unknown_task():
    repository = TaskRepository()

    assert repository.get("missing_task") is None


def test_repository_list_returns_snapshot_of_references():
    repository = TaskRepository()
    plan = create_plan()

    repository.add(plan)
    result = repository.list_all()
    result.clear()

    assert repository.list_all() == [plan]


def test_repository_rejects_invalid_plan_type():
    repository = TaskRepository()

    with pytest.raises(TypeError):
        repository.add("not a task plan")


def test_repository_reports_number_of_registered_plans():
    repository = TaskRepository()

    assert len(repository) == 0

    repository.add(create_plan("task_001"))
    repository.add(create_plan("task_002"))

    assert len(repository) == 2
