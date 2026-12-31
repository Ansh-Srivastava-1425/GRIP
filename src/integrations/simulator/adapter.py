from src.core.task_models import TaskAction
from src.simulation.robot_simulator import RobotSimulator, SimulationResult


class SimulatorAdapter:
    """Adapter that delegates execution exclusively to RobotSimulator."""

    def __init__(
        self,
        robot_id: str,
        simulator: RobotSimulator | None = None,
    ) -> None:
        if not isinstance(robot_id, str) or not robot_id.strip():
            raise ValueError("Robot ID must be a non-empty string.")

        selected = simulator if simulator is not None else RobotSimulator()

        if type(selected) is not RobotSimulator:
            raise TypeError(
                "Simulator adapter requires an exact RobotSimulator instance."
            )

        self._robot_id = robot_id.strip()
        self._simulator = selected

    @property
    def robot_id(self) -> str:
        return self._robot_id

    def execute(self, action: TaskAction) -> SimulationResult:
        if not isinstance(action, TaskAction):
            raise TypeError("Action must be a TaskAction instance.")

        return self._simulator.execute(action)
