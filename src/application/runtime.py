from dataclasses import dataclass

from src.core.capability_registry import CapabilityRegistry
from src.core.task_orchestrator import TaskOrchestrator

from src.application.task_repository import TaskRepository


@dataclass(frozen=True)
class ApplicationSettings:
    """Configuration shared by the GRIP application."""

    name: str = "GRIP"
    version: str = "0.2.0"
    environment: str = "development"


@dataclass
class ApplicationRuntime:
    """Holds the shared dependencies used by the application."""

    settings: ApplicationSettings
    capability_registry: CapabilityRegistry
    task_repository: TaskRepository
    orchestrator: TaskOrchestrator


def create_application_runtime(
    settings: ApplicationSettings | None = None,
) -> ApplicationRuntime:
    """Construct the application dependencies without starting execution."""

    application_settings = settings or ApplicationSettings()

    capability_registry = CapabilityRegistry()
    task_repository = TaskRepository()

    orchestrator = TaskOrchestrator(
        capability_registry=capability_registry,
    )

    return ApplicationRuntime(
        settings=application_settings,
        capability_registry=capability_registry,
        task_repository=task_repository,
        orchestrator=orchestrator,
    )
