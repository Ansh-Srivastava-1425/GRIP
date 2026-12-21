
from uuid import uuid4
from src.core.task_models import TaskAction, TaskGraph, TaskPlan

class UnsupportedInstructionError(ValueError):
    """Raised when an instruction is not supported."""


class TaskInterpreter:
    """Converts supported instructions into structured task plans."""

    def interpret(self, instruction: str) -> TaskPlan:
        if not isinstance(instruction, str) or not instruction.strip():
            raise UnsupportedInstructionError(
                "Instruction must be a non-empty string."
            )

        normalized = " ".join(instruction.lower().split())

        supported_instructions = {
            "turn off the living room lights": "turn_off",
            "turn on the living room lights": "turn_on",
        }

        operation = supported_instructions.get(normalized)

        if operation is None:
            raise UnsupportedInstructionError(
                f"Unsupported instruction: {instruction}"
            )

        action = TaskAction(
            action_id=f"action_{uuid4().hex[:8]}",
            capability="device_control",
            target="living_room_light",
            parameters={"operation": operation},
        )

        return TaskPlan(
            task_id=f"task_{uuid4().hex[:8]}",
            user_instruction=instruction,
            graph=TaskGraph(
                actions={action.action_id: action}
            ),
        )