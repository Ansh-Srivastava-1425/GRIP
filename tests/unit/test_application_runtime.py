from src.application.runtime import (
    ApplicationSettings,
    create_application_runtime,
)


def test_runtime_constructs_all_shared_dependencies():
    runtime = create_application_runtime()

    assert runtime.capability_registry is not None
    assert runtime.task_repository is not None
    assert runtime.orchestrator is not None


def test_runtime_shares_capability_registry_with_orchestrator():
    runtime = create_application_runtime()

    assert (
        runtime.orchestrator.planner.capability_registry
        is runtime.capability_registry
    )


def test_runtime_uses_default_application_settings():
    runtime = create_application_runtime()

    assert runtime.settings == ApplicationSettings()
    assert runtime.settings.name == "GRIP"
    assert runtime.settings.version == "0.2.0"
    assert runtime.settings.environment == "development"


def test_runtime_accepts_explicit_application_settings():
    settings = ApplicationSettings(
        name="GRIP Test",
        version="0.2.1",
        environment="testing",
    )

    runtime = create_application_runtime(settings)

    assert runtime.settings is settings


def test_runtime_starts_with_an_empty_task_repository():
    runtime = create_application_runtime()

    assert len(runtime.task_repository) == 0


def test_runtime_starts_without_registered_capabilities():
    runtime = create_application_runtime()

    assert runtime.capability_registry.list_capabilities() == {}
