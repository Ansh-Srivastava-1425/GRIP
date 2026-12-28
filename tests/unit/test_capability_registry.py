import pytest

from src.core.capability_registry import CapabilityRegistry


def test_register_capability():
    registry = CapabilityRegistry()

    registry.register(
        capability="device_control",
        targets=["living_room_light", "bedroom_light"],
    )

    assert registry.supports("device_control", "living_room_light")
    assert registry.supports("device_control", "bedroom_light")


def test_unknown_capability_is_not_supported():
    registry = CapabilityRegistry()

    assert not registry.supports("navigation", "kitchen")


def test_unknown_target_is_not_supported():
    registry = CapabilityRegistry()

    registry.register(
        capability="device_control",
        targets=["living_room_light"],
    )

    assert not registry.supports("device_control", "unknown_device")


def test_empty_capability_registration_is_rejected():
    registry = CapabilityRegistry()

    with pytest.raises(ValueError):
        registry.register(
            capability="",
            targets=["living_room_light"],
        )


def test_empty_target_registration_is_rejected():
    registry = CapabilityRegistry()

    with pytest.raises(ValueError):
        registry.register(
            capability="device_control",
            targets=[],
        )


def test_capability_and_target_whitespace_is_normalized():
    registry = CapabilityRegistry()

    registry.register(
        capability=" device_control ",
        targets=[" living_room_light "],
    )

    assert registry.supports("device_control", "living_room_light")


def test_invalid_lookup_returns_false():
    registry = CapabilityRegistry()

    assert not registry.supports(None, "kitchen")
    assert not registry.supports("navigation", None)


def test_duplicate_registration_does_not_duplicate_targets():
    registry = CapabilityRegistry()

    registry.register(
        capability="device_control",
        targets=["living_room_light"],
    )

    registry.register(
        capability="device_control",
        targets=["living_room_light", "bedroom_light"],
    )

    assert registry.supports("device_control", "living_room_light")
    assert registry.supports("device_control", "bedroom_light")
    assert registry.list_capabilities() == {
        "device_control": ["bedroom_light", "living_room_light"],
    }


def test_list_capabilities_returns_sorted_snapshot():
    registry = CapabilityRegistry()

    registry.register("navigation", ["z_kitchen", "a_hallway"])
    registry.register("device_control", ["bedroom_light", "living_room_light"])

    assert registry.list_capabilities() == {
        "device_control": ["bedroom_light", "living_room_light"],
        "navigation": ["a_hallway", "z_kitchen"],
    }


def test_list_capabilities_returns_independent_snapshot():
    registry = CapabilityRegistry()
    registry.register("device_control", ["living_room_light"])

    snapshot = registry.list_capabilities()
    snapshot["device_control"].append("unknown_device")
    snapshot["new_capability"] = ["unknown_target"]

    assert registry.list_capabilities() == {
        "device_control": ["living_room_light"],
    }


def test_list_capabilities_returns_empty_dictionary_when_unconfigured():
    registry = CapabilityRegistry()

    assert registry.list_capabilities() == {}
