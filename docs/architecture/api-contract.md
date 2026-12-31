# GRIP — Backend API Contract

**Status:** Implemented — GRIP v0.3.0
**Version:** 1.0
**API prefix:** `/api/v1`
**Scope:** AI Task Planning and Simulator Execution (GRIP v0.3.0)

## 1. General Conventions

- Protocol: HTTP.
- Data format: JSON.
- Supported operations: task planning, task inspection, and simulator-only task execution.
- All responses use explicit public JSON structures.
- Task and error responses use immutable Pydantic response models.
- Internal Python dataclasses and mutable core objects must not be returned directly.
- Unexpected errors must not expose implementation details.
- The API uses an explicitly constructed shared application runtime.
- Task creation and task execution are separate operations.
- Execution accepts only stored, previously validated plans and the supported simulator.

## 2. Health

### GET `/api/v1/health`

Reports whether the API service is operational.

Response: `200 OK`

    {"status": "ok"}

This endpoint does not guarantee physical robot connectivity, robot readiness, or LLM availability.

## 3. System Information

### GET `/api/v1/system`

Returns application configuration.

Response: `200 OK`

    {
      "name": "GRIP",
      "version": "0.3.0",
      "environment": "development"
    }

These are default example values. Actual values come from `ApplicationSettings`.

## 4. Capabilities

### GET `/api/v1/capabilities`

Returns capabilities registered with the application.

Response: `200 OK`

    {
      "items": [
        {"name": "grasp", "targets": ["arm"]},
        {"name": "move", "targets": ["arm", "mobile_base"]}
      ],
      "total": 2
    }

Each item contains:
- `name`: registered capability name.
- `targets`: supported targets.

Names and targets are returned in deterministic sorted order. An empty registry returns `{"items": [], "total": 0}`.

The API must not invent capabilities or targets.

## 5. Tasks

### GET `/api/v1/tasks`

Returns summaries of application-owned task plans.

Response: `200 OK`

    {
      "items": [
        {
          "task_id": "task-001",
          "user_instruction": "Move the box to the table",
          "status": "validated",
          "action_count": 2
        }
      ],
      "total": 1
    }

Each summary contains:
- `task_id`
- `user_instruction`
- `status`
- `action_count`

An empty repository returns `{"items": [], "total": 0}`.

The initial implementation uses an in-memory repository with a lock protecting dictionary operations. It stores references to application-owned task plans so execution-state changes remain visible through subsequent API reads. The lock does not synchronize mutations to those task-plan objects. The repository does not manage execution transitions.

### POST `/api/v1/tasks`

Interprets a natural-language instruction, constructs a structured task plan,
validates its capabilities, action schemas, and dependencies, and stores the
validated plan. This endpoint does not execute actions.

Request:

    {
      "instruction": "Move the box to the table"
    }

Request rules:
- `instruction` must be a string containing 1–2000 characters.
- Leading and trailing whitespace is removed.
- Empty or invalid request data returns `422 VALIDATION_ERROR`.

Response: `201 Created`

Returns a `TaskDetailResponse` containing the newly validated task plan.

Additional errors:

| HTTP status | Error code | Meaning |
|---|---|---|
| 422 | `TASK_VALIDATION_FAILED` | The interpreted plan failed task validation. The response includes safe validation issue codes. |
| 502 | `TASK_INTERPRETATION_FAILED` | The instruction could not be interpreted by the LLM service. |

Task planning and execution are deliberately separate operations.

### GET `/api/v1/tasks/{task_id}`

Returns one task plan and its associated actions.

Response: `200 OK`

    {
      "task_id": "task-002",
      "user_instruction": "Pick up the object",
      "status": "interrupted",
      "actions": [
        {
          "action_id": "action-001",
          "capability": "move",
          "target": "mobile_base",
          "status": "completed",
          "failure_reason": null
        },
        {
          "action_id": "action-002",
          "capability": "grasp",
          "target": "arm",
          "status": "interrupted",
          "failure_reason": "Execution outcome is uncertain."
        }
      ],
      "dependencies": [
        {
          "prerequisite_action_id": "action-001",
          "dependent_action_id": "action-002"
        }
      ]
    }

Task fields:
- `task_id`
- `user_instruction`
- `status`
- `actions`
- `dependencies`

Action fields:
- `action_id`
- `capability`
- `target`
- `status`
- `failure_reason`, which may be `null`.

Dependency fields:
- `prerequisite_action_id`
- `dependent_action_id`

Action parameters and internal execution data are intentionally excluded.

Unknown task identifiers return HTTP `404`.

### POST `/api/v1/tasks/{task_id}/execute`

Executes a previously stored and validated task plan using the supported
`RobotSimulator`. The request does not accept arbitrary action payloads.

Preconditions:
- The task identifier must exist.
- The task must have status `validated`.
- The runtime must have the supported simulator executor.

Response: `200 OK`

Returns the updated `TaskDetailResponse`, including the resulting task and
action execution statuses.

Execution errors:

| HTTP status | Error code | Meaning |
|---|---|---|
| 404 | `RESOURCE_NOT_FOUND` | The requested task does not exist. |
| 409 | `TASK_NOT_EXECUTABLE` | The task is not in a state that permits execution. |
| 500 | `EXECUTION_INTERRUPTED` | Execution stopped unexpectedly and requires state reconciliation. |
| 503 | `SIMULATION_UNAVAILABLE` | The supported simulator executor is unavailable. |

Concurrent execution requests are serialized by a runtime-owned lock within
the same application process. This does not provide multi-process coordination.

Physical robot execution, automatic retries, and arbitrary client-supplied
execution plans are not supported.

## 6. Error Responses

All API errors use this JSON envelope:

    {
      "error": {
        "code": "RESOURCE_NOT_FOUND",
        "message": "The requested resource was not found."
      }
    }

Implemented error responses:

| HTTP status | Error code | Context |
|---|---|---|
| 404 | `RESOURCE_NOT_FOUND` | Requested resource does not exist. |
| 422 | `VALIDATION_ERROR` | Request data is invalid or missing. |
| 422 | `TASK_VALIDATION_FAILED` | The interpreted task plan failed validation. Includes safe issue codes. |
| 409 | `TASK_NOT_EXECUTABLE` | Task is not eligible for execution. |
| 500 | `EXECUTION_INTERRUPTED` | Simulator execution stopped unexpectedly. |
| 500 | `INTERNAL_SERVER_ERROR` | An unexpected API error occurred. |
| 502 | `TASK_INTERPRETATION_FAILED` | LLM task interpretation failed. |
| 503 | `SIMULATION_UNAVAILABLE` | Supported simulator executor is unavailable. |
| Other HTTP errors | `HTTP_ERROR` | The request could not be completed. |

`TASK_VALIDATION_FAILED` uses the extended `TaskValidationErrorResponse`
structure. It includes an `issues` collection containing safe issue codes and
optional action identifiers. Other listed errors use the generic API error
envelope.

Error-handling requirements:
- Validation responses must not expose submitted input values or sensitive implementation details. Task-plan validation responses may expose documented safe issue codes and action identifiers.
- Unexpected exceptions must not expose stack traces, credentials, connection details, or exception messages.
- Unexpected exceptions are logged internally.
- Non-404 HTTP errors must not expose their original exception details.
- Original HTTP status codes and applicable response headers are preserved.

## 7. Status Serialization

Task and action statuses use the existing `TaskStatus.value` strings:

- `pending`
- `validated`
- `executing`
- `completed`
- `failed`
- `interrupted`
- `blocked`

The API preserves the distinction between:
- `failed`: execution failure was reported.
- `interrupted`: execution outcome is uncertain.
- `blocked`: execution cannot proceed because prerequisites are unresolved.

Reconciliation outcomes remain separate from execution statuses. API reads must not change task state or imply that physical robot state has been reconciled.

## 8. Pagination

Pagination is not implemented in the initial release.

Collection responses include `items` and `total` so pagination can be introduced later without changing the meaning of existing fields.

## 9. Current Safety Boundary

The v0.3 API supports natural-language task planning, task inspection, and
controlled simulator execution.

The API does not support:

- Physical robot execution or direct physical device control.
- Arbitrary client-supplied action plans.
- Execution of plans that have not passed validation.
- Automatic retries of interrupted actions.
- Direct API modification of task or action execution statuses.
- Approval of recovery recommendations.
- Live robot telemetry or verified physical robot connectivity.

Execution is restricted to stored, validated task plans and the supported
`RobotSimulator` implementation. Interrupted execution requires state
reconciliation; it must not be silently retried or treated as a confirmed
physical outcome.

Future physical execution requires separate hardware integration, safety
validation, authorization, and operational controls.

## 10. Deferred Resources

The following resources are excluded from the initial API release:

- Robot inventory.
- Safety-event history.
- Reconciliation history.
- Recovery recommendations.

The application does not yet provide authoritative application-level models and stores for these resources. Their endpoints will be introduced when the underlying models, data ownership, and lifecycle are implemented.

## 11. Contract Evolution

The API contract is versioned independently from the internal Python implementation.

Internal refactoring must not break the public response structure.

Changes to public fields, status meanings, error codes, or endpoint behavior require contract review and appropriate tests.
