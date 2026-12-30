from types import MappingProxyType

from src.core.task_models import PlanValidationIssue, TaskAction


class ActionSchemaRegistry:
    """Validates action capabilities, operations, and parameters."""

    _SCHEMAS = MappingProxyType(
        {
            "navigation": MappingProxyType(
                {
                    "operations": None,
                    "required_parameters": frozenset(),
                    "allowed_parameters": frozenset(),
                }
            ),
            "object_detection": MappingProxyType(
                {
                    "operations": None,
                    "required_parameters": frozenset(),
                    "allowed_parameters": frozenset(),
                }
            ),
            "device_control": MappingProxyType(
                {
                    "operations": frozenset({"turn_on", "turn_off"}),
                    "required_parameters": frozenset({"operation"}),
                    "allowed_parameters": frozenset({"operation"}),
                }
            ),
            "object_manipulation": MappingProxyType(
                {
                    "operations": frozenset({"pick", "place"}),
                    "required_parameters": frozenset({"operation"}),
                    "allowed_parameters": frozenset({"operation", "object"}),
                }
            ),
        }
    )

    def validate(self, action: TaskAction) -> list[PlanValidationIssue]:
        issues = []
        parameters = action.parameters
        action_id = (
            action.action_id
            if isinstance(action.action_id, str)
            else None
        )

        def add_issue(code: str, message: str) -> None:
            issues.append(
                PlanValidationIssue(
                    code=code,
                    message=message,
                    action_id=action_id,
                )
            )

        if not isinstance(action.capability, str):
            add_issue(
                "INVALID_PARAMETER_TYPE",
                "Capability must be a string.",
            )
            return issues

        capability = action.capability
        schema = self._SCHEMAS.get(capability)

        if schema is None:
            add_issue(
                "UNSUPPORTED_CAPABILITY",
                f"Unsupported action capability: {capability!r}.",
            )
            return issues

        if not isinstance(parameters, dict):
            add_issue(
                "INVALID_PARAMETER_TYPE",
                "Action parameters must be a dictionary.",
            )
            return issues

        allowed_parameters = schema["allowed_parameters"]
        required_parameters = schema["required_parameters"]

        for parameter_name in parameters:
            if parameter_name not in allowed_parameters:
                add_issue(
                    "UNEXPECTED_PARAMETER",
                    f"Unexpected parameter {parameter_name!r} "
                    f"for capability {capability!r}.",
                )

        for parameter_name in required_parameters:
            if parameter_name not in parameters:
                add_issue(
                    "MISSING_PARAMETER",
                    f"Required parameter {parameter_name!r} is missing.",
                )

        operation = None

        if "operation" in parameters:
            operation = parameters["operation"]

            if not isinstance(operation, str):
                add_issue(
                    "INVALID_PARAMETER_TYPE",
                    "Parameter 'operation' must be a string.",
                )
            elif schema["operations"] is not None:
                if operation not in schema["operations"]:
                    add_issue(
                        "UNSUPPORTED_OPERATION",
                        f"Unsupported operation {operation!r} "
                        f"for capability {capability!r}.",
                    )

        if capability == "object_manipulation":
            if operation == "place":
                if "object" not in parameters:
                    add_issue(
                        "MISSING_PARAMETER",
                        "Placement requires an object name.",
                    )
                elif not isinstance(parameters["object"], str):
                    add_issue(
                        "INVALID_PARAMETER_TYPE",
                        "Parameter 'object' must be a string.",
                    )
                elif not parameters["object"].strip():
                    add_issue(
                        "INVALID_PARAMETER_VALUE",
                        "Parameter 'object' cannot be empty.",
                    )

            elif "object" in parameters:
                if not isinstance(parameters["object"], str):
                    add_issue(
                        "INVALID_PARAMETER_TYPE",
                        "Parameter 'object' must be a string.",
                    )
                elif not parameters["object"].strip():
                    add_issue(
                        "INVALID_PARAMETER_VALUE",
                        "Parameter 'object' cannot be empty.",
                    )

        return issues
