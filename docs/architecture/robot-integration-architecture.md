# GRIP — Robot Integration Architecture

**Status:** Implemented — GRIP v0.4.0 Robot Integration Foundation
**Scope:** Robot abstraction, registration, lifecycle management, per-robot capability discovery, simulator adapter, standalone multi-robot simulation, and read-only robot inventory API/dashboard visibility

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

### 5.1 Standalone Multi-Robot Simulation

Implemented in `src/simulation/multi_robot_simulator.py`.

`MultiRobotSimulator` accepts an explicit robot ID and a `TaskAction`, claims
the selected robot through `RobotRegistry`, and executes through its registered
adapter. It returns a `RobotDispatchResult` containing the robot ID, action ID,
success flag and result message.

The dispatcher does not assign robots automatically or coordinate task
dependencies. Same-robot concurrent dispatches are rejected by the registry;
different registered robots can execute concurrently. Reservation tokens
prevent an earlier dispatch from releasing a newer reservation after an
external lifecycle change. Such a lifecycle change invalidates the registry
reservation but does not cancel an adapter call that is already running.

This is a standalone simulation foundation. It does not change the existing
v0.3 task-orchestration execution path or its API safety boundary.

## 6. Application Runtime

`ApplicationRuntime` owns a `RobotRegistry`. Each runtime receives an independent, initially empty registry.

Runtime construction does not register a robot, connect an adapter, start a robot or execute an action. Registration is explicit.

The existing global `CapabilityRegistry` remains the capability source used by the v0.3 task planner and orchestrator.

Per-robot capabilities stored in `RobotRegistry` are registration metadata.
The standalone multi-robot dispatcher uses them to validate an explicitly
selected robot before execution. They are not yet used by the v0.3 task
planner or orchestrator for automatic robot assignment or execution.

## 7. Execution and Safety Boundaries

The robot registry and simulator adapter are used by the standalone
multi-robot dispatcher, but are not yet connected to the existing
task-orchestration execution path.

Current limitations:

- `TaskAction` does not contain a `robot_id` field.
- The planner does not assign actions to registered robots.
- The orchestrator does not dispatch through `RobotRegistry`; the standalone multi-robot simulator is separate.
- The API exposes a read-only `GET /api/v1/robots` inventory endpoint. It does not expose robot registration or lifecycle mutation endpoints.
- The dashboard provides a Robot Fleet page showing registered robot metadata, software-managed status and declared capabilities.
- The dashboard does not provide robot registration, lifecycle mutation or execution controls.
- No ROS 2, network or physical hardware adapter is implemented.

The existing API execution safety boundary remains unchanged: task execution is restricted to the supported `RobotSimulator` implementation.

Registration and execution are separate operations. Registering an adapter must never implicitly connect hardware or initiate execution.

## 8. Testing Expectations

The foundation is tested independently of physical robots and external services.

Full regression checks:

- Backend: `PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 .venv/bin/python -m pytest -q`
- Dashboard: `npm test -- --run`
- Dashboard lint: `npm run lint`
- Dashboard build: `npm run build`

## 9. Planned Extensions — Not Yet Implemented

The broader v0.4 direction includes:

- Robot-aware task assignment and integration with the existing task-orchestration path.
- Future ROS 2 or hardware adapter boundaries, without enabling physical execution by default.

Future implementations must distinguish configured identity, simulated execution, verified physical connectivity and actual physical telemetry.

Physical execution requires a separate safety, authorization and verification design.
