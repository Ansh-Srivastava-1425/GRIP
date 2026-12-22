from src.ai.llm_task_interpreter import (
    LLMTaskInterpreter,
    LLMTaskInterpretationError,
)
from src.core.capability_registry import CapabilityRegistry
from src.core.task_orchestrator import TaskOrchestrator
from src.simulation.robot_simulator import RobotSimulator


def main():
    print("=" * 60)
    print("       GRIP - GENERAL ROBOTICS INTELLIGENCE PLATFORM")
    print("=" * 60)

    instruction = input("\nEnter your robot instruction: ").strip()

    if not instruction:
        print("[ERROR] Instruction cannot be empty.")
        return

    # Step 1: Configure robot capabilities
    registry = CapabilityRegistry()

    registry.register(
        "navigation",
        ["kitchen", "dining_table"],
    )

    registry.register(
        "object_detection",
        ["red_cup"],
    )

    registry.register(
        "object_manipulation",
        ["red_cup", "dining_table"],
    )

    registry.register(
        "device_control",
        ["living_room_light"],
    )

    # Step 2: Interpret natural-language instruction
    print("\n[GRIP] Interpreting instruction using local LLM...")

    interpreter = LLMTaskInterpreter()

    try:
        plan = interpreter.interpret(instruction)
    except LLMTaskInterpretationError as exc:
        print(f"\n[GRIP] Could not interpret instruction: {exc}")
        return

    print(f"[GRIP] Generated {len(plan.actions)} actions.")

    # Step 3: Display generated task plan
    print("\n[GRIP] Generated Task Plan:")

    for index, action in enumerate(plan.actions, start=1):
        print(
            f"  {index}. {action.capability} "
            f"-> {action.target} "
            f"| Parameters: {action.parameters}"
        )

    # Step 4: Configure simulator and orchestrator
    simulator = RobotSimulator(simulation_delay=1)

    orchestrator = TaskOrchestrator(
        capability_registry=registry,
        robot_executor=simulator,
    )

    # Step 5: Validate and execute
    print("\n[GRIP] Validating and executing task plan...")

    try:
        completed_plan = orchestrator.execute_plan(plan)

    except ValueError as exc:
        print(f"\n[GRIP] Task rejected: {exc}")
        return

    # Step 6: Report result
    print("\n" + "=" * 60)
    print("                 EXECUTION REPORT")
    print("=" * 60)

    for action in completed_plan.actions:
        print(
            f"[{action.status.value.upper()}] "
            f"{action.capability} -> {action.target}"
        )

        if action.failure_reason:
            print(f"  Reason: {action.failure_reason}")

    print(f"\nFinal Task Status: {completed_plan.status.value.upper()}")
    print("=" * 60)


if __name__ == "__main__":
    main()
