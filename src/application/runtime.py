import os
from dataclasses import dataclass, field
from threading import Lock

from src.ai.llm_client import LLMClient
from src.ai.llm_task_interpreter import LLMTaskInterpreter
from src.application.task_repository import TaskRepository
from src.application.robot_assignment_service import RobotAssignmentService
from src.application.task_service import TaskService
from src.core.capability_registry import CapabilityRegistry
from src.core.action_schema_registry import ActionSchemaRegistry
from src.core.task_orchestrator import TaskOrchestrator
from src.core.task_planner import TaskPlanningEngine
from src.robotics.registry import RobotRegistry
from src.simulation.multi_robot_simulator import MultiRobotSimulator


@dataclass(frozen=True)
class ApplicationSettings:
    """Configuration shared by the GRIP application."""

    name: str = "GRIP"
    version: str = "0.5.0"
    environment: str = "development"
    ollama_base_url: str = "http://localhost:11434"
    ollama_model: str = "qwen2.5:7b"
    ollama_timeout: int = 60

    @classmethod
    def from_environment(cls) -> "ApplicationSettings":
        """Build application settings from environment variables."""

        timeout_value = os.environ.get("GRIP_OLLAMA_TIMEOUT", "60")

        try:
            timeout = int(timeout_value)
        except (TypeError, ValueError) as exc:
            raise ValueError(
                "GRIP_OLLAMA_TIMEOUT must be a positive integer."
            ) from exc

        if timeout <= 0:
            raise ValueError(
                "GRIP_OLLAMA_TIMEOUT must be a positive integer."
            )

        return cls(
            environment=os.environ.get(
                "GRIP_ENVIRONMENT",
                "development",
            ),
            ollama_base_url=os.environ.get(
                "GRIP_OLLAMA_BASE_URL",
                "http://localhost:11434",
            ),
            ollama_model=os.environ.get(
                "GRIP_OLLAMA_MODEL",
                "qwen2.5:7b",
            ),
            ollama_timeout=timeout,
        )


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
    robot_registry: RobotRegistry
    robot_assignment_service: RobotAssignmentService
    execution_lock: Lock = field(default_factory=Lock)


def create_application_runtime(
    settings: ApplicationSettings | None = None,
    llm_interpreter: LLMTaskInterpreter | None = None,
) -> ApplicationRuntime:
    """Construct application dependencies without starting execution."""

    application_settings = (
        settings
        if settings is not None
        else ApplicationSettings.from_environment()
    )

    capability_registry = CapabilityRegistry()
    action_schema_registry = ActionSchemaRegistry()
    task_repository = TaskRepository()
    robot_registry = RobotRegistry()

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

    multi_robot_simulator = MultiRobotSimulator(robot_registry)
    orchestrator = TaskOrchestrator(
        capability_registry=capability_registry,
        planner=task_planner,
        multi_robot_simulator=multi_robot_simulator,
    )
    robot_assignment_service = RobotAssignmentService(robot_registry)

    return ApplicationRuntime(
        settings=application_settings,
        capability_registry=capability_registry,
        action_schema_registry=action_schema_registry,
        task_repository=task_repository,
        task_planner=task_planner,
        task_service=task_service,
        orchestrator=orchestrator,
        robot_registry=robot_registry,
        robot_assignment_service=robot_assignment_service,
    )
