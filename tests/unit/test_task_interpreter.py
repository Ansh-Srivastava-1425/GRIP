
import pytest

from src.core.task_interpreter import (
    TaskInterpreter,
    UnsupportedInstructionError,
)
from src.core.task_models import TaskStatus


def test_interpret_turn_off_lights():
    interpreter = TaskInterpreter()
    plan = interpreter.interpret("Turn off the living room lights")

    assert len(plan.actions) == 1
    action = plan.actions[0]
    assert action.capability == "device_control"
    assert action.target == "living_room_light"
    assert action.parameters["operation"] == "turn_off"
    assert action.status == TaskStatus.PENDING


def test_interpret_turn_on_lights():
    interpreter = TaskInterpreter()
    plan = interpreter.interpret("Turn on the living room lights")

    action = plan.actions[0]
    assert action.parameters["operation"] == "turn_on"


def test_interpret_is_case_insensitive():
    interpreter = TaskInterpreter()
    plan = interpreter.interpret("TURN OFF THE LIVING ROOM LIGHTS")

    assert plan.actions[0].parameters["operation"] == "turn_off"


def test_reject_unsupported_instruction():
    interpreter = TaskInterpreter()

    with pytest.raises(UnsupportedInstructionError):
        interpreter.interpret("Make me a cup of coffee")


@pytest.mark.parametrize("instruction", ["", "   ", None, 123])
def test_reject_invalid_input(instruction):
    interpreter = TaskInterpreter()

    with pytest.raises(UnsupportedInstructionError):
        interpreter.interpret(instruction)


def test_interpret_extra_whitespace():
    interpreter = TaskInterpreter()

    plan = interpreter.interpret(
        "  Turn   off   the   living room   lights  "
    )

    assert plan.actions[0].parameters["operation"] == "turn_off"
