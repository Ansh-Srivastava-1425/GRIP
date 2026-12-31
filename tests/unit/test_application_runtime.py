from unittest.mock import Mock

from src.ai.llm_client import LLMClient
from src.ai.llm_task_interpreter import LLMTaskInterpreter
from src.application.runtime import (
    ApplicationSettings,
    create_application_runtime,
)
from src.application.task_service import TaskService
from src.core.action_schema_registry import ActionSchemaRegistry
from src.core.task_planner import TaskPlanningEngine


def test_runtime_constructs_all_shared_dependencies():
    runtime = create_application_runtime()

    assert runtime.capability_registry is not None
    assert runtime.action_schema_registry is not None
    assert runtime.task_repository is not None
    assert runtime.task_planner is not None
    assert runtime.task_service is not None
    assert runtime.orchestrator is not None


def test_runtime_shares_capability_registry_with_planner():
    runtime = create_application_runtime()

    assert runtime.task_planner.capability_registry is runtime.capability_registry


def test_runtime_shares_planner_between_service_and_orchestrator():
    runtime = create_application_runtime()

    assert runtime.task_service.planner is runtime.task_planner
    assert runtime.orchestrator.planner is runtime.task_planner


def test_runtime_shares_repository_with_task_service():
    runtime = create_application_runtime()

    assert runtime.task_service.repository is runtime.task_repository


def test_runtime_uses_default_application_settings():
    runtime = create_application_runtime()

    assert runtime.settings == ApplicationSettings()
    assert runtime.settings.name == "GRIP"
    assert runtime.settings.version == "0.2.0"
    assert runtime.settings.environment == "development"


def test_runtime_uses_default_ollama_configuration():
    runtime = create_application_runtime()

    client = runtime.task_service.interpreter.llm_client

    assert isinstance(client, LLMClient)
    assert client.base_url == "http://localhost:11434"
    assert client.model == "qwen2.5:7b"
    assert client.timeout == 60


def test_runtime_accepts_explicit_application_settings():
    settings = ApplicationSettings(
        name="GRIP Test",
        version="0.2.1",
        environment="testing",
    )

    runtime = create_application_runtime(settings)

    assert runtime.settings is settings


def test_runtime_passes_custom_ollama_configuration():
    settings = ApplicationSettings(
        ollama_base_url="http://127.0.0.1:11434",
        ollama_model="qwen2.5:14b",
        ollama_timeout=120,
    )

    runtime = create_application_runtime(settings)

    client = runtime.task_service.interpreter.llm_client

    assert client.base_url == "http://127.0.0.1:11434"
    assert client.model == "qwen2.5:14b"
    assert client.timeout == 120


def test_runtime_starts_with_an_empty_task_repository():
    runtime = create_application_runtime()

    assert len(runtime.task_repository) == 0


def test_runtime_starts_without_registered_capabilities():
    runtime = create_application_runtime()

    assert runtime.capability_registry.list_capabilities() == {}


def test_runtime_uses_default_llm_interpreter():
    runtime = create_application_runtime()

    assert isinstance(runtime.task_service.interpreter, LLMTaskInterpreter)


def test_runtime_accepts_injected_llm_interpreter():
    interpreter = Mock(spec=LLMTaskInterpreter)

    runtime = create_application_runtime(
        llm_interpreter=interpreter,
    )

    assert runtime.task_service.interpreter is interpreter


def test_runtime_uses_one_shared_task_planner():
    runtime = create_application_runtime()

    assert isinstance(runtime.task_planner, TaskPlanningEngine)
    assert runtime.task_service.planner is runtime.orchestrator.planner


def test_runtime_shares_action_schema_registry_with_planner():
    runtime = create_application_runtime()

    assert isinstance(
        runtime.action_schema_registry,
        ActionSchemaRegistry,
    )
    assert (
        runtime.task_planner.action_schema_registry
        is runtime.action_schema_registry
    )


def test_runtime_provides_an_execution_lock():
    runtime = create_application_runtime()

    assert runtime.execution_lock.acquire(blocking=False)

    runtime.execution_lock.release()


def test_runtime_instances_have_independent_execution_locks():
    first_runtime = create_application_runtime()
    second_runtime = create_application_runtime()

    assert first_runtime.execution_lock is not second_runtime.execution_lock
