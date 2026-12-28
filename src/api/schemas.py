from typing import Literal

from pydantic import BaseModel, ConfigDict

from src.core.task_models import TaskStatus


class APIResponseModel(BaseModel):
    """Base configuration for API response models."""

    model_config = ConfigDict(
        frozen=True,
        extra="forbid",
    )


class HealthResponse(APIResponseModel):
    """API availability response."""

    status: Literal["ok"]


class SystemInfoResponse(APIResponseModel):
    """Public application configuration."""

    name: str
    version: str
    environment: str


class CapabilityResponse(APIResponseModel):
    """A registered capability and its supported targets."""

    name: str
    targets: tuple[str, ...]


class CapabilityListResponse(APIResponseModel):
    """Collection response for registered capabilities."""

    items: tuple[CapabilityResponse, ...]
    total: int


class TaskSummaryResponse(APIResponseModel):
    """Summary information for a task in collection responses."""

    task_id: str
    user_instruction: str
    status: TaskStatus
    action_count: int


class TaskListResponse(APIResponseModel):
    """Collection response for registered task plans."""

    items: tuple[TaskSummaryResponse, ...]
    total: int


class TaskActionResponse(APIResponseModel):
    """Dashboard-safe representation of a task action."""

    action_id: str
    capability: str
    target: str
    status: TaskStatus
    failure_reason: str | None


class TaskDependencyResponse(APIResponseModel):
    """Dependency relationship between two task actions."""

    prerequisite_action_id: str
    dependent_action_id: str


class TaskDetailResponse(APIResponseModel):
    """Detailed, read-only representation of a task plan."""

    task_id: str
    user_instruction: str
    status: TaskStatus
    actions: tuple[TaskActionResponse, ...]
    dependencies: tuple[TaskDependencyResponse, ...]


class APIErrorDetail(APIResponseModel):
    """Standardized API error information."""

    code: str
    message: str


class APIErrorResponse(APIResponseModel):
    """Standardized API error envelope."""

    error: APIErrorDetail
