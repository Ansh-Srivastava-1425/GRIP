import pytest

from src.core.action_schema_registry import ActionSchemaRegistry
from src.core.task_models import TaskAction


@pytest.fixture
def registry():
    return ActionSchemaRegistry()


def make_action(capability, target, parameters=None):
    return TaskAction(
        action_id="action_001",
        capability=capability,
        target=target,
        parameters={} if parameters is None else parameters,
    )


@pytest.mark.parametrize(
    "capability,target",
    [
        ("navigation", "kitchen"),
        ("object_detection", "red_cup"),
    ],
)
def test_accepts_actions_without_parameters(
    registry,
    capability,
    target,
):
    action = make_action(capability, target)

    assert registry.validate(action) == []


@pytest.mark.parametrize("operation", ["turn_on", "turn_off"])
def test_accepts_supported_device_operations(registry, operation):
    action = make_action(
        "device_control",
        "living_room_light",
        {"operation": operation},
    )

    assert registry.validate(action) == []


def test_accepts_object_manipulation_pick(registry):
    action = make_action(
        "object_manipulation",
        "red_cup",
        {"operation": "pick"},
    )

    assert registry.validate(action) == []


def test_accepts_object_manipulation_place(registry):
    action = make_action(
        "object_manipulation",
        "dining_table",
        {
            "operation": "place",
            "object": "red_cup",
        },
    )

    assert registry.validate(action) == []


def test_rejects_unsupported_capability(registry):
    action = make_action("flying", "kitchen")

    issues = registry.validate(action)

    assert any(issue.code == "UNSUPPORTED_CAPABILITY" for issue in issues)


@pytest.mark.parametrize(
    "capability,parameters",
    [
        ("device_control", {"operation": "restart"}),
        ("object_manipulation", {"operation": "throw"}),
    ],
)
def test_rejects_unsupported_operations(
    registry,
    capability,
    parameters,
):
    action = make_action(capability, "target", parameters)

    issues = registry.validate(action)

    assert any(issue.code == "UNSUPPORTED_OPERATION" for issue in issues)


@pytest.mark.parametrize(
    "capability",
    ["device_control", "object_manipulation"],
)
def test_rejects_missing_operation(registry, capability):
    action = make_action(capability, "target")

    issues = registry.validate(action)

    assert any(issue.code == "MISSING_PARAMETER" for issue in issues)


def test_rejects_place_without_object(registry):
    action = make_action(
        "object_manipulation",
        "dining_table",
        {"operation": "place"},
    )

    issues = registry.validate(action)

    assert any(issue.code == "MISSING_PARAMETER" for issue in issues)


def test_rejects_empty_object_name(registry):
    action = make_action(
        "object_manipulation",
        "dining_table",
        {
            "operation": "place",
            "object": "   ",
        },
    )

    issues = registry.validate(action)

    assert any(issue.code == "INVALID_PARAMETER_VALUE" for issue in issues)


def test_rejects_non_string_operation(registry):
    action = make_action(
        "device_control",
        "living_room_light",
        {"operation": 123},
    )

    issues = registry.validate(action)

    assert any(issue.code == "INVALID_PARAMETER_TYPE" for issue in issues)


def test_rejects_unexpected_parameters(registry):
    action = make_action(
        "navigation",
        "kitchen",
        {"speed": "fast"},
    )

    issues = registry.validate(action)

    assert any(issue.code == "UNEXPECTED_PARAMETER" for issue in issues)


def test_rejects_unexpected_device_control_parameters(registry):
    action = make_action(
        "device_control",
        "living_room_light",
        {
            "operation": "turn_on",
            "force": True,
        },
    )

    issues = registry.validate(action)

    assert any(issue.code == "UNEXPECTED_PARAMETER" for issue in issues)


def test_validation_issues_include_action_id(registry):
    action = make_action("device_control", "living_room_light")

    issues = registry.validate(action)

    assert issues
    assert all(issue.action_id == "action_001" for issue in issues)


def test_schema_definitions_are_immutable():
    with pytest.raises(TypeError):
        ActionSchemaRegistry._SCHEMAS["new_capability"] = {}

    with pytest.raises(TypeError):
        ActionSchemaRegistry._SCHEMAS["device_control"]["operations"] = set()

    with pytest.raises(AttributeError):
        ActionSchemaRegistry._SCHEMAS["device_control"]["operations"].add(
            "restart"
        )


def test_validation_issue_uses_none_for_non_string_action_id(registry):
    action = TaskAction(
        action_id=123,
        capability="device_control",
        target="living_room_light",
    )

    issues = registry.validate(action)

    assert issues
    assert all(issue.action_id is None for issue in issues)


def test_rejects_whitespace_padded_capability(registry):
    action = make_action(" navigation ", "kitchen")

    issues = registry.validate(action)

    assert any(issue.code == "UNSUPPORTED_CAPABILITY" for issue in issues)


def test_rejects_whitespace_padded_operation(registry):
    action = make_action(
        "device_control",
        "living_room_light",
        {"operation": " turn_on "},
    )

    issues = registry.validate(action)

    assert any(issue.code == "UNSUPPORTED_OPERATION" for issue in issues)


@pytest.mark.parametrize("parameters", [[], ["operation"], "invalid", 123])
def test_rejects_non_dictionary_parameters(registry, parameters):
    action = make_action(
        "device_control",
        "living_room_light",
        parameters,
    )

    issues = registry.validate(action)

    assert any(issue.code == "INVALID_PARAMETER_TYPE" for issue in issues)
