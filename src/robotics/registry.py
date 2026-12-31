from dataclasses import dataclass
from threading import RLock
from typing import Iterable

from src.robotics.interfaces import RobotAdapter
from src.robotics.models import (
    RobotDescriptor,
    RobotRegistration,
    RobotStatus,
)


class DuplicateRobotError(ValueError):
    """Raised when a robot ID is already registered."""


class RobotNotFoundError(KeyError):
    """Raised when a requested robot ID is not registered."""


class InvalidRobotStatusTransitionError(ValueError):
    """Raised when a robot status transition is not permitted."""


_ALLOWED_STATUS_TRANSITIONS = {
    RobotStatus.REGISTERED: frozenset({
        RobotStatus.AVAILABLE,
        RobotStatus.OFFLINE,
        RobotStatus.DISABLED,
    }),
    RobotStatus.AVAILABLE: frozenset({
        RobotStatus.BUSY,
        RobotStatus.OFFLINE,
        RobotStatus.ERROR,
        RobotStatus.DISABLED,
    }),
    RobotStatus.BUSY: frozenset({
        RobotStatus.AVAILABLE,
        RobotStatus.OFFLINE,
        RobotStatus.ERROR,
        RobotStatus.DISABLED,
    }),
    RobotStatus.OFFLINE: frozenset({
        RobotStatus.AVAILABLE,
        RobotStatus.ERROR,
        RobotStatus.DISABLED,
    }),
    RobotStatus.ERROR: frozenset({
        RobotStatus.OFFLINE,
        RobotStatus.DISABLED,
    }),
    RobotStatus.DISABLED: frozenset({
        RobotStatus.REGISTERED,
    }),
}


@dataclass(frozen=True)
class _RegisteredRobot:
    descriptor: RobotDescriptor
    adapter: RobotAdapter
    status: RobotStatus
    capabilities: frozenset[str]


class RobotRegistry:
    """Thread-safe registry of robot identities, adapters and capabilities."""

    def __init__(self) -> None:
        self._robots: dict[str, _RegisteredRobot] = {}
        self._lock = RLock()

    def register(
        self,
        descriptor: RobotDescriptor,
        adapter: RobotAdapter,
        capabilities: Iterable[str] = (),
    ) -> RobotRegistration:
        if not isinstance(descriptor, RobotDescriptor):
            raise TypeError("Descriptor must be a RobotDescriptor.")

        if not isinstance(adapter, RobotAdapter):
            raise TypeError("Adapter must implement the RobotAdapter contract.")

        adapter_robot_id = adapter.robot_id
        if not isinstance(adapter_robot_id, str) or not adapter_robot_id.strip():
            raise ValueError("Adapter robot_id must be a non-empty string.")

        if adapter_robot_id.strip() != descriptor.robot_id:
            raise ValueError(
                "Adapter robot_id must match the descriptor robot_id."
            )

        if isinstance(capabilities, (str, bytes)):
            raise ValueError("Capabilities must be an iterable of names.")

        try:
            capability_items = tuple(capabilities)
        except TypeError as exc:
            raise ValueError("Capabilities must be iterable.") from exc

        if any(
            not isinstance(capability, str) or not capability.strip()
            for capability in capability_items
        ):
            raise ValueError("Every capability must be a non-empty string.")

        normalized = frozenset(
            capability.strip() for capability in capability_items
        )

        with self._lock:
            if descriptor.robot_id in self._robots:
                raise DuplicateRobotError(
                    f"Robot '{descriptor.robot_id}' is already registered."
                )

            self._robots[descriptor.robot_id] = _RegisteredRobot(
                descriptor=descriptor,
                adapter=adapter,
                status=RobotStatus.REGISTERED,
                capabilities=normalized,
            )

            return self._snapshot(descriptor.robot_id)

    def get(self, robot_id: str) -> RobotRegistration:
        if not self._valid_robot_id(robot_id):
            raise RobotNotFoundError(robot_id)

        with self._lock:
            if robot_id not in self._robots:
                raise RobotNotFoundError(robot_id)
            return self._snapshot(robot_id)

    def get_adapter(self, robot_id: str) -> RobotAdapter:
        if not self._valid_robot_id(robot_id):
            raise RobotNotFoundError(robot_id)

        with self._lock:
            if robot_id not in self._robots:
                raise RobotNotFoundError(robot_id)
            return self._robots[robot_id].adapter

    def list_robots(self) -> tuple[RobotRegistration, ...]:
        with self._lock:
            return tuple(
                self._snapshot(robot_id)
                for robot_id in sorted(self._robots)
            )

    def set_status(
        self,
        robot_id: str,
        status: RobotStatus,
    ) -> RobotRegistration:
        if not isinstance(status, RobotStatus):
            raise ValueError("Status must be a RobotStatus value.")

        if not self._valid_robot_id(robot_id):
            raise RobotNotFoundError(robot_id)

        with self._lock:
            if robot_id not in self._robots:
                raise RobotNotFoundError(robot_id)

            current = self._robots[robot_id]

            if status == current.status:
                return self._snapshot(robot_id)

            allowed = _ALLOWED_STATUS_TRANSITIONS[current.status]

            if status not in allowed:
                raise InvalidRobotStatusTransitionError(
                    f"Cannot transition robot '{robot_id}' "
                    f"from '{current.status.value}' to '{status.value}'."
                )

            self._robots[robot_id] = _RegisteredRobot(
                descriptor=current.descriptor,
                adapter=current.adapter,
                status=status,
                capabilities=current.capabilities,
            )
            return self._snapshot(robot_id)

    def supports(self, robot_id: str, capability: str) -> bool:
        if not self._valid_robot_id(robot_id):
            return False

        if not isinstance(capability, str) or not capability.strip():
            return False

        with self._lock:
            robot = self._robots.get(robot_id)
            return robot is not None and capability.strip() in robot.capabilities

    def find_by_capability(
        self,
        capability: str,
    ) -> tuple[RobotRegistration, ...]:
        """Return all registered robots declaring a capability."""

        if not isinstance(capability, str) or not capability.strip():
            raise ValueError("Capability must be a non-empty string.")

        capability = capability.strip()

        with self._lock:
            return tuple(
                self._snapshot(robot_id)
                for robot_id in sorted(self._robots)
                if capability in self._robots[robot_id].capabilities
            )

    def list_capabilities(
        self,
        robot_id: str | None = None,
    ) -> tuple[str, ...]:
        """List capabilities for one robot or across the entire registry."""

        with self._lock:
            if robot_id is not None:
                if not self._valid_robot_id(robot_id):
                    raise RobotNotFoundError(robot_id)

                robot = self._robots.get(robot_id)
                if robot is None:
                    raise RobotNotFoundError(robot_id)

                return tuple(sorted(robot.capabilities))

            return tuple(sorted({
                capability
                for robot in self._robots.values()
                for capability in robot.capabilities
            }))

    @staticmethod
    def _valid_robot_id(robot_id: object) -> bool:
        return isinstance(robot_id, str) and bool(robot_id.strip())

    def _snapshot(self, robot_id: str) -> RobotRegistration:
        robot = self._robots[robot_id]
        return RobotRegistration(
            descriptor=robot.descriptor,
            status=robot.status,
            capabilities=robot.capabilities,
        )
