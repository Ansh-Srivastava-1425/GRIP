from src.robotics.interfaces import RobotAdapter, RobotExecutionResult
from src.robotics.models import RobotDescriptor, RobotRegistration, RobotStatus
from src.robotics.registry import (
    DuplicateRobotError,
    InvalidRobotStatusTransitionError,
    RobotCapabilityError,
    RobotExecutionClaim,
    RobotNotFoundError,
    RobotRegistry,
    RobotUnavailableError,
)

__all__ = [
    "RobotAdapter",
    "RobotExecutionResult",
    "RobotDescriptor",
    "RobotRegistration",
    "RobotStatus",
    "DuplicateRobotError",
    "InvalidRobotStatusTransitionError",
    "RobotCapabilityError",
    "RobotExecutionClaim",
    "RobotNotFoundError",
    "RobotRegistry",
    "RobotUnavailableError",
]
