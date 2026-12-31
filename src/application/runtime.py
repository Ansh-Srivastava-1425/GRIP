from dataclasses import dataclass, field
from threading import Lock

from src.ai.llm_client import LLMClient
from src.ai.llm_task_interpreter import LLMTaskInterpreter
from src.application.task_repository import TaskRepository
from src.application.task_service import TaskService
from src.core.capability_registry import CapabilityRegistry
from src.core.action_schema_registry import ActionSchemaRegistry
from src.core.task_orchestrator import TaskOrchestrator
from src.core.task_planner import TaskPlanningEngine


@dataclass(frozen=True)
class ApplicationSettings:
    """Configuration shared by the GRIP application."""

    name: str = "GRIP"
    version: str = "0.2.0"
    environment: str = "development"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    ollama_timeout: int = 60


@dataclass
class ApplicationRuntime:
    """Holds the shared dependencies used by the application."""

    settings: ApplicationSettings
    capability_registry: CapabilityRegistry
    action_schema_registry: ActionSchemaRegistry
    task_repository: TaskRepository
    task_planner: TaskPlanningEngine
    task_service: TaskService
    orchestrator: TaskOrchestrator
    execution_lock: Lock = field(default_factory=Lock)


def create_application_runtime(
    settings: ApplicationSettings | None = None,
    llm_interpreter: LLMTaskInterpreter | None = None,
) -> ApplicationRuntime:
    """Construct application dependencies without starting execution."""

    application_settings = settings or ApplicationSettings()
    capability_registry = CapabilityRegistry()
    action_schema_registry = ActionSchemaRegistry()
    task_repository = TaskRepository()

    task_planner = TaskPlanningEngine(
        capability_registry=capability_registry,
        action_schema_registry=action_schema_registry,
    )

    if llm_interpreter is not None:
        interpreter = llm_interpreter
    else:
        llm_client = LLMClient(
            base_url=application_settings.ollama_base_url,
            model=application_settings.ollama_model,
            timeout=application_settings.ollama_timeout,
        )
        interpreter = LLMTaskInterpreter(llm_client=llm_client)

    task_service = TaskService(
        interpreter=interpreter,
        planner=task_planner,
        repository=task_repository,
    )

    orchestrator = TaskOrchestrator(
        capability_registry=capability_registry,
        planner=task_planner,
    )

    return ApplicationRuntime(
        settings=application_settings,
        capability_registry=capability_registry,
        action_schema_registry=action_schema_registry,
        task_repository=task_repository,
        task_planner=task_planner,
        task_service=task_service,
        orchestrator=orchestrator,
    )
