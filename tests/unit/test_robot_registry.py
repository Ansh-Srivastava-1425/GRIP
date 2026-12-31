from concurrent.futures import ThreadPoolExecutor
from threading import Barrier

import pytest

from src.robotics.interfaces import RobotAdapter
from src.robotics.models import RobotDescriptor, RobotStatus
from src.robotics.registry import (
    DuplicateRobotError,
    InvalidRobotStatusTransitionError,
    RobotNotFoundError,
    RobotRegistry,
)
from src.simulation.robot_simulator import SimulationResult

class FakeAdapter:
    def __init__(self, robot_id):
        self._robot_id = robot_id

    @property
    def robot_id(self):
        return self._robot_id

    def execute(self, action):
        return SimulationResult(True, "Simulated.")

@pytest.fixture
def descriptor():
    return RobotDescriptor(
        robot_id="robot-001",
        name="Test Robot",
        manufacturer="GRIP",
        model="Simulator",
    )

@pytest.fixture
def adapter():
    return FakeAdapter("robot-001")

def test_robot_descriptor_normalizes_required_fields():
    robot = RobotDescriptor(" robot-001 ", " Test Robot ")

    assert robot.robot_id == "robot-001"
    assert robot.name == "Test Robot"

@pytest.mark.parametrize(
    "robot_id,name",
    [("", "Robot"), ("robot-001", ""), (" ", "Robot"), ("robot-001", " ")],
)
def test_robot_descriptor_rejects_empty_required_fields(robot_id, name):
    with pytest.raises(ValueError):
        RobotDescriptor(robot_id, name)

def test_robot_descriptor_normalizes_optional_fields():
    robot = RobotDescriptor(
        "robot-001",
        "Test Robot",
        manufacturer=" GRIP ",
        model=" Simulator ",
        description=" Test description ",
    )

    assert robot.manufacturer == "GRIP"
    assert robot.model == "Simulator"
    assert robot.description == "Test description"

@pytest.mark.parametrize(
    "field_value",
    ["", " ", 123, False],
)
def test_robot_descriptor_rejects_invalid_optional_fields(field_value):
    with pytest.raises(ValueError):
        RobotDescriptor("robot-001", "Test Robot", manufacturer=field_value)

def test_robot_descriptor_is_immutable(descriptor):
    with pytest.raises(AttributeError):
        descriptor.name = "Changed"

def test_adapter_obeys_protocol(adapter):
    assert isinstance(adapter, RobotAdapter)

def test_registry_registers_robot(descriptor, adapter):
    registry = RobotRegistry()

    registration = registry.register(
        descriptor,
        adapter,
        capabilities=["navigation", "object_detection"],
    )

    assert registration.descriptor is descriptor
    assert registration.status == RobotStatus.REGISTERED
    assert registration.capabilities == frozenset(
        {"navigation", "object_detection"}
    )

def test_registry_rejects_duplicate_robot_id(descriptor, adapter):
    registry = RobotRegistry()
    registry.register(descriptor, adapter)

    with pytest.raises(DuplicateRobotError):
        registry.register(descriptor, adapter)

def test_registry_allows_only_one_concurrent_registration(descriptor):
    registry = RobotRegistry()
    barrier = Barrier(8)

    def register_robot():
        barrier.wait()
        try:
            registry.register(descriptor, FakeAdapter("robot-001"))
            return "registered"
        except DuplicateRobotError:
            return "duplicate"

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(lambda _: register_robot(), range(8)))

    assert results.count("registered") == 1
    assert results.count("duplicate") == 7
    assert len(registry.list_robots()) == 1

def test_registry_rejects_adapter_identity_mismatch(descriptor):
    registry = RobotRegistry()

    with pytest.raises(ValueError, match="must match"):
        registry.register(descriptor, FakeAdapter("robot-999"))

def test_registry_rejects_invalid_adapter(descriptor):
    registry = RobotRegistry()

    with pytest.raises(TypeError, match="RobotAdapter"):
        registry.register(descriptor, object())

@pytest.mark.parametrize("robot_id", ["", " ", None, 123, [], {}])
def test_registry_rejects_invalid_adapter_identity(descriptor, robot_id):
    registry = RobotRegistry()

    with pytest.raises(ValueError, match="Adapter robot_id"):
        registry.register(descriptor, FakeAdapter(robot_id))

@pytest.mark.parametrize("robot_id", [None, 123, [], {}, " "])
def test_registry_handles_invalid_lookup_ids(robot_id):
    registry = RobotRegistry()

    with pytest.raises(RobotNotFoundError):
        registry.get(robot_id)

    with pytest.raises(RobotNotFoundError):
        registry.get_adapter(robot_id)

    with pytest.raises(RobotNotFoundError):
        registry.set_status(robot_id, RobotStatus.AVAILABLE)

    assert registry.supports(robot_id, "navigation") is False

def test_registry_rejects_invalid_capabilities(descriptor, adapter):
    registry = RobotRegistry()

    with pytest.raises(ValueError):
        registry.register(descriptor, adapter, ["navigation", " "])

    with pytest.raises(ValueError):
        registry.register(descriptor, adapter, "navigation")

def test_registry_accepts_capability_generator(descriptor, adapter):
    registry = RobotRegistry()
    capabilities = (item for item in [" navigation ", "navigation", "mapping"])

    registration = registry.register(descriptor, adapter, capabilities)

    assert registration.capabilities == frozenset({"navigation", "mapping"})

@pytest.mark.parametrize(
    "capabilities",
    [["navigation", 123], ["navigation", None], [False]],
)
def test_registry_rejects_non_string_capabilities(
    descriptor,
    adapter,
    capabilities,
):
    registry = RobotRegistry()

    with pytest.raises(ValueError, match="non-empty string"):
        registry.register(descriptor, adapter, capabilities)

def test_registry_rejects_non_iterable_capabilities(descriptor, adapter):
    registry = RobotRegistry()

    with pytest.raises(ValueError, match="iterable"):
        registry.register(descriptor, adapter, None)

def test_registry_retrieves_adapter(descriptor, adapter):
    registry = RobotRegistry()
    registry.register(descriptor, adapter)

    assert registry.get_adapter("robot-001") is adapter

def test_registry_raises_for_unknown_robot():
    registry = RobotRegistry()

    with pytest.raises(RobotNotFoundError):
        registry.get("unknown")

def test_registry_lists_robots_in_stable_order():
    registry = RobotRegistry()

    registry.register(
        RobotDescriptor("robot-b", "Robot B"),
        FakeAdapter("robot-b"),
    )
    registry.register(
        RobotDescriptor("robot-a", "Robot A"),
        FakeAdapter("robot-a"),
    )

    assert [
        item.descriptor.robot_id for item in registry.list_robots()
    ] == ["robot-a", "robot-b"]

def test_registry_updates_robot_status(descriptor, adapter):
    registry = RobotRegistry()
    registry.register(descriptor, adapter)

    updated = registry.set_status("robot-001", RobotStatus.AVAILABLE)

    assert updated.status == RobotStatus.AVAILABLE
    assert registry.get("robot-001").status == RobotStatus.AVAILABLE

def test_registry_rejects_invalid_status(descriptor, adapter):
    registry = RobotRegistry()
    registry.register(descriptor, adapter)

    with pytest.raises(ValueError):
        registry.set_status("robot-001", "available")

def test_registry_tracks_capabilities_per_robot(descriptor, adapter):
    registry = RobotRegistry()
    registry.register(descriptor, adapter, ["navigation"])

    assert registry.supports("robot-001", "navigation")
    assert not registry.supports("robot-001", "manipulation")
    assert not registry.supports("unknown", "navigation")

def test_registry_snapshots_are_immutable(descriptor, adapter):
    registry = RobotRegistry()
    registration = registry.register(
        descriptor,
        adapter,
        ["navigation"],
    )

    with pytest.raises(AttributeError):
        registration.status = RobotStatus.ERROR

    with pytest.raises(AttributeError):
        registration.capabilities.add("manipulation")

def _move_registry_robot_to_status(registry, status):
    paths = {
        RobotStatus.REGISTERED: [],
        RobotStatus.AVAILABLE: [RobotStatus.AVAILABLE],
        RobotStatus.BUSY: [
            RobotStatus.AVAILABLE,
            RobotStatus.BUSY,
        ],
        RobotStatus.OFFLINE: [RobotStatus.OFFLINE],
        RobotStatus.ERROR: [
            RobotStatus.AVAILABLE,
            RobotStatus.ERROR,
        ],
        RobotStatus.DISABLED: [RobotStatus.DISABLED],
    }

    for next_status in paths[status]:
        registry.set_status("robot-001", next_status)

@pytest.mark.parametrize(
    "initial_status,next_status",
    [
        (RobotStatus.REGISTERED, RobotStatus.AVAILABLE),
        (RobotStatus.REGISTERED, RobotStatus.OFFLINE),
        (RobotStatus.REGISTERED, RobotStatus.DISABLED),
        (RobotStatus.AVAILABLE, RobotStatus.BUSY),
        (RobotStatus.AVAILABLE, RobotStatus.OFFLINE),
        (RobotStatus.AVAILABLE, RobotStatus.ERROR),
        (RobotStatus.AVAILABLE, RobotStatus.DISABLED),
        (RobotStatus.BUSY, RobotStatus.AVAILABLE),
        (RobotStatus.BUSY, RobotStatus.OFFLINE),
        (RobotStatus.BUSY, RobotStatus.ERROR),
        (RobotStatus.BUSY, RobotStatus.DISABLED),
        (RobotStatus.OFFLINE, RobotStatus.AVAILABLE),
        (RobotStatus.OFFLINE, RobotStatus.ERROR),
        (RobotStatus.OFFLINE, RobotStatus.DISABLED),
        (RobotStatus.ERROR, RobotStatus.OFFLINE),
        (RobotStatus.ERROR, RobotStatus.DISABLED),
        (RobotStatus.DISABLED, RobotStatus.REGISTERED),
    ],
)
def test_registry_allows_defined_status_transitions(
    descriptor,
    adapter,
    initial_status,
    next_status,
):
    registry = RobotRegistry()
    registry.register(descriptor, adapter)

    _move_registry_robot_to_status(registry, initial_status)

    updated = registry.set_status("robot-001", next_status)

    assert updated.status == next_status

@pytest.mark.parametrize(
    "initial_status,next_status",
    [
        (RobotStatus.REGISTERED, RobotStatus.BUSY),
        (RobotStatus.REGISTERED, RobotStatus.ERROR),
        (RobotStatus.AVAILABLE, RobotStatus.REGISTERED),
        (RobotStatus.BUSY, RobotStatus.REGISTERED),
        (RobotStatus.OFFLINE, RobotStatus.BUSY),
        (RobotStatus.ERROR, RobotStatus.AVAILABLE),
        (RobotStatus.ERROR, RobotStatus.BUSY),
        (RobotStatus.DISABLED, RobotStatus.AVAILABLE),
        (RobotStatus.DISABLED, RobotStatus.BUSY),
    ],
)
def test_registry_rejects_undefined_status_transitions(
    descriptor,
    adapter,
    initial_status,
    next_status,
):
    registry = RobotRegistry()
    registry.register(descriptor, adapter)

    _move_registry_robot_to_status(registry, initial_status)

    with pytest.raises(InvalidRobotStatusTransitionError):
        registry.set_status("robot-001", next_status)

    assert registry.get("robot-001").status == initial_status

def test_registry_allows_idempotent_status_updates(descriptor, adapter):
    registry = RobotRegistry()
    registry.register(descriptor, adapter)

    first = registry.set_status("robot-001", RobotStatus.AVAILABLE)
    second = registry.set_status("robot-001", RobotStatus.AVAILABLE)

    assert first.status == second.status == RobotStatus.AVAILABLE

def test_registry_lists_capabilities_for_one_robot():
    registry = RobotRegistry()
    registry.register(
        RobotDescriptor("robot-001", "Robot A"),
        FakeAdapter("robot-001"),
        ["navigation", "mapping", "navigation"],
    )

    assert registry.list_capabilities("robot-001") == (
        "mapping",
        "navigation",
    )

def test_registry_lists_unique_capabilities_across_all_robots():
    registry = RobotRegistry()

    registry.register(
        RobotDescriptor("robot-b", "Robot B"),
        FakeAdapter("robot-b"),
        ["navigation", "mapping"],
    )
    registry.register(
        RobotDescriptor("robot-a", "Robot A"),
        FakeAdapter("robot-a"),
        ["navigation", "manipulation"],
    )

    assert registry.list_capabilities() == (
        "manipulation",
        "mapping",
        "navigation",
    )

def test_registry_returns_empty_capabilities_when_no_robots_registered():
    assert RobotRegistry().list_capabilities() == ()

def test_registry_returns_empty_capabilities_for_robot_without_capabilities():
    registry = RobotRegistry()
    registry.register(
        RobotDescriptor("robot-001", "Robot A"),
        FakeAdapter("robot-001"),
    )

    assert registry.list_capabilities("robot-001") == ()

def test_registry_finds_all_robots_by_capability_in_stable_order():
    registry = RobotRegistry()

    registry.register(
        RobotDescriptor("robot-b", "Robot B"),
        FakeAdapter("robot-b"),
        ["navigation"],
    )
    registry.register(
        RobotDescriptor("robot-a", "Robot A"),
        FakeAdapter("robot-a"),
        ["navigation", "mapping"],
    )
    registry.register(
        RobotDescriptor("robot-c", "Robot C"),
        FakeAdapter("robot-c"),
        ["mapping"],
    )

    matches = registry.find_by_capability(" navigation ")

    assert tuple(
        item.descriptor.robot_id for item in matches
    ) == ("robot-a", "robot-b")

def test_registry_capability_discovery_includes_all_statuses():
    registry = RobotRegistry()

    registry.register(
        RobotDescriptor("robot-001", "Robot A"),
        FakeAdapter("robot-001"),
        ["navigation"],
    )
    registry.set_status("robot-001", RobotStatus.AVAILABLE)
    registry.set_status("robot-001", RobotStatus.OFFLINE)

    matches = registry.find_by_capability("navigation")

    assert len(matches) == 1
    assert matches[0].status == RobotStatus.OFFLINE

def test_registry_returns_empty_tuple_for_unknown_capability():
    registry = RobotRegistry()
    registry.register(
        RobotDescriptor("robot-001", "Robot A"),
        FakeAdapter("robot-001"),
        ["navigation"],
    )

    assert registry.find_by_capability("manipulation") == ()

@pytest.mark.parametrize("capability", ["", " ", None, 123])
def test_registry_rejects_invalid_capability_discovery(capability):
    with pytest.raises(ValueError):
        RobotRegistry().find_by_capability(capability)

@pytest.mark.parametrize("robot_id", ["", " ", 123])
def test_registry_rejects_invalid_robot_capability_lookup(robot_id):
    registry = RobotRegistry()

    with pytest.raises(RobotNotFoundError):
        registry.list_capabilities(robot_id)

def test_registry_raises_for_unknown_robot_capability_lookup():
    with pytest.raises(RobotNotFoundError):
        RobotRegistry().list_capabilities("unknown")

def test_registry_discovery_returns_immutable_snapshots():
    registry = RobotRegistry()
    registry.register(
        RobotDescriptor("robot-001", "Robot A"),
        FakeAdapter("robot-001"),
        ["navigation"],
    )

    matches = registry.find_by_capability("navigation")

    with pytest.raises(AttributeError):
        matches[0].capabilities.add("manipulation")

    assert registry.list_capabilities("robot-001") == ("navigation",)

def test_registry_claims_available_robot_atomically(descriptor, adapter):
    registry = RobotRegistry()
    registry.register(descriptor, adapter, ["navigation"])
    registry.set_status("robot-001", RobotStatus.AVAILABLE)

    claim = registry.claim_for_execution(
        "robot-001",
        "navigation",
    )

    assert claim.adapter is adapter
    assert isinstance(claim.token, int)
    assert claim.token > 0
    assert registry.get("robot-001").status == RobotStatus.BUSY

def test_registry_rejects_claim_for_unsupported_capability(descriptor, adapter):
    from src.robotics.registry import RobotCapabilityError

    registry = RobotRegistry()
    registry.register(descriptor, adapter, ["navigation"])
    registry.set_status("robot-001", RobotStatus.AVAILABLE)

    with pytest.raises(RobotCapabilityError):
        registry.claim_for_execution("robot-001", "manipulation")

    assert registry.get("robot-001").status == RobotStatus.AVAILABLE

def test_registry_rejects_second_claim_while_robot_is_busy(descriptor, adapter):
    from src.robotics.registry import RobotUnavailableError

    registry = RobotRegistry()
    registry.register(descriptor, adapter, ["navigation"])
    registry.set_status("robot-001", RobotStatus.AVAILABLE)

    registry.claim_for_execution("robot-001", "navigation")

    with pytest.raises(RobotUnavailableError):
        registry.claim_for_execution("robot-001", "navigation")

def test_registry_finishes_successful_execution(descriptor, adapter):
    registry = RobotRegistry()
    registry.register(descriptor, adapter, ["navigation"])
    registry.set_status("robot-001", RobotStatus.AVAILABLE)
    claim = registry.claim_for_execution("robot-001", "navigation")

    result = registry.finish_execution("robot-001", claim.token)

    assert result.status == RobotStatus.AVAILABLE

def test_registry_marks_failed_execution_as_error(descriptor, adapter):
    registry = RobotRegistry()
    registry.register(descriptor, adapter, ["navigation"])
    registry.set_status("robot-001", RobotStatus.AVAILABLE)
    claim = registry.claim_for_execution("robot-001", "navigation")

    result = registry.finish_execution(
        "robot-001",
        claim.token,
        failed=True,
    )

    assert result.status == RobotStatus.ERROR

def test_registry_does_not_overwrite_external_status_change(descriptor, adapter):
    from src.robotics.registry import RobotUnavailableError

    registry = RobotRegistry()
    registry.register(descriptor, adapter, ["navigation"])
    registry.set_status("robot-001", RobotStatus.AVAILABLE)
    claim = registry.claim_for_execution("robot-001", "navigation")

    registry.set_status("robot-001", RobotStatus.OFFLINE)

    with pytest.raises(RobotUnavailableError):
        registry.finish_execution("robot-001", claim.token)

    assert registry.get("robot-001").status == RobotStatus.OFFLINE

def test_stale_claim_cannot_finish_a_newer_reservation(
    descriptor,
    adapter,
):
    from src.robotics.registry import RobotUnavailableError

    registry = RobotRegistry()
    registry.register(descriptor, adapter, ["navigation"])
    registry.set_status("robot-001", RobotStatus.AVAILABLE)

    first_claim = registry.claim_for_execution(
        "robot-001",
        "navigation",
    )

    registry.set_status("robot-001", RobotStatus.OFFLINE)
    registry.set_status("robot-001", RobotStatus.AVAILABLE)

    second_claim = registry.claim_for_execution(
        "robot-001",
        "navigation",
    )

    assert first_claim.token != second_claim.token

    with pytest.raises(RobotUnavailableError):
        registry.finish_execution("robot-001", first_claim.token)

    assert registry.get("robot-001").status == RobotStatus.BUSY

    result = registry.finish_execution("robot-001", second_claim.token)

    assert result.status == RobotStatus.AVAILABLE

def test_registry_rejects_invalid_reservation_tokens(descriptor, adapter):
    registry = RobotRegistry()
    registry.register(descriptor, adapter, ["navigation"])
    registry.set_status("robot-001", RobotStatus.AVAILABLE)

    for token in (None, "", 0, -1, True, 1.5):
        with pytest.raises(ValueError):
            registry.finish_execution("robot-001", token)

def test_registry_allows_only_one_concurrent_claim(descriptor, adapter):
    registry = RobotRegistry()
    registry.register(descriptor, adapter, ["navigation"])
    registry.set_status("robot-001", RobotStatus.AVAILABLE)

    barrier = Barrier(8)

    def claim_robot():
        barrier.wait()
        try:
            registry.claim_for_execution("robot-001", "navigation")
            return "claimed"
        except Exception:
            return "rejected"

    with ThreadPoolExecutor(max_workers=8) as executor:
        results = list(executor.map(lambda _: claim_robot(), range(8)))

    assert results.count("claimed") == 1
    assert results.count("rejected") == 7
    assert registry.get("robot-001").status == RobotStatus.BUSY
