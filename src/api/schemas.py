from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from src.core.task_models import TaskStatus
from src.robotics.models import RobotStatus


class APIResponseModel(BaseModel):
    """Base configuration for API response models."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class TaskPlanRequest(APIResponseModel):
    """Natural-language task planning request."""

    instruction: str = Field(min_length=1, max_length=2000)

    @field_validator("instruction", mode="before")
    @classmethod
    def normalize_instruction(cls, value):
        if isinstance(value, str):
            value = value.strip()
        return value


class HealthResponse(APIResponseModel):
    """API availability response."""

    status: Literal["ok"]


class SystemInfoResponse(APIResponseModel):
    name: str
    version: str
    environment: str


class CapabilityResponse(APIResponseModel):
    name: str
    targets: tuple[str, ...]


class CapabilityListResponse(APIResponseModel):
    items: tuple[CapabilityResponse, ...]
    total: int


class RobotResponse(APIResponseModel):
    robot_id: str
    name: str
    manufacturer: str | None
    model: str | None
    description: str | None
    status: RobotStatus
    capabilities: tuple[str, ...]


class RobotListResponse(APIResponseModel):
    items: tuple[RobotResponse, ...]
    total: int


class TaskSummaryResponse(APIResponseModel):
    task_id: str
    user_instruction: str
    status: TaskStatus
    action_count: int


class TaskListResponse(APIResponseModel):
    items: tuple[TaskSummaryResponse, ...]
    total: int


class TaskActionResponse(APIResponseModel):
    action_id: str
    capability: str
    target: str
    status: TaskStatus
    failure_reason: str | None


class TaskDependencyResponse(APIResponseModel):
    prerequisite_action_id: str
    dependent_action_id: str


class TaskDetailResponse(APIResponseModel):
    task_id: str
    user_instruction: str
    status: TaskStatus
    actions: tuple[TaskActionResponse, ...]
    dependencies: tuple[TaskDependencyResponse, ...]


class TaskValidationIssueResponse(APIResponseModel):
    """Safe public representation of a plan validation issue."""

    code: str
    action_id: str | None


class TaskValidationErrorDetail(APIResponseModel):
    code: Literal["TASK_VALIDATION_FAILED"]
    message: str
    issues: tuple[TaskValidationIssueResponse, ...]


class TaskValidationErrorResponse(APIResponseModel):
    error: TaskValidationErrorDetail


class APIErrorDetail(APIResponseModel):
    code: str
    message: str


class APIErrorResponse(APIResponseModel):
    error: APIErrorDetail
