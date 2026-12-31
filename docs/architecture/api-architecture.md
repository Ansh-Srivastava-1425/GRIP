# GRIP — Backend API Architecture

**Status:** Implemented — GRIP v0.5.0 Robot-Aware Task Execution
**Version:** 1.1
**Scope:** Task planning, explicit robot assignment, robot inventory, and simulator-only robot-aware execution

## 1. Purpose

The GRIP Backend API provides a controlled interface between the operations dashboard, external applications, and the existing robotics intelligence platform.

The API exposes application state and coordinates approved application-level operations without duplicating core planning, validation, execution, or safety logic.

## 2. Architectural Boundaries

The backend is organized into API, application, core, AI and simulation layers.

### 2.1 API Layer — `src/api/`

Responsibilities:

- HTTP routing and request handling.
- Request and response validation.
- API versioning.
- Consistent error responses.
- Access to the shared application runtime.
- HTTP status-code management.

The API layer must not implement independent task-planning or robot-execution logic.

### 2.2 Application Layer — `src/application/`

Responsibilities:

- Natural-language task planning through the AI interpreter.
- Task repository management.
- Application lifecycle coordination.
- Access to shared application state.
- Coordination between API requests and core services.

The application layer provides an abstraction between HTTP routes and mutable core objects.

### 2.3 Core Layer — `src/core/`

Responsibilities remain with existing components:

- Task planning and dependency validation.
- Task orchestration.
- Execution-state transitions.
- Capability validation.
- Robot-state reconciliation.
- Recovery recommendations.

The API must reuse these components rather than recreate their functionality.

### 2.4 AI and Simulation Layers

`src/ai/` retains natural-language interpretation and LLM communication.

`src/simulation/` retains simulated robot execution.
API startup does not require a reachable Ollama server. The LLM client is configured during runtime construction; network communication occurs when a task instruction is interpreted.

## 3. Application State and Repository

The initial implementation uses an in-memory task repository.

The repository must:

- Store task plans by unique task ID.
- Prevent accidental replacement of existing task IDs.
- Provide retrieval and listing operations.
- Keep repository operations independent of HTTP.
- Expose stable interfaces that can later support persistent storage.

Task plans remain owned by the application layer.

The repository stores references to application-owned task plans. Its lock
protects repository dictionary operations, but does not synchronize mutations
to the referenced task-plan objects. It does not independently manage execution
transitions.

The `TaskExecutionManager` validates and applies action-level status
transitions. The `TaskOrchestrator` coordinates execution and updates
task-plan-level status. Robot-state reconciliation records reconciliation
results separately and does not automatically change execution status.

The API must not create a separate copy of task execution state.

## 4. Dependency Injection

Application services are constructed explicitly by the application runtime.
The `create_app()` factory accepts an optional runtime, creates a default one
when none is supplied, and exposes the shared instance through
`app.state.runtime`. API route handlers access that shared runtime rather than
constructing their own core services.

Task execution is serialized by a lock owned by the application runtime. This protects concurrent execution requests handled by the same runtime in a single process. It does not provide cross-process or multi-worker coordination; a future multi-worker deployment will require shared execution coordination.

The capability registry supplied to the orchestrator must be the same registry
exposed through the application layer. Capability registration is explicit;
the initial implementation does not provide a dynamic registration API or
guarantee synchronization for concurrent registration and reads. API startup
must not invoke the LLM or execute robot actions.

This allows:

- Isolated unit testing.
- Mocked robot executors.
- Controlled simulator configuration.
- Independent API instances.
- Future replacement of infrastructure components.

Importing the API application must not execute robot actions or initiate LLM requests.

## 5. Current Safety Boundary

The v0.5 API supports task planning, explicit robot assignment, robot
inventory inspection, and controlled simulator execution. Physical robot
execution is not enabled.

The API exposes:
- System health and application information.
- Registered capabilities.
- Task creation from natural-language instructions.
- Task inspection.
- Explicit action-to-robot assignment.
- Read-only robot inventory.
- Robot-aware simulator execution.

The assignment endpoint delegates to `RobotAssignmentService`. It validates
the complete assignment batch before mutating the plan. The orchestrator
preflights every assigned robot before execution, then dispatches actions
through `MultiRobotSimulator`. The registry's execution claim is the final
atomic availability check. The API runtime lock serializes assignment and
execution operations within one process.

Execution is restricted to stored, previously validated plans with complete
valid assignments and registered simulator adapters. Arbitrary client-supplied
action plans, automatic robot assignment, parallel task execution, and custom
physical executors are not accepted.

The API must not expose endpoints that:
- Modify execution statuses outside the task lifecycle or orchestrator.
- Automatically retry interrupted actions.
- Approve recovery recommendations.
- Bypass task validation.
- Directly control physical devices.

Physical-device control, automatic retry, and recovery approval require separate safety and authorization designs.

## 6. Execution-State Integrity

The API must preserve the existing execution lifecycle.

In particular:
- Invalid plans must remain rejected before execution.
- Interrupted actions must not be treated as ordinary failures.
- Reconciliation must not silently change execution status.
- Unknown physical outcomes must remain explicitly unknown.
- Recovery recommendations must remain recommendations.
- Human approval requirements must never be bypassed.

## 7. Robot Representation

The API exposes read-only robot inventory through `GET /api/v1/robots`.
It does not expose robot registration or lifecycle mutation, physical
connectivity, or live robot telemetry.

Task action responses include the assigned `robot_id` and `result_message`
when available. API responses must distinguish:

- Configured robot information.
- Simulated execution.
- Verified physical connectivity.
- Actual physical telemetry.

A simulated robot must never be presented as a physically connected robot.

## 8. API Versioning

All initial endpoints will use the `/api/v1/` prefix.

Breaking changes to request or response contracts require an appropriate API version change.

## 9. Communication

The initial dashboard integration will use HTTP and JSON.

WebSocket communication is deferred until a reliable event-publication mechanism exists.

The API must not simulate live telemetry by presenting periodically refreshed static data as real-time robot information.

## 10. Error Handling

The API should provide consistent error responses.

Expected categories include:

- Invalid requests.
- Missing resources.
- Conflicting resources.
- Invalid application state.
- Internal server errors.

Internal exception details and sensitive implementation information must not be exposed to clients.

## 11. Testing Requirements

The API must be independently testable without physical robots or an available LLM.

Tests must cover:

- Dependency injection.
- Request and response validation.
- Repository behaviour.
- Missing resources.
- Error handling.
- Safety boundaries.
- Preservation of existing core behaviour.

## 12. Future Extensions

Potential future extensions include:

- Persistent task storage.
- Authentication and authorization.
- WebSocket event streaming.
- Controlled robot registration and lifecycle management.
- Physical robot connectivity and verified telemetry.
- User-approved execution and recovery workflows.
- Carefully validated parallel scheduling and multi-robot coordination.

These capabilities require explicit architectural decisions, safety analysis,
and tests. They are not implied by the v0.5 simulator integration.
