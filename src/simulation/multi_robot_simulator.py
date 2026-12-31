from dataclasses import dataclass

from src.core.task_models import TaskAction
from src.robotics.interfaces import RobotExecutionResult
from src.robotics.registry import RobotRegistry, RobotUnavailableError


@dataclass(frozen=True)
class RobotDispatchResult:
    """Result of executing an action through a registered robot."""

    robot_id: str
    action_id: str
    succeeded: bool
    message: str

    def __post_init__(self) -> None:
        if not isinstance(self.robot_id, str) or not self.robot_id.strip():
            raise ValueError("Robot ID must be a non-empty string.")

        if not isinstance(self.action_id, str) or not self.action_id.strip():
            raise ValueError("Action ID must be a non-empty string.")

        if not isinstance(self.succeeded, bool):
            raise ValueError("Succeeded must be a Boolean.")

        if not isinstance(self.message, str) or not self.message.strip():
            raise ValueError("Message must be a non-empty string.")


class MultiRobotSimulator:
    """Dispatch simulated actions to explicitly registered robot adapters."""

    def __init__(self, registry: RobotRegistry) -> None:
        if not isinstance(registry, RobotRegistry):
            raise TypeError("Registry must be a RobotRegistry instance.")

        self._registry = registry

    @property
    def registry(self) -> RobotRegistry:
        return self._registry

    def dispatch(
        self,
        robot_id: str,
        action: TaskAction,
    ) -> RobotDispatchResult:
        """Reserve a robot, execute one action and release the reservation."""

        if not isinstance(action, TaskAction):
            raise TypeError("Action must be a TaskAction instance.")

        claim = self._registry.claim_for_execution(
            robot_id,
            action.capability,
        )

        try:
            execution_result = claim.adapter.execute(action)

            if not isinstance(execution_result, RobotExecutionResult):
                raise TypeError(
                    "Robot adapter returned an invalid execution result."
                )

            result = RobotDispatchResult(
                robot_id=robot_id,
                action_id=action.action_id,
                succeeded=execution_result.succeeded,
                message=execution_result.message,
            )

        except Exception:
            try:
                self._registry.finish_execution(
                    robot_id,
                    claim.token,
                    failed=True,
                )
            except RobotUnavailableError:
                pass
            raise

        try:
            self._registry.finish_execution(robot_id, claim.token)
        except RobotUnavailableError:
            pass

        return result
