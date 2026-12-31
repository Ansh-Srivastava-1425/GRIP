import logging

from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from src.ai.llm_task_interpreter import LLMTaskInterpretationError
from src.api.schemas import (
    APIErrorDetail,
    APIErrorResponse,
    CapabilityListResponse,
    CapabilityResponse,
    HealthResponse,
    RobotListResponse,
    RobotResponse,
    SystemInfoResponse,
    TaskActionResponse,
    TaskAssignmentRequest,
    TaskDependencyResponse,
    TaskDetailResponse,
    TaskListResponse,
    TaskPlanRequest,
    TaskSummaryResponse,
    TaskValidationErrorDetail,
    TaskValidationErrorResponse,
    TaskValidationIssueResponse,
)
from src.application.runtime import (
    ApplicationRuntime,
    create_application_runtime,
)
from src.application.robot_assignment_service import (
    RobotAssignmentError,
)
from src.application.task_service import TaskValidationError
from src.core.task_models import TaskPlan, TaskStatus
from src.core.task_orchestrator import RobotAssignmentPreflightError
from src.simulation.multi_robot_simulator import MultiRobotSimulator


logger = logging.getLogger(__name__)


def _build_task_detail_response(plan: TaskPlan) -> TaskDetailResponse:
    """Build the public, dashboard-safe representation of a task plan."""

    actions = [
        TaskActionResponse(
            action_id=action.action_id,
            capability=action.capability,
            target=action.target,
            status=action.status.value,
            failure_reason=action.failure_reason,
            robot_id=action.robot_id,
            result_message=action.result_message,
        )
        for action in plan.actions
    ]

    dependencies = [
        TaskDependencyResponse(
            prerequisite_action_id=dependency.prerequisite_action_id,
            dependent_action_id=dependency.dependent_action_id,
        )
        for dependency in plan.graph.dependencies
    ]

    return TaskDetailResponse(
        task_id=plan.task_id,
        user_instruction=plan.user_instruction,
        status=plan.status.value,
        actions=actions,
        dependencies=dependencies,
    )


def create_app(
    runtime: ApplicationRuntime | None = None,
) -> FastAPI:
    """Create the GRIP HTTP API with an explicitly shared runtime."""

    application_runtime = (
        runtime
        if runtime is not None
        else create_application_runtime()
    )

    app = FastAPI(
        title="GRIP API",
        description="HTTP API for the General Robotics Intelligence Platform.",
        version=application_runtime.settings.version,
    )

    app.state.runtime = application_runtime

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        """Return HTTP errors using the documented API error envelope."""

        if exc.status_code == 404:
            code = "RESOURCE_NOT_FOUND"
            message = "The requested resource was not found."
        else:
            code = "HTTP_ERROR"
            message = "The request could not be completed."

        error = APIErrorResponse(
            error=APIErrorDetail(
                code=code,
                message=message,
            )
        )

        return JSONResponse(
            status_code=exc.status_code,
            content=error.model_dump(),
            headers=exc.headers,
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        """Return a safe, standardized request-validation error."""

        error = APIErrorResponse(
            error=APIErrorDetail(
                code="VALIDATION_ERROR",
                message="The request contains invalid or missing data.",
            )
        )

        return JSONResponse(
            status_code=422,
            content=error.model_dump(),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(
        request: Request,
        exc: Exception,
    ) -> JSONResponse:
        """Hide internal exception details from API clients."""

        logger.error(
            "Unexpected API error while handling %s %s",
            request.method,
            request.url.path,
            exc_info=True,
        )

        error = APIErrorResponse(
            error=APIErrorDetail(
                code="INTERNAL_SERVER_ERROR",
                message="An unexpected internal error occurred.",
            )
        )

        return JSONResponse(
            status_code=500,
            content=error.model_dump(),
        )

    @app.get(
        "/api/v1/health",
        response_model=HealthResponse,
        tags=["System"],
    )
    def health_check() -> HealthResponse:
        """Report whether the HTTP API is available."""

        return HealthResponse(status="ok")

    @app.get(
        "/api/v1/system",
        response_model=SystemInfoResponse,
        tags=["System"],
    )
    def get_system_information() -> SystemInfoResponse:
        """Return application configuration information."""

        settings = app.state.runtime.settings

        return SystemInfoResponse(
            name=settings.name,
            version=settings.version,
            environment=settings.environment,
        )

    @app.get(
        "/api/v1/capabilities",
        response_model=CapabilityListResponse,
        tags=["Capabilities"],
    )
    def list_capabilities() -> CapabilityListResponse:
        """Return capabilities registered with the application."""

        registered = app.state.runtime.capability_registry.list_capabilities()

        items = [
            CapabilityResponse(
                name=name,
                targets=targets,
            )
            for name, targets in registered.items()
        ]

        return CapabilityListResponse(
            items=items,
            total=len(items),
        )

    @app.get(
        "/api/v1/robots",
        response_model=RobotListResponse,
        tags=["Robots"],
    )
    def list_robots() -> RobotListResponse:
        """Return read-only snapshots of robots registered with GRIP."""

        registered = app.state.runtime.robot_registry.list_robots()
        items = [
            RobotResponse(
                robot_id=robot.descriptor.robot_id,
                name=robot.descriptor.name,
                manufacturer=robot.descriptor.manufacturer,
                model=robot.descriptor.model,
                description=robot.descriptor.description,
                status=robot.status,
                capabilities=tuple(sorted(robot.capabilities)),
            )
            for robot in registered
        ]

        return RobotListResponse(items=items, total=len(items))

    @app.get(
        "/api/v1/tasks",
        response_model=TaskListResponse,
        tags=["Tasks"],
    )
    def list_tasks() -> TaskListResponse:
        """Return summaries of all application-owned task plans."""

        plans = app.state.runtime.task_repository.list_all()

        items = [
            TaskSummaryResponse(
                task_id=plan.task_id,
                user_instruction=plan.user_instruction,
                status=plan.status.value,
                action_count=len(plan.actions),
            )
            for plan in plans
        ]

        return TaskListResponse(
            items=items,
            total=len(items),
        )

    @app.post(
        "/api/v1/tasks",
        response_model=TaskDetailResponse,
        status_code=status.HTTP_201_CREATED,
        responses={
            422: {
                "description": (
                    "Invalid request data or a task plan that failed validation."
                ),
                "content": {
                    "application/json": {
                        "schema": {
                            "oneOf": [
                                {
                                    "$ref": (
                                        "#/components/schemas/"
                                        "APIErrorResponse"
                                    )
                                },
                                {
                                    "$ref": (
                                        "#/components/schemas/"
                                        "TaskValidationErrorResponse"
                                    )
                                },
                            ]
                        }
                    }
                },
            },
            502: {"model": APIErrorResponse},
        },
        tags=["Tasks"],
    )
    def create_task(
        request: TaskPlanRequest,
    ) -> TaskDetailResponse | JSONResponse:
        """Interpret and validate a task without executing it."""

        try:
            plan = app.state.runtime.task_service.plan_task(
                request.instruction
            )
        except TaskValidationError as exc:
            error = TaskValidationErrorResponse(
                error=TaskValidationErrorDetail(
                    code="TASK_VALIDATION_FAILED",
                    message="The proposed task plan failed validation.",
                    issues=[
                        TaskValidationIssueResponse(
                            code=issue.code,
                            action_id=issue.action_id,
                        )
                        for issue in exc.issues
                    ],
                )
            )

            return JSONResponse(
                status_code=422,
                content=error.model_dump(mode="json"),
            )

        except LLMTaskInterpretationError:
            error = APIErrorResponse(
                error=APIErrorDetail(
                    code="TASK_INTERPRETATION_FAILED",
                    message="The task instruction could not be interpreted.",
                )
            )

            return JSONResponse(
                status_code=502,
                content=error.model_dump(),
            )

        return _build_task_detail_response(plan)

    @app.get(
        "/api/v1/tasks/{task_id}",
        response_model=TaskDetailResponse,
        tags=["Tasks"],
    )
    def get_task(task_id: str) -> TaskDetailResponse:
        """Return a dashboard-safe representation of one task plan."""

        plan = app.state.runtime.task_repository.get(task_id)

        if plan is None:
            raise HTTPException(
                status_code=404,
                detail="The requested task was not found.",
            )

        return _build_task_detail_response(plan)

    @app.post(
        "/api/v1/tasks/{task_id}/assignments",
        response_model=TaskDetailResponse,
        responses={
            404: {"model": APIErrorResponse},
            409: {"model": APIErrorResponse},
        },
        tags=["Tasks"],
    )
    def assign_task_robots(
        task_id: str,
        request: TaskAssignmentRequest,
    ) -> TaskDetailResponse | JSONResponse:
        """Apply a complete, explicit robot assignment to a validated task."""

        runtime = app.state.runtime

        with runtime.execution_lock:
            plan = runtime.task_repository.get(task_id)

            if plan is None:
                raise HTTPException(
                    status_code=404,
                    detail="The requested task was not found.",
                )

            assignments = {
                item.action_id: item.robot_id
                for item in request.assignments
            }

            try:
                runtime.robot_assignment_service.assign(
                    plan,
                    assignments,
                )
            except RobotAssignmentError as exc:
                error = APIErrorResponse(
                    error=APIErrorDetail(
                        code="ROBOT_ASSIGNMENT_REJECTED",
                        message=str(exc),
                    )
                )
                return JSONResponse(
                    status_code=409,
                    content=error.model_dump(),
                )

            return _build_task_detail_response(plan)

    @app.post(
        "/api/v1/tasks/{task_id}/execute",
        response_model=TaskDetailResponse,
        responses={
            404: {"model": APIErrorResponse},
            409: {"model": APIErrorResponse},
            500: {"model": APIErrorResponse},
            503: {"model": APIErrorResponse},
        },
        tags=["Tasks"],
    )
    def execute_task(task_id: str) -> TaskDetailResponse | JSONResponse:
        """Execute a previously validated task using the simulator only."""

        runtime = app.state.runtime

        with runtime.execution_lock:
            plan = runtime.task_repository.get(task_id)

            if plan is None:
                raise HTTPException(
                    status_code=404,
                    detail="The requested task was not found.",
                )

            if plan.status != TaskStatus.VALIDATED:
                error = APIErrorResponse(
                    error=APIErrorDetail(
                        code="TASK_NOT_EXECUTABLE",
                        message=(
                            "The task is not in a state that permits execution."
                        ),
                    )
                )
                return JSONResponse(
                    status_code=409,
                    content=error.model_dump(),
                )

            dispatcher = runtime.orchestrator.multi_robot_simulator
            if (
                not isinstance(dispatcher, MultiRobotSimulator)
                or dispatcher.registry is not runtime.robot_registry
            ):
                error = APIErrorResponse(
                    error=APIErrorDetail(
                        code="SIMULATION_UNAVAILABLE",
                        message=(
                            "Simulation-only execution is not available."
                        ),
                    )
                )
                return JSONResponse(
                    status_code=503,
                    content=error.model_dump(),
                )

            try:
                runtime.orchestrator.execute_plan(plan)
            except RobotAssignmentPreflightError as exc:
                error = APIErrorResponse(
                    error=APIErrorDetail(
                        code="ROBOT_ASSIGNMENT_REJECTED",
                        message=str(exc),
                    )
                )
                return JSONResponse(
                    status_code=409,
                    content=error.model_dump(),
                )
            except Exception:
                logger.exception(
                    "Simulation execution interrupted for task %s",
                    task_id,
                )
                error = APIErrorResponse(
                    error=APIErrorDetail(
                        code="EXECUTION_INTERRUPTED",
                        message=(
                            "Execution stopped unexpectedly; "
                            "the task requires state reconciliation."
                        ),
                    )
                )
                return JSONResponse(
                    status_code=500,
                    content=error.model_dump(),
                )

            return _build_task_detail_response(plan)

    return app
