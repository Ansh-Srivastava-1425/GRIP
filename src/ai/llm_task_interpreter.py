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

Convert the user's instruction into a structured JSON task plan.

Return only valid JSON with this structure:

{
    "actions": [
        {
            "capability": "device_control",
            "target": "living_room_light",
            "parameters": {
                "operation": "turn_off"
            }
        }
    ],
    "dependencies": []
}

Rules:
- Return only JSON. Do not include Markdown.
- Every action must have capability, target and parameters.
- Parameters must be a JSON object.
- Dependencies must use action indices.
- Do not invent device capabilities or targets.
- If the instruction cannot be translated into concrete actions,
  return empty actions and empty dependencies.
- Never claim that an action is safe or authorized.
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
