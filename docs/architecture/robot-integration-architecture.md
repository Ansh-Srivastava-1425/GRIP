# GRIP — Robot Integration Architecture

**Status:** Implemented — GRIP v0.5.0 Robot-Aware Task Execution
**Scope:** Robot abstraction, registry and lifecycle, explicit task-action assignment, simulator dispatch, robot-aware execution, API integration, and dashboard visibility

## 1. Purpose

This document describes the robot-integration foundation introduced during GRIP v0.4 development.

The foundation allows GRIP to represent multiple robot identities behind a common adapter contract without enabling physical connectivity or hardware execution by default.

## 2. Robotics Models

Implemented in `src/robotics/models.py`.

### RobotDescriptor

Contains:
- `robot_id` — stable, non-empty identifier.
- `name` — non-empty display name.
- `manufacturer` — optional metadata.
- `model` — optional metadata.
- `description` — optional metadata.

Supplied strings are trimmed. The descriptor is immutable.

### RobotStatus

Currently defines:

- `REGISTERED`
- `AVAILABLE`
- `BUSY`
- `OFFLINE`
- `ERROR`
- `DISABLED`

### RobotRegistration

An immutable public snapshot containing the descriptor, status and registered capability names. It does not expose the adapter.

## 3. Robot Adapter Contracts

Implemented in `src/robotics/interfaces.py`.

`RobotAdapter` is a runtime-checkable structural protocol requiring:

- A `robot_id` property.
- An `execute(action: TaskAction)` method.

`RobotExecutionResult` defines the result contract through:

- `succeeded`: boolean.
- `message`: string.

These interfaces establish a common software integration boundary. They do not establish physical connectivity or authorize execution.

## 4. Robot Registry

Implemented in `src/robotics/registry.py`.

`RobotRegistry` stores robot descriptors, adapter references, status and per-robot capability names.

Current behaviour:

- Rejects duplicate robot IDs.
- Requires adapter and descriptor IDs to match.
- Validates and normalizes capability names.
- Supports adapter lookup separately from public registration snapshots.
- Returns robot listings in stable, sorted order.
- Supports status updates while preserving adapter and capabilities.
- Returns immutable registration snapshots.
- Protects registry operations with a re-entrant lock.

Available operations:

- `register`
- `get`
- `get_adapter`
- `list_robots`
- `set_status`
- `supports`
- `find_by_capability`
- `list_capabilities`
- `claim_for_execution`
- `finish_execution`

`claim_for_execution` atomically reserves an available robot that declares
the requested capability. It returns a `RobotExecutionClaim` containing the
adapter and a unique reservation token. The robot enters `BUSY`.

`finish_execution` requires the matching reservation token. A token is
invalidated when an external lifecycle transition moves a robot out of
`BUSY`, and a stale dispatch cannot finish a later reservation. Successful
execution returns the robot to `AVAILABLE`; an adapter exception marks it
`ERROR`. A simulator result that reports an unsuccessful action is still a
completed execution and returns the robot to `AVAILABLE`.

These reservation operations are protected by the registry lock. Only one
execution can hold a robot reservation at a time, while separate robots can
be reserved and executed concurrently.

`find_by_capability` returns immutable registration snapshots in sorted
robot-ID order. `list_capabilities` returns sorted, unique capability names
for one robot or across the registry. Both discovery operations include
registered robots regardless of lifecycle status. Discovery describes
declared capabilities; it does not imply that a robot is available,
connected or safe to execute.

Status updates enforce the following lifecycle transitions:

| Current status | Permitted next statuses |
| --- | --- |
| `REGISTERED` | `AVAILABLE`, `OFFLINE`, `DISABLED` |
| `AVAILABLE` | `BUSY`, `OFFLINE`, `ERROR`, `DISABLED` |
| `BUSY` | `AVAILABLE`, `OFFLINE`, `ERROR`, `DISABLED` |
| `OFFLINE` | `AVAILABLE`, `ERROR`, `DISABLED` |
| `ERROR` | `OFFLINE`, `DISABLED` |
| `DISABLED` | `REGISTERED` |

Setting the current status again is idempotent. An undefined transition raises
`InvalidRobotStatusTransitionError`. In particular, recovery from `ERROR`
requires an intermediate `OFFLINE` state, and a `DISABLED` robot must return
to `REGISTERED` before becoming `AVAILABLE`.

These are software-managed lifecycle states only. Connectivity checks, health
monitoring and automatic status updates are not implemented; a status change
does not verify a physical robot's condition or connectivity.

## 5. Simulator Integration

Implemented in `src/integrations/simulator/adapter.py`.

`SimulatorAdapter` implements the robot adapter contract and delegates actions to an exact `RobotSimulator` instance.

It validates robot IDs and action inputs, rejects simulator subclasses and other executor objects, and preserves the simulator's result semantics.

This is a software adapter around the existing simulator. It is not a physical robot driver and does not establish a network or hardware connection.

### 5.1 Multi-Robot Simulation and Task Dispatch

The multi-robot simulator provides controlled simulator dispatch to a
specific registered robot. It does not independently select robots or
make assignment decisions.

GRIP v0.5.0 connects this simulator to task orchestration. Each task
action must have an explicit robot assignment before execution.

Dispatch uses the assigned robot identifier and the robot registry's
execution-claim mechanism. If the robot cannot be claimed, execution
fails safely rather than silently selecting another robot.

Task actions continue to execute sequentially in dependency order.
Supporting multiple robots does not imply parallel task execution.

## 6. Application Runtime

The application runtime owns a shared RobotRegistry, a
RobotAssignmentService, a MultiRobotSimulator, and the task orchestration
components.

The assignment service and simulator use the same registry instance.
This ensures that assignment validation and execution dispatch operate
against the same registered robot inventory and lifecycle state.

## 7. Robot-Aware Assignment and Execution

GRIP v0.5.0 introduces explicit robot assignment as a separate
application-level stage after task planning.

### 7.1 Task Model

Each TaskAction may contain:
- `robot_id`: the explicitly assigned registered robot.
- `result_message`: the simulator execution result or failure detail.

Task dependencies and existing execution-state tracking remain intact.

### 7.2 Assignment Validation

The RobotAssignmentService validates the complete assignment batch
before mutating the task.

It verifies that:
- The task is in the VALIDATED state.
- Every task action has exactly one assignment.
- Every referenced robot exists in the registry.
- Each robot supports the action's required capability.
- Each robot is AVAILABLE.

An invalid or incomplete batch is rejected atomically. Assignments can
be changed while the task remains VALIDATED.

The language-model interpreter does not select robots. It remains
responsible for interpreting the requested task and producing the task
actions, capabilities, parameters, and dependencies.

### 7.3 Execution Preflight and Dispatch

Before execution begins, the orchestrator checks all action assignments
against the current registry state.

Execution is rejected before any action starts if an assignment is
missing, the robot is unknown, the required capability is unsupported,
or the robot is not AVAILABLE.

Actions are dispatched through MultiRobotSimulator using their explicit
robot assignments. The registry's atomic execution claim provides the
final availability check at dispatch time.

A robot that becomes unavailable after preflight causes safe execution
failure. GRIP does not silently reassign the action to another robot.

Actions continue to execute sequentially while respecting their
dependency order. Parallel multi-robot scheduling is not part of v0.5.0.

### 7.4 API and Dashboard Integration

The API exposes explicit task-action assignment and robot inventory
visibility. Assignment validation failures are returned without
partially changing the task.

Task action responses expose the assigned robot and simulator result.
The dashboard displays assignments, robot execution status, and
action-level results.

### 7.5 Current Safety and Scope Limits

The v0.5.0 execution path is simulator-only.

It does not provide:
- Physical robot command execution.
- ROS 2 or hardware integration.
- Automatic robot selection or reassignment.
- Parallel multi-robot scheduling.
- Autonomous fleet coordination.
- Robot registration or lifecycle-management API endpoints.

The registry must contain explicitly registered robots. A newly
registered robot is not assumed to be AVAILABLE, and an empty registry
does not produce simulated or fabricated robot inventory.

## 8. Testing Expectations

The foundation is tested independently of physical robots and external services.

Full regression checks:

- Backend: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q`
- Dashboard: `npm test -- --run`
- Dashboard lint: `npm run lint`
- Dashboard build: `npm run build`

## 9. Future Extensions — Not Yet Implemented

Potential future work, subject to separate design and validation,
includes:

- Controlled automatic robot assignment.
- Parallel execution and dependency-aware scheduling across robots.
- Physical robot adapters and hardware integration.
- ROS 2 integration.
- Robot telemetry and health monitoring.
- Persistent execution recovery and reconciliation.
- Expanded fleet coordination and operational safety mechanisms.

These are future directions, not capabilities delivered by GRIP
v0.5.0.
