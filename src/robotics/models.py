from dataclasses import dataclass
from enum import Enum


class RobotStatus(Enum):
    REGISTERED = "registered"
    AVAILABLE = "available"
    BUSY = "busy"
    OFFLINE = "offline"
    ERROR = "error"
    DISABLED = "disabled"


@dataclass(frozen=True)
class RobotDescriptor:
    robot_id: str
    name: str
    manufacturer: str | None = None
    model: str | None = None
    description: str | None = None

    def __post_init__(self):
        for field_name in ("robot_id", "name"):
            value = getattr(self, field_name)
            if not isinstance(value, str) or not value.strip():
                raise ValueError(f"{field_name} must be a non-empty string.")
            object.__setattr__(self, field_name, value.strip())

        for field_name in ("manufacturer", "model", "description"):
            value = getattr(self, field_name)
            if value is not None:
                if not isinstance(value, str) or not value.strip():
                    raise ValueError(
                        f"{field_name} must be a non-empty string when provided."
                    )
                object.__setattr__(self, field_name, value.strip())


@dataclass(frozen=True)
class RobotRegistration:
    descriptor: RobotDescriptor
    status: RobotStatus
    capabilities: frozenset[str]
