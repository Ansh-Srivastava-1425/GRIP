class CapabilityRegistry:
    """Maintains the capabilities supported by a robot."""

    def __init__(self):
        self._capabilities: dict[str, set[str]] = {}

    def register(self, capability: str, targets: list[str]) -> None:
        """Register a capability and its supported targets."""

        if not isinstance(capability, str) or not capability.strip():
            raise ValueError("Capability must be a non-empty string.")

        capability = capability.strip()

        if not isinstance(targets, list) or not targets:
            raise ValueError("Targets must be a non-empty list.")

        if any(not isinstance(target, str) or not target.strip() for target in targets):
            raise ValueError("Every target must be a non-empty string.")

        normalized_targets = {target.strip() for target in targets}

        self._capabilities.setdefault(capability, set()).update(
            normalized_targets
        )

    def supports(self, capability: str, target: str) -> bool:
        """Check whether a capability is supported for a target."""

        if not isinstance(capability, str) or not isinstance(target, str):
            return False

        capability = capability.strip()
        target = target.strip()

        return target in self._capabilities.get(capability, set())

    def list_capabilities(self) -> dict[str, list[str]]:
        """Return a deterministic snapshot of registered capabilities."""

        return {
            capability: sorted(targets)
            for capability, targets in sorted(self._capabilities.items())
        }
