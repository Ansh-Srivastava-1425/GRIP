
import json
import pytest
from unittest.mock import Mock

from src.ai.llm_client import LLMError
from src.ai.llm_task_interpreter import (
    LLMTaskInterpreter,
    LLMTaskInterpretationError,
    LLMTaskResponseError,
)
from src.core.task_models import TaskStatus


def create_interpreter(response):
    mock_client = Mock()
    mock_client.generate.return_value = response

    return LLMTaskInterpreter(
        llm_client=mock_client
    ), mock_client


def test_interpret_single_action():
    response = json.dumps({
        "actions": [
            {
                "capability": "device_control",
                "target": "living_room_light",
                "parameters": {
                    "operation": "turn_off"
                },
            }
        ],
        "dependencies": [],
    })

    interpreter, mock_client = create_interpreter(response)

    plan = interpreter.interpret("Turn off the living room light")

    assert len(plan.actions) == 1
    assert plan.actions[0].capability == "device_control"
    assert plan.actions[0].target == "living_room_light"
    assert plan.actions[0].parameters["operation"] == "turn_off"
    assert plan.actions[0].status == TaskStatus.PENDING
    assert plan.user_instruction == "Turn off the living room light"

    mock_client.generate.assert_called_once()


def test_interpret_multiple_actions_with_dependency():
    response = json.dumps({
        "actions": [
            {
                "capability": "device_control",
                "target": "living_room_light",
                "parameters": {"operation": "turn_off"},
            },
            {
                "capability": "device_control",
                "target": "living_room_fan",
                "parameters": {"operation": "turn_off"},
            },
        ],
        "dependencies": [
            {
                "prerequisite_index": 0,
                "dependent_index": 1,
            }
        ],
    })

    interpreter, _ = create_interpreter(response)

    plan = interpreter.interpret("Turn off the light, then the fan")

    assert len(plan.actions) == 2
    assert len(plan.graph.dependencies) == 1

    dependency = plan.graph.dependencies[0]
    assert dependency.prerequisite_action_id == plan.actions[0].action_id
    assert dependency.dependent_action_id == plan.actions[1].action_id


@pytest.mark.parametrize("instruction", ["", "   ", None, 123])
def test_invalid_instruction(instruction):
    interpreter, mock_client = create_interpreter("{}")

    with pytest.raises(LLMTaskInterpretationError):
        interpreter.interpret(instruction)

    mock_client.generate.assert_not_called()


def test_llm_error():
    mock_client = Mock()
    mock_client.generate.side_effect = LLMError("Connection failed")

    interpreter = LLMTaskInterpreter(llm_client=mock_client)

    with pytest.raises(LLMTaskInterpretationError):
        interpreter.interpret("Turn off the light")


def test_invalid_json():
    interpreter, _ = create_interpreter("This is not JSON")

    with pytest.raises(LLMTaskResponseError):
        interpreter.interpret("Turn off the light")


def test_non_object_response():
    interpreter, _ = create_interpreter('["invalid"]')

    with pytest.raises(LLMTaskResponseError):
        interpreter.interpret("Turn off the light")


def test_empty_actions_returns_empty_plan():
    response = json.dumps({
        "actions": [],
        "dependencies": [],
    })

    interpreter, _ = create_interpreter(response)

    plan = interpreter.interpret("Do something impossible")

    assert plan.actions == []
    assert plan.graph.dependencies == []
    assert plan.user_instruction == "Do something impossible"


def test_missing_top_level_field():
    interpreter, _ = create_interpreter(
        json.dumps({"actions": []})
    )

    with pytest.raises(LLMTaskResponseError):
        interpreter.interpret("Turn off the light")


def test_extra_top_level_field():
    interpreter, _ = create_interpreter(
        json.dumps({
            "actions": [],
            "dependencies": [],
            "status": "safe",
        })
    )

    with pytest.raises(LLMTaskResponseError):
        interpreter.interpret("Turn off the light")


@pytest.mark.parametrize(
    "action",
    [
        "not an object",
        {},
        {"capability": "device_control", "target": "light"},
        {
            "capability": "device_control",
            "target": "light",
            "parameters": {},
            "status": "completed",
        },
        {
            "capability": "",
            "target": "light",
            "parameters": {},
        },
        {
            "capability": "device_control",
            "target": " ",
            "parameters": {},
        },
        {
            "capability": "device_control",
            "target": "light",
            "parameters": [],
        },
    ],
)
def test_invalid_action_structure(action):
    response = json.dumps({
        "actions": [action],
        "dependencies": [],
    })

    interpreter, _ = create_interpreter(response)

    with pytest.raises(LLMTaskResponseError):
        interpreter.interpret("Turn off the light")


@pytest.mark.parametrize(
    "dependency",
    [
        "not an object",
        {},
        {"prerequisite_index": 0},
        {
            "prerequisite_index": 0,
            "dependent_index": 1,
            "status": "completed",
        },
        {"prerequisite_index": 0, "dependent_index": 0},
        {"prerequisite_index": 0, "dependent_index": 5},
        {"prerequisite_index": True, "dependent_index": 0},
        {"prerequisite_index": -1, "dependent_index": 0},
    ],
)
def test_invalid_dependency_structure(dependency):
    response = json.dumps({
        "actions": [
            {
                "capability": "device_control",
                "target": "light",
                "parameters": {},
            }
        ],
        "dependencies": [dependency],
    })

    interpreter, _ = create_interpreter(response)

    with pytest.raises(LLMTaskResponseError):
        interpreter.interpret("Turn off the light")


def test_duplicate_dependencies():
    response = json.dumps({
        "actions": [
            {
                "capability": "device_control",
                "target": "light",
                "parameters": {},
            },
            {
                "capability": "device_control",
                "target": "fan",
                "parameters": {},
            },
        ],
        "dependencies": [
            {
                "prerequisite_index": 0,
                "dependent_index": 1,
            },
            {
                "prerequisite_index": 0,
                "dependent_index": 1,
            },
        ],
    })

    interpreter, _ = create_interpreter(response)

    with pytest.raises(LLMTaskResponseError):
        interpreter.interpret("Turn off the light and fan")
