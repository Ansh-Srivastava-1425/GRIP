from dataclasses import dataclass
from math import isfinite
from time import sleep

from src.core.task_models import TaskAction


@dataclass(frozen=True)
class SimulationResult:
    succeeded: bool
    message: str

    def __post_init__(self) -> None:
        if not isinstance(self.succeeded, bool):
            raise ValueError("Succeeded must be a Boolean.")

        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("Message must be a non-empty string.")


class RobotSimulator:
    """Simulates execution of robot actions."""

    def __init__(self, simulation_delay: float = 1.0):
        if (
            isinstance(simulation_delay, bool)
            or not isinstance(simulation_delay, (int, float))
            or not isfinite(simulation_delay)
            or simulation_delay < 0
        ):
            raise ValueError(
                "Simulation delay must be a finite, non-negative number."
            )

        self.simulation_delay = simulation_delay

    def execute(self, action: TaskAction) -> SimulationResult:
        """Execute a supported action in the simulated environment."""

        if not isinstance(action, TaskAction):
            raise TypeError("Action must be a TaskAction instance.")

        print(
            f"\n[ROBOT] Executing {action.capability} "
            f"on {action.target}..."
        )

        sleep(self.simulation_delay)

        if action.capability == "device_control":
            return self._control_device(action)

        if action.capability == "navigation":
            return self._navigate(action)

        if action.capability == "object_detection":
            return self._detect_object(action)

        if action.capability == "object_manipulation":
            return self._manipulate_object(action)

        return SimulationResult(
            succeeded=False,
            message=f"Unsupported capability: {action.capability}",
        )

    def _control_device(self, action: TaskAction) -> SimulationResult:
        operation = action.parameters.get("operation")

        if operation not in {"turn_on", "turn_off"}:
            return SimulationResult(
                False,
                f"Unsupported device operation: {operation}",
            )

        print(f"[ROBOT] {action.target} is now {operation.replace('_', ' ')}.")

        return SimulationResult(
            True,
            f"Successfully {operation.replace('_', ' ')} {action.target}.",
        )

    def _navigate(self, action: TaskAction) -> SimulationResult:
        print(f"[ROBOT] Navigated to {action.target}.")

        return SimulationResult(
            True,
            f"Successfully navigated to {action.target}.",
        )

    def _detect_object(self, action: TaskAction) -> SimulationResult:
        print(f"[ROBOT] Detected {action.target}.")

        return SimulationResult(
            True,
            f"Successfully detected {action.target}.",
        )

    def _manipulate_object(self, action: TaskAction) -> SimulationResult:
        operation = action.parameters.get("operation")

        if operation not in {"pick", "place"}:
            return SimulationResult(
                False,
                f"Unsupported manipulation operation: {operation}",
            )

        if operation == "pick":
            print(f"[ROBOT] Picked {action.target}.")
            return SimulationResult(
                True,
                f"Successfully picked {action.target}.",
            )

        object_name = action.parameters.get("object")

        if not isinstance(object_name, str) or not object_name.strip():
            return SimulationResult(
                False,
                "Placement requires an object name.",
            )

        print(f"[ROBOT] Placed {object_name} on {action.target}.")
        return SimulationResult(
            True,
            f"Successfully placed {object_name} on {action.target}.",
        )