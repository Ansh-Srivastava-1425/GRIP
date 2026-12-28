# GRIP — Backend API Contract

**Status:** Implemented baseline — GRIP v0.2 in progress
**Version:** 1.0
**API prefix:** `/api/v1`
**Scope:** Backend Integration Foundation (GRIP v0.2)

## 1. General Conventions

- Protocol: HTTP.
- Data format: JSON.
- Initial release: read-only.
- All responses use explicit public JSON structures.
- Task and error responses use immutable Pydantic response models.
- Internal Python dataclasses and mutable core objects must not be returned directly.
- Unexpected errors must not expose implementation details.
- The API uses an explicitly constructed shared application runtime.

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
      "version": "0.2.0",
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

## 6. Error Responses

All API errors use this JSON envelope:

    {
      "error": {
        "code": "RESOURCE_NOT_FOUND",
        "message": "The requested resource was not found."
      }
    }

Implemented error responses:

| HTTP status | Error code | Message |
|---|---|---|
| 404 | `RESOURCE_NOT_FOUND` | The requested resource was not found. |
| 422 | `VALIDATION_ERROR` | The request contains invalid or missing data. |
| 500 | `INTERNAL_SERVER_ERROR` | An unexpected internal error occurred. |
| Other HTTP errors | `HTTP_ERROR` | The request could not be completed. |

Error-handling requirements:
- Validation responses must not expose submitted input values or internal validation details.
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

## 9. Read-Only Boundary

The initial API does not expose operations for:

- Submitting natural-language commands.
- Creating or modifying task plans.
- Starting or stopping robot execution.
- Changing task or action statuses.
- Approving recovery decisions.
- Retrying interrupted actions.
- Direct device control.
- Live telemetry streaming.

These operations require additional authorization, validation, operational safety, and event-management design.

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
