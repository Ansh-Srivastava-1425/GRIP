import json
from uuid import uuid4
from typing import Any

from src.ai.llm_client import LLMClient, LLMError
from src.core.task_models import (
    TaskAction,
    TaskDependency,
    TaskGraph,
    TaskPlan,
)


class LLMTaskInterpretationError(Exception):
    """Raised when an instruction cannot be interpreted by the LLM."""


class LLMTaskResponseError(LLMTaskInterpretationError):
    """Raised when the LLM returns an invalid task structure."""


class LLMTaskInterpreter:
    """Converts natural-language instructions into structured task plans."""

    SYSTEM_PROMPT = """
You are the task interpretation component of GRIP,
a robotics intelligence platform.

Convert the user's natural-language instruction into
a structured JSON task plan.

Return only valid JSON with this structure:

{
    "actions": [
        {
            "capability": "navigation",
            "target": "kitchen",
            "parameters": {}
        }
    ],
    "dependencies": []
}

Rules:
- Return only JSON. Never include Markdown.
- Every action must contain capability, target and parameters.
- Parameters must always be a JSON object.
- Dependencies must use zero-based action indices.
- Extract targets directly from the user's instruction.
- Translate each requested physical operation into an action.
- Use these capabilities when appropriate:
  navigation, object_detection, object_manipulation,
  device_control.
- For object manipulation, use operation "pick" or "place".
- For device control, use "turn_on" or "turn_off".
- Add dependencies whenever one action requires another
  action to finish first.
- Do not invent additional actions unrelated to the instruction.
- Do not decide whether a target is registered or supported.
  GRIP validates that separately.
- If the instruction genuinely contains no concrete robot task,
  do not invent actions. Return empty actions and empty dependencies.
- For a "place" operation, include the object being placed
  in parameters using the key "object".

Example:

User instruction:
Go to the kitchen, detect a red cup, pick it up,
and place it on the dining table.

Expected JSON:

{
    "actions": [
        {
            "capability": "navigation",
            "target": "kitchen",
            "parameters": {}
        },
        {
            "capability": "object_detection",
            "target": "red_cup",
            "parameters": {}
        },
        {
            "capability": "object_manipulation",
            "target": "red_cup",
            "parameters": {"operation": "pick"}
        },
        {
            "capability": "object_manipulation",
            "target": "dining_table",
            "parameters": {
                "operation": "place",
                "object": "red_cup"
            }
        }
    ],
    "dependencies": [
        {"prerequisite_index": 0, "dependent_index": 1},
        {"prerequisite_index": 1, "dependent_index": 2},
        {"prerequisite_index": 2, "dependent_index": 3}
    ]
}
"""

    def __init__(self, llm_client: LLMClient | None = None):
        self.llm_client = llm_client or LLMClient()

    def interpret(self, instruction: str) -> TaskPlan:
        """Generate a candidate task plan from a natural-language instruction."""

        if not isinstance(instruction, str) or not instruction.strip():
            raise LLMTaskInterpretationError(
                "Instruction must be a non-empty string."
            )

        try:
            response = self.llm_client.generate(
                prompt=instruction,
                system_prompt=self.SYSTEM_PROMPT,
            )
        except LLMError as exc:
            raise LLMTaskInterpretationError(
                "Could not interpret instruction using the LLM."
            ) from exc

        return self._build_task_plan(instruction, response)

    def _build_task_plan(
        self,
        instruction: str,
        response: str,
    ) -> TaskPlan:
        """Validate the LLM response and construct a task plan."""

        try:
            data = json.loads(response)
        except (json.JSONDecodeError, TypeError) as exc:
            raise LLMTaskResponseError(
                "LLM returned invalid JSON."
            ) from exc

        if not isinstance(data, dict):
            raise LLMTaskResponseError(
                "LLM response must be a JSON object."
            )

        if set(data) != {"actions", "dependencies"}:
            raise LLMTaskResponseError(
                "LLM response must contain only actions and dependencies."
            )

        actions_data = data["actions"]
        dependencies_data = data["dependencies"]

        if not isinstance(actions_data, list):
            raise LLMTaskResponseError("Actions must be a list.")

        if not isinstance(dependencies_data, list):
            raise LLMTaskResponseError("Dependencies must be a list.")

        if not actions_data:
            raise LLMTaskResponseError(
                "LLM did not generate any actions."
            )

        return self._construct_plan(
            instruction,
            actions_data,
            dependencies_data,
        )

    def _construct_plan(
        self,
        instruction: str,
        actions_data: list[Any],
        dependencies_data: list[Any],
    ) -> TaskPlan:
        """Convert validated LLM data into GRIP task models."""

        actions = {}

        for index, action_data in enumerate(actions_data):
            if not isinstance(action_data, dict):
                raise LLMTaskResponseError(
                    f"Action at index {index} must be an object."
                )

            if set(action_data) != {
                "capability",
                "target",
                "parameters",
            }:
                raise LLMTaskResponseError(
                    f"Action at index {index} has invalid fields."
                )

            capability = action_data["capability"]
            target = action_data["target"]
            parameters = action_data["parameters"]

            if (
                not isinstance(capability, str)
                or not capability.strip()
                or not isinstance(target, str)
                or not target.strip()
            ):
                raise LLMTaskResponseError(
                    f"Action at index {index} has an invalid capability or target."
                )

            if not isinstance(parameters, dict):
                raise LLMTaskResponseError(
                    f"Parameters for action {index} must be an object."
                )

            action_id = f"action_{uuid4().hex[:8]}"

            actions[action_id] = TaskAction(
                action_id=action_id,
                capability=capability.strip(),
                target=target.strip(),
                parameters=parameters,
            )

        action_ids = list(actions.keys())
        dependencies = []
        seen_dependencies = set()

        for dependency_data in dependencies_data:
            if (
                not isinstance(dependency_data, dict)
                or set(dependency_data) != {
                    "prerequisite_index",
                    "dependent_index",
                }
            ):
                raise LLMTaskResponseError(
                    "Each dependency must contain prerequisite_index "
                    "and dependent_index."
                )

            prerequisite = dependency_data["prerequisite_index"]
            dependent = dependency_data["dependent_index"]

            if (
                type(prerequisite) is not int
                or type(dependent) is not int
                or not 0 <= prerequisite < len(action_ids)
                or not 0 <= dependent < len(action_ids)
                or prerequisite == dependent
            ):
                raise LLMTaskResponseError(
                    "Dependency contains invalid action indices."
                )

            dependency_pair = (prerequisite, dependent)

            if dependency_pair in seen_dependencies:
                raise LLMTaskResponseError(
                    "Duplicate dependency detected."
                )

            seen_dependencies.add(dependency_pair)

            dependencies.append(
                TaskDependency(
                    prerequisite_action_id=action_ids[prerequisite],
                    dependent_action_id=action_ids[dependent],
                )
            )

        return TaskPlan(
            task_id=f"task_{uuid4().hex[:8]}",
            user_instruction=instruction,
            graph=TaskGraph(
                actions=actions,
                dependencies=dependencies,
            ),
        )
