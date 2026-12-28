import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src.api.app import create_app
from src.api.schemas import (
    HealthResponse,
    CapabilityListResponse,
    CapabilityResponse,
    TaskActionResponse,
    TaskDependencyResponse,
    TaskDetailResponse,
    TaskListResponse,
    TaskSummaryResponse,
)
from src.application.runtime import (
    ApplicationSettings,
    create_application_runtime,
)
from src.core.task_models import (
    TaskAction,
    TaskDependency,
    TaskGraph,
    TaskPlan,
    TaskStatus,
)


def test_health_endpoint_reports_api_availability():
    client = TestClient(create_app())

    response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_system_endpoint_returns_application_settings():
    settings = ApplicationSettings(
        name="GRIP Test",
        version="9.1.0",
        environment="testing",
    )
    runtime = create_application_runtime(settings=settings)
    client = TestClient(create_app(runtime=runtime))

    response = client.get("/api/v1/system")

    assert response.status_code == 200
    assert response.json() == {
        "name": "GRIP Test",
        "version": "9.1.0",
        "environment": "testing",
    }


def test_app_uses_the_injected_runtime():
    runtime = create_application_runtime()

    app = create_app(runtime=runtime)

    assert app.state.runtime is runtime


def test_app_creates_a_runtime_when_none_is_injected():
    app = create_app()

    assert app.state.runtime is not None
    assert app.state.runtime.settings == ApplicationSettings()


def test_capabilities_endpoint_returns_registered_capabilities():
    runtime = create_application_runtime()
    runtime.capability_registry.register("move", ["mobile_base", "arm"])
    runtime.capability_registry.register("grasp", ["arm"])
    client = TestClient(create_app(runtime=runtime))

    response = client.get("/api/v1/capabilities")

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {"name": "grasp", "targets": ["arm"]},
            {"name": "move", "targets": ["arm", "mobile_base"]},
        ],
        "total": 2,
    }


def test_capabilities_endpoint_returns_empty_collection():
    client = TestClient(create_app())

    response = client.get("/api/v1/capabilities")

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}


def test_task_list_endpoint_returns_empty_collection():
    client = TestClient(create_app())

    response = client.get("/api/v1/tasks")

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}


def test_task_list_endpoint_returns_registered_task_summaries():
    runtime = create_application_runtime()
    plan = TaskPlan(
        task_id="task-001",
        user_instruction="Move the box to the table",
        graph=TaskGraph(
            actions={
                "action-001": TaskAction(
                    action_id="action-001",
                    capability="move",
                    target="mobile_base",
                ),
                "action-002": TaskAction(
                    action_id="action-002",
                    capability="grasp",
                    target="arm",
                ),
            }
        ),
        status=TaskStatus.VALIDATED,
    )
    runtime.task_repository.add(plan)
    client = TestClient(create_app(runtime=runtime))

    response = client.get("/api/v1/tasks")

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {
                "task_id": "task-001",
                "user_instruction": "Move the box to the table",
                "status": "validated",
                "action_count": 2,
            }
        ],
        "total": 1,
    }


def test_task_detail_returns_actions_and_dependencies():
    runtime = create_application_runtime()
    plan = TaskPlan(
        task_id="task-002",
        user_instruction="Pick up the object",
        graph=TaskGraph(
            actions={
                "action-001": TaskAction(
                    action_id="action-001",
                    capability="move",
                    target="mobile_base",
                    parameters={"internal": "must-not-be-exposed"},
                    status=TaskStatus.COMPLETED,
                ),
                "action-002": TaskAction(
                    action_id="action-002",
                    capability="grasp",
                    target="arm",
                    status=TaskStatus.INTERRUPTED,
                    failure_reason="Execution outcome is uncertain.",
                ),
            },
            dependencies=[
                TaskDependency(
                    prerequisite_action_id="action-001",
                    dependent_action_id="action-002",
                )
            ],
        ),
        status=TaskStatus.INTERRUPTED,
    )
    runtime.task_repository.add(plan)
    client = TestClient(create_app(runtime=runtime))

    response = client.get("/api/v1/tasks/task-002")

    assert response.status_code == 200
    assert response.json() == {
        "task_id": "task-002",
        "user_instruction": "Pick up the object",
        "status": "interrupted",
        "actions": [
            {
                "action_id": "action-001",
                "capability": "move",
                "target": "mobile_base",
                "status": "completed",
                "failure_reason": None,
            },
            {
                "action_id": "action-002",
                "capability": "grasp",
                "target": "arm",
                "status": "interrupted",
                "failure_reason": "Execution outcome is uncertain.",
            },
        ],
        "dependencies": [
            {
                "prerequisite_action_id": "action-001",
                "dependent_action_id": "action-002",
            }
        ],
    }
    assert "parameters" not in response.text
    assert "must-not-be-exposed" not in response.text


def test_unknown_task_returns_standardized_not_found_error():
    client = TestClient(create_app())

    response = client.get("/api/v1/tasks/unknown-task")

    assert response.status_code == 404
    assert response.json() == {
        "error": {
            "code": "RESOURCE_NOT_FOUND",
            "message": "The requested resource was not found.",
        }
    }



def test_validation_error_returns_safe_standardized_response():
    app = create_app()

    def validation_probe(value: int):
        return {"value": value}

    app.add_api_route(
        "/_test/validation",
        validation_probe,
        methods=["GET"],
    )
    client = TestClient(app)

    response = client.get(
        "/_test/validation",
        params={"value": "not-an-integer"},
    )

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "The request contains invalid or missing data.",
        }
    }
    assert "not-an-integer" not in response.text
    assert "int_parsing" not in response.text


def test_unexpected_error_returns_safe_standardized_response():
    app = create_app()

    def internal_error_probe():
        raise RuntimeError("sensitive internal exception detail")

    app.add_api_route(
        "/_test/internal-error",
        internal_error_probe,
        methods=["GET"],
    )
    client = TestClient(app, raise_server_exceptions=False)

    response = client.get("/_test/internal-error")

    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "INTERNAL_SERVER_ERROR",
            "message": "An unexpected internal error occurred.",
        }
    }
    assert "sensitive internal exception detail" not in response.text


def test_http_error_does_not_expose_internal_details():
    from fastapi import HTTPException

    app = create_app()

    def forbidden_probe():
        raise HTTPException(
            status_code=403,
            detail="sensitive authorization information",
        )

    app.add_api_route(
        "/_test/forbidden",
        forbidden_probe,
        methods=["GET"],
    )
    client = TestClient(app)

    response = client.get("/_test/forbidden")

    assert response.status_code == 403
    assert response.json() == {
        "error": {
            "code": "HTTP_ERROR",
            "message": "The request could not be completed.",
        }
    }
    assert "sensitive authorization information" not in response.text


def test_openapi_documents_explicit_response_models_for_all_endpoints():
    client = TestClient(create_app())

    response = client.get("/openapi.json")

    assert response.status_code == 200
    openapi = response.json()

    expected_models = {
        "/api/v1/health": "HealthResponse",
        "/api/v1/system": "SystemInfoResponse",
        "/api/v1/capabilities": "CapabilityListResponse",
        "/api/v1/tasks": "TaskListResponse",
        "/api/v1/tasks/{task_id}": "TaskDetailResponse",
    }

    for path, model_name in expected_models.items():
        response_schema = (
            openapi["paths"][path]["get"]["responses"]["200"]
            ["content"]["application/json"]["schema"]
        )

        assert response_schema["$ref"] == (
            f"#/components/schemas/{model_name}"
        )
        assert model_name in openapi["components"]["schemas"]


def test_health_response_schema_accepts_only_ok_status():
    assert HealthResponse(status="ok").status == "ok"

    with pytest.raises(ValidationError):
        HealthResponse(status="healthy")


def test_task_summary_schema_rejects_unknown_status():
    with pytest.raises(ValidationError):
        TaskSummaryResponse(
            task_id="task-003",
            user_instruction="Move the robot",
            status="unknown",
            action_count=0,
        )



def test_api_response_collections_are_immutable_and_serialize_as_json_arrays():
    capability = CapabilityResponse(name="grasp", targets=["arm"])
    capabilities = CapabilityListResponse(items=[capability], total=1)

    task_summary = TaskSummaryResponse(
        task_id="task-001",
        user_instruction="Pick up the object",
        status=TaskStatus.VALIDATED,
        action_count=1,
    )
    tasks = TaskListResponse(items=[task_summary], total=1)

    task_detail = TaskDetailResponse(
        task_id="task-001",
        user_instruction="Pick up the object",
        status=TaskStatus.VALIDATED,
        actions=[
            TaskActionResponse(
                action_id="action-001",
                capability="grasp",
                target="arm",
                status=TaskStatus.PENDING,
                failure_reason=None,
            )
        ],
        dependencies=[
            TaskDependencyResponse(
                prerequisite_action_id="action-001",
                dependent_action_id="action-002",
            )
        ],
    )

    collections = (
        capability.targets,
        capabilities.items,
        tasks.items,
        task_detail.actions,
        task_detail.dependencies,
    )

    for collection in collections:
        with pytest.raises(AttributeError):
            collection.append(None)

    assert capabilities.model_dump(mode="json") == {
        "items": [{"name": "grasp", "targets": ["arm"]}],
        "total": 1,
    }
    assert tasks.model_dump(mode="json")["items"][0]["task_id"] == "task-001"

    task_json = task_detail.model_dump(mode="json")
    assert isinstance(task_json["actions"], list)
    assert isinstance(task_json["dependencies"], list)
