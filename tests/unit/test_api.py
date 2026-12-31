from concurrent.futures import ThreadPoolExecutor
from threading import Event
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from src.ai.llm_task_interpreter import (
    LLMTaskInterpretationError,
    LLMTaskInterpreter,
)
from src.api.app import create_app
from src.api.schemas import (
    HealthResponse,
    RobotListResponse,
    RobotResponse,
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
from src.robotics.models import RobotDescriptor, RobotStatus
from src.integrations.simulator.adapter import SimulatorAdapter
from src.simulation.robot_simulator import RobotSimulator
from src.simulation.multi_robot_simulator import MultiRobotSimulator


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


def test_robots_endpoint_returns_empty_collection():
    client = TestClient(create_app())

    response = client.get("/api/v1/robots")

    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0}


def test_robots_endpoint_returns_sorted_safe_robot_snapshots():
    runtime = create_application_runtime()
    simulator = RobotSimulator()

    runtime.robot_registry.register(
        RobotDescriptor(
            robot_id="robot-002",
            name="Inspection Robot",
            manufacturer="GRIP Labs",
            model="Scout",
            description="Indoor inspection simulator.",
        ),
        SimulatorAdapter("robot-002", simulator),
        capabilities=["object_detection", "navigation"],
    )
    runtime.robot_registry.register(
        RobotDescriptor("robot-001", "Mobile Robot"),
        SimulatorAdapter("robot-001", simulator),
        capabilities=["navigation"],
    )
    runtime.robot_registry.set_status("robot-002", RobotStatus.AVAILABLE)
    runtime.robot_registry.set_status("robot-001", RobotStatus.OFFLINE)
    client = TestClient(create_app(runtime=runtime))

    response = client.get("/api/v1/robots")

    assert response.status_code == 200
    assert response.json() == {
        "items": [
            {
                "robot_id": "robot-001",
                "name": "Mobile Robot",
                "manufacturer": None,
                "model": None,
                "description": None,
                "status": "offline",
                "capabilities": ["navigation"],
            },
            {
                "robot_id": "robot-002",
                "name": "Inspection Robot",
                "manufacturer": "GRIP Labs",
                "model": "Scout",
                "description": "Indoor inspection simulator.",
                "status": "available",
                "capabilities": ["navigation", "object_detection"],
            },
        ],
        "total": 2,
    }
    assert "adapter" not in response.text
    assert "reservation_token" not in response.text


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
                "robot_id": None,
                "result_message": None,
            },
            {
                "action_id": "action-002",
                "capability": "grasp",
                "target": "arm",
                "status": "interrupted",
                "failure_reason": "Execution outcome is uncertain.",
                "robot_id": None,
                "result_message": None,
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
        "/api/v1/robots": "RobotListResponse",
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

    task_responses = openapi["paths"]["/api/v1/tasks"]["post"]["responses"]

    assert task_responses["201"]["content"]["application/json"]["schema"]["$ref"] == (
        "#/components/schemas/TaskDetailResponse"
    )
    validation_schema = (
        task_responses["422"]["content"]["application/json"]["schema"]
    )
    assert {
        reference["$ref"]
        for reference in validation_schema["oneOf"]
    } == {
        "#/components/schemas/APIErrorResponse",
        "#/components/schemas/TaskValidationErrorResponse",
    }
    assert task_responses["502"]["content"]["application/json"]["schema"]["$ref"] == (
        "#/components/schemas/APIErrorResponse"
    )

    assignment_operation = openapi["paths"][
        "/api/v1/tasks/{task_id}/assignments"
    ]["post"]
    assert assignment_operation["requestBody"]["content"][
        "application/json"
    ]["schema"]["$ref"] == "#/components/schemas/TaskAssignmentRequest"

    assignment_responses = assignment_operation["responses"]
    assert assignment_responses["200"]["content"][
        "application/json"
    ]["schema"]["$ref"] == "#/components/schemas/TaskDetailResponse"
    for response_code in ("404", "409"):
        assert assignment_responses[response_code]["content"][
            "application/json"
        ]["schema"]["$ref"] == "#/components/schemas/APIErrorResponse"

    execution_responses = openapi["paths"][
        "/api/v1/tasks/{task_id}/execute"
    ]["post"]["responses"]

    assert execution_responses["200"]["content"]["application/json"]["schema"]["$ref"] == (
        "#/components/schemas/TaskDetailResponse"
    )

    for response_code in ("404", "409", "500", "503"):
        assert execution_responses[response_code]["content"][
            "application/json"
        ]["schema"]["$ref"] == "#/components/schemas/APIErrorResponse"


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

    with pytest.raises(ValidationError):
        CapabilityResponse(name="grasp", targets=["arm"], unexpected="value")

    with pytest.raises(ValidationError):
        capability.name = "modified"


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


def create_task_planning_runtime(plan=None, interpreter_error=None):
    interpreter = Mock(spec=LLMTaskInterpreter)

    if interpreter_error is not None:
        interpreter.interpret.side_effect = interpreter_error
    else:
        interpreter.interpret.return_value = plan

    runtime = create_application_runtime(llm_interpreter=interpreter)
    runtime.capability_registry.register(
        "device_control",
        ["living_room_light"],
    )

    return runtime, interpreter


def create_api_test_plan(target="living_room_light"):
    return TaskPlan(
        task_id="task-api-001",
        user_instruction="Turn off the living room light",
        graph=TaskGraph(
            actions={
                "action-api-001": TaskAction(
                    action_id="action-api-001",
                    capability="device_control",
                    target=target,
                    parameters={"operation": "turn_off"},
                )
            }
        ),
    )


def test_task_creation_endpoint_creates_and_returns_validated_plan():
    plan = create_api_test_plan()
    runtime, interpreter = create_task_planning_runtime(plan=plan)
    client = TestClient(create_app(runtime=runtime))

    response = client.post(
        "/api/v1/tasks",
        json={"instruction": "  Turn off the living room light  "},
    )

    assert response.status_code == 201
    assert response.json() == {
        "task_id": "task-api-001",
        "user_instruction": "Turn off the living room light",
        "status": "validated",
        "actions": [
            {
                "action_id": "action-api-001",
                "capability": "device_control",
                "target": "living_room_light",
                "status": "pending",
                "failure_reason": None,
                "robot_id": None,
                "result_message": None,
            }
        ],
        "dependencies": [],
    }
    interpreter.interpret.assert_called_once_with(
        "Turn off the living room light"
    )
    assert runtime.task_repository.get("task-api-001") is plan
    assert "parameters" not in response.text
    assert "turn_off" not in response.text


def test_task_creation_endpoint_returns_safe_validation_error():
    plan = create_api_test_plan(target="unknown_device")
    runtime, interpreter = create_task_planning_runtime(plan=plan)
    client = TestClient(create_app(runtime=runtime))

    response = client.post(
        "/api/v1/tasks",
        json={"instruction": "Turn off the unknown device"},
    )

    assert response.status_code == 422
    payload = response.json()
    assert payload["error"]["code"] == "TASK_VALIDATION_FAILED"
    assert payload["error"]["message"] == (
        "The proposed task plan failed validation."
    )
    assert payload["error"]["issues"]
    assert all(
        issue["action_id"] == "action-api-001"
        for issue in payload["error"]["issues"]
    )
    assert "unknown_device" not in response.text
    assert runtime.task_repository.get("task-api-001") is None
    interpreter.interpret.assert_called_once()


def test_task_creation_endpoint_returns_safe_interpretation_error():
    runtime, interpreter = create_task_planning_runtime(
        interpreter_error=LLMTaskInterpretationError(
            "sensitive interpreter detail"
        )
    )
    client = TestClient(create_app(runtime=runtime))

    response = client.post(
        "/api/v1/tasks",
        json={"instruction": "Turn off the living room light"},
    )

    assert response.status_code == 502
    assert response.json() == {
        "error": {
            "code": "TASK_INTERPRETATION_FAILED",
            "message": "The task instruction could not be interpreted.",
        }
    }
    assert "sensitive interpreter detail" not in response.text
    assert len(runtime.task_repository) == 0
    interpreter.interpret.assert_called_once()


@pytest.mark.parametrize(
    "instruction",
    ["", "   ", "x" * 2001],
)
def test_task_creation_endpoint_rejects_invalid_instructions(instruction):
    runtime, interpreter = create_task_planning_runtime(
        plan=create_api_test_plan()
    )
    client = TestClient(create_app(runtime=runtime))

    response = client.post(
        "/api/v1/tasks",
        json={"instruction": instruction},
    )

    assert response.status_code == 422
    assert response.json() == {
        "error": {
            "code": "VALIDATION_ERROR",
            "message": "The request contains invalid or missing data.",
        }
    }
    interpreter.interpret.assert_not_called()
    assert len(runtime.task_repository) == 0

def create_executable_api_runtime(plan=None, adapter=None):
    plan = plan or create_api_test_plan()
    runtime, _ = create_task_planning_runtime(plan=plan)

    selected_adapter = adapter or SimulatorAdapter(
        "robot-api-001",
        RobotSimulator(simulation_delay=0),
    )
    runtime.robot_registry.register(
        RobotDescriptor("robot-api-001", "API Test Robot"),
        selected_adapter,
        capabilities=["device_control"],
    )
    runtime.robot_registry.set_status(
        "robot-api-001",
        RobotStatus.AVAILABLE,
    )

    plan.status = TaskStatus.VALIDATED
    runtime.task_repository.add(plan)
    runtime.robot_assignment_service.assign(
        plan,
        {"action-api-001": "robot-api-001"},
    )
    return runtime


def test_task_assignment_endpoint_assigns_robot_and_returns_task_detail():
    plan = create_api_test_plan()
    runtime = create_executable_api_runtime(plan)
    client = TestClient(create_app(runtime=runtime))

    response = client.post(
        "/api/v1/tasks/task-api-001/assignments",
        json={
            "assignments": [
                {
                    "action_id": "action-api-001",
                    "robot_id": "robot-api-001",
                }
            ]
        },
    )

    assert response.status_code == 200
    action = response.json()["actions"][0]
    assert action["robot_id"] == "robot-api-001"
    assert action["result_message"] is None
    assert response.json()["status"] == "validated"


def test_task_assignment_endpoint_rejects_incomplete_batch_atomically():
    plan = create_api_test_plan()
    runtime = create_executable_api_runtime(plan)

    plan.graph.actions["action-api-002"] = TaskAction(
        action_id="action-api-002",
        capability="device_control",
        target="bedroom_light",
        parameters={"operation": "turn_off"},
    )
    plan.actions[0].robot_id = None
    client = TestClient(create_app(runtime=runtime))

    response = client.post(
        "/api/v1/tasks/task-api-001/assignments",
        json={
            "assignments": [
                {
                    "action_id": "action-api-001",
                    "robot_id": "robot-api-001",
                }
            ]
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ROBOT_ASSIGNMENT_REJECTED"
    assert all(action.robot_id is None for action in plan.actions)


def test_task_assignment_endpoint_rejects_unknown_action():
    plan = create_api_test_plan()
    runtime = create_executable_api_runtime(plan)
    client = TestClient(create_app(runtime=runtime))

    response = client.post(
        "/api/v1/tasks/task-api-001/assignments",
        json={
            "assignments": [
                {
                    "action_id": "unknown-action",
                    "robot_id": "robot-api-001",
                }
            ]
        },
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ROBOT_ASSIGNMENT_REJECTED"
    assert plan.actions[0].robot_id == "robot-api-001"


def test_task_assignment_endpoint_rejects_duplicate_action_ids():
    plan = create_api_test_plan()
    runtime = create_executable_api_runtime(plan)
    client = TestClient(create_app(runtime=runtime))

    response = client.post(
        "/api/v1/tasks/task-api-001/assignments",
        json={
            "assignments": [
                {
                    "action_id": "action-api-001",
                    "robot_id": "robot-api-001",
                },
                {
                    "action_id": "action-api-001",
                    "robot_id": "robot-api-001",
                },
            ]
        },
    )

    assert response.status_code == 422


def test_task_assignment_endpoint_returns_404_for_unknown_task():
    client = TestClient(create_app())

    response = client.post(
        "/api/v1/tasks/unknown-task/assignments",
        json={
            "assignments": [
                {
                    "action_id": "action-api-001",
                    "robot_id": "robot-api-001",
                }
            ]
        },
    )

    assert response.status_code == 404


def test_task_execution_endpoint_runs_validated_plan():
    plan = create_api_test_plan()
    runtime = create_executable_api_runtime(plan)
    client = TestClient(create_app(runtime=runtime))

    response = client.post(
        "/api/v1/tasks/task-api-001/execute"
    )

    assert response.status_code == 200
    payload = response.json()
    assert payload["task_id"] == "task-api-001"
    assert payload["status"] == "completed"
    assert payload["actions"][0]["status"] == "completed"
    assert "parameters" not in response.text
    assert "turn_off" not in response.text


def test_task_execution_endpoint_rejects_unregistered_assigned_robot():
    plan = create_api_test_plan()
    runtime = create_executable_api_runtime(plan)

    # Simulate a stale assignment referencing an unregistered robot.
    plan.actions[0].robot_id = "robot-no-longer-registered"

    client = TestClient(create_app(runtime=runtime))
    response = client.post(
        "/api/v1/tasks/task-api-001/execute"
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ROBOT_ASSIGNMENT_REJECTED"
    assert plan.status == TaskStatus.VALIDATED
    assert plan.actions[0].status == TaskStatus.PENDING
    assert plan.actions[0].robot_id == "robot-no-longer-registered"


def test_task_execution_endpoint_rejects_robot_unavailable_at_preflight():
    plan = create_api_test_plan()
    runtime = create_executable_api_runtime(plan)

    runtime.robot_registry.set_status(
        "robot-api-001",
        RobotStatus.BUSY,
    )

    client = TestClient(create_app(runtime=runtime))
    response = client.post(
        "/api/v1/tasks/task-api-001/execute"
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "ROBOT_ASSIGNMENT_REJECTED"
    assert plan.status == TaskStatus.VALIDATED
    assert plan.actions[0].status == TaskStatus.PENDING
    assert plan.actions[0].robot_id == "robot-api-001"
    assert runtime.robot_registry.get("robot-api-001").status == RobotStatus.BUSY


def test_task_execution_endpoint_returns_404_for_unknown_task():
    runtime = create_application_runtime()
    client = TestClient(create_app(runtime=runtime))

    response = client.post(
        "/api/v1/tasks/unknown-task/execute"
    )

    assert response.status_code == 404
    assert response.json()["error"]["code"] == "RESOURCE_NOT_FOUND"


def test_task_execution_endpoint_rejects_unvalidated_plan():
    plan = create_api_test_plan()
    runtime, _ = create_task_planning_runtime(plan=plan)
    runtime.orchestrator.robot_executor = RobotSimulator(
        simulation_delay=0
    )
    runtime.task_repository.add(plan)
    client = TestClient(create_app(runtime=runtime))

    response = client.post(
        "/api/v1/tasks/task-api-001/execute"
    )

    assert response.status_code == 409
    assert response.json()["error"]["code"] == "TASK_NOT_EXECUTABLE"
    assert plan.status == TaskStatus.PENDING
    assert plan.actions[0].status == TaskStatus.PENDING


def test_task_execution_endpoint_rejects_non_simulator_executor():
    plan = create_api_test_plan()
    runtime = create_executable_api_runtime(plan)
    dispatcher = Mock()
    runtime.orchestrator.multi_robot_simulator = dispatcher
    client = TestClient(create_app(runtime=runtime))

    response = client.post(
        "/api/v1/tasks/task-api-001/execute"
    )

    assert response.status_code == 503
    assert response.json()["error"]["code"] == "SIMULATION_UNAVAILABLE"
    dispatcher.dispatch.assert_not_called()
    assert plan.status == TaskStatus.VALIDATED


def test_task_execution_endpoint_rejects_repeated_execution():
    plan = create_api_test_plan()
    runtime = create_executable_api_runtime(plan)
    client = TestClient(create_app(runtime=runtime))

    first_response = client.post(
        "/api/v1/tasks/task-api-001/execute"
    )
    second_response = client.post(
        "/api/v1/tasks/task-api-001/execute"
    )

    assert first_response.status_code == 200
    assert second_response.status_code == 409
    assert second_response.json()["error"]["code"] == "TASK_NOT_EXECUTABLE"


def test_task_execution_endpoint_serializes_concurrent_requests():
    plan = create_api_test_plan()
    runtime = create_executable_api_runtime(plan)
    app = create_app(runtime=runtime)

    first_client = TestClient(app)
    second_client = TestClient(app)

    execution_started = Event()
    second_request_started = Event()
    release_execution = Event()
    execution_calls = []

    original_execute_plan = runtime.orchestrator.execute_plan

    def blocking_execute_plan(task_plan):
        execution_calls.append(task_plan.task_id)
        execution_started.set()

        if not release_execution.wait(timeout=5):
            raise TimeoutError("Test did not release the first execution.")

        return original_execute_plan(task_plan)

    runtime.orchestrator.execute_plan = blocking_execute_plan

    with ThreadPoolExecutor(max_workers=2) as executor:
        first_future = executor.submit(
            first_client.post,
            "/api/v1/tasks/task-api-001/execute",
        )

        assert execution_started.wait(timeout=5)

        def submit_second_request():
            second_request_started.set()
            return second_client.post(
                "/api/v1/tasks/task-api-001/execute"
            )

        second_future = executor.submit(submit_second_request)

        try:
            assert second_request_started.wait(timeout=5)
            assert not second_future.done()
        finally:
            release_execution.set()

        first_response = first_future.result(timeout=5)
        second_response = second_future.result(timeout=5)

    assert first_response.status_code == 200
    assert second_response.status_code == 409
    assert second_response.json()["error"]["code"] == "TASK_NOT_EXECUTABLE"
    assert execution_calls == ["task-api-001"]
    assert plan.status == TaskStatus.COMPLETED


def test_task_execution_endpoint_hides_unexpected_executor_errors():
    plan = create_api_test_plan()
    adapter = SimulatorAdapter(
        "robot-api-001",
        RobotSimulator(simulation_delay=0),
    )
    adapter.execute = Mock(
        side_effect=RuntimeError("sensitive internal detail")
    )
    runtime = create_executable_api_runtime(plan, adapter=adapter)
    client = TestClient(
        create_app(runtime=runtime),
        raise_server_exceptions=False,
    )

    response = client.post(
        "/api/v1/tasks/task-api-001/execute"
    )

    assert response.status_code == 500
    assert response.json()["error"]["code"] == "EXECUTION_INTERRUPTED"
    assert "sensitive internal detail" not in response.text
    assert plan.status == TaskStatus.INTERRUPTED
    assert plan.actions[0].status == TaskStatus.INTERRUPTED

    detail_response = client.get("/api/v1/tasks/task-api-001")

    assert detail_response.status_code == 200
    assert (
        detail_response.json()["actions"][0]["failure_reason"]
        == "Execution was interrupted; the outcome is uncertain "
        "and requires state reconciliation."
    )
    assert "sensitive internal detail" not in detail_response.text
