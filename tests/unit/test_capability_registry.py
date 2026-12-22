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
    assert len(registry._capabilities["device_control"]) == 2   
