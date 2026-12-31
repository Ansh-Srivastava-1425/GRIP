import { useState } from 'react'
import {
  AlertCircle,
  ArrowRight,
  CheckCircle2,
  GitBranch,
  LoaderCircle,
  ShieldCheck,
  Sparkles,
} from 'lucide-react'

import { ApiError, gripApi } from '../../services/api.js'
import './TaskPlannerPage.css'

const MAX_INSTRUCTION_LENGTH = 2000

function getPlanningErrorMessage(error) {
  if (error instanceof ApiError) {
    if (error.code === 'TASK_VALIDATION_FAILED') {
      return 'GRIP could not validate this task plan. Refine the instruction and try again.'
    }

    if (error.status === 502) {
      return 'The task interpretation service is unavailable or could not interpret this instruction. Try again later.'
    }

    if (error.code === 'NETWORK_ERROR') {
      return 'Unable to connect to the GRIP API. Check that the backend is running.'
    }
  }

  return 'GRIP could not complete the planning request. Please try again.'
}

function getAssignmentErrorMessage(error) {
  if (error instanceof ApiError) {
    if (error.code === 'ROBOT_ASSIGNMENT_REJECTED') {
      return `Robot assignment rejected: ${error.message}`
    }

    if (error.code === 'NETWORK_ERROR') {
      return 'Unable to connect to GRIP while assigning robots.'
    }
  }

  return 'GRIP could not save the robot assignments. Please try again.'
}

function StatusPill({ status }) {
  const normalizedStatus = String(status ?? 'unknown').toLowerCase()

  return (
    <span className={`task-status task-status-${normalizedStatus}`}>
      {normalizedStatus.replaceAll('_', ' ')}
    </span>
  )
}

function TaskActionCard({
  action,
  index,
  robots,
  selectedRobotId,
  onRobotChange,
  disabled,
}) {
  const eligibleRobots = robots.filter(
    (robot) =>
      robot.status === 'available' &&
      robot.capabilities.includes(action.capability),
  )

  return (
    <article className="task-action-card">
      <div className="task-action-number">
        {String(index + 1).padStart(2, '0')}
      </div>

      <div className="task-action-content">
        <div className="task-action-heading">
          <span className="task-action-capability">
            {action.capability}
          </span>
          <StatusPill status={action.status} />
        </div>

        <div className="task-action-target">
          <span className="task-detail-label">TARGET</span>
          <span>{action.target || 'Not specified'}</span>
        </div>

        <label
          className="task-assignment-label"
          htmlFor={`robot-assignment-${action.action_id}`}
        >
          ASSIGNED ROBOT
        </label>

        <select
          id={`robot-assignment-${action.action_id}`}
          className="task-assignment-select"
          value={selectedRobotId}
          onChange={(event) => onRobotChange(action.action_id, event.target.value)}
          disabled={disabled || eligibleRobots.length === 0}
        >
          <option value="">
            {eligibleRobots.length > 0
              ? 'Select an available robot'
              : 'No eligible robot available'}
          </option>

          {eligibleRobots.map((robot) => (
            <option key={robot.robot_id} value={robot.robot_id}>
              {robot.name} ({robot.robot_id})
            </option>
          ))}
        </select>

        {eligibleRobots.length === 0 && (
          <p className="task-assignment-hint" role="status">
            No available registered robot supports this capability.
          </p>
        )}

        <span className="task-action-id">{action.action_id}</span>
      </div>
    </article>
  )
}

function TaskPlanResult({
  task,
  robots,
  selections,
  onRobotChange,
  onAssign,
  isAssigning,
  assignmentError,
  robotLoadError,
}) {
  const actions = task.actions ?? []
  const dependencies = task.dependencies ?? []
  const allAssigned =
    actions.length > 0 &&
    actions.every((action) => Boolean(selections[action.action_id]))

  const canAssign = task.status === 'validated' && allAssigned

  return (
    <section className="task-planner-result panel" aria-labelledby="task-result-title">
      <div className="task-result-header">
        <div>
          <div className="eyebrow">PLANNING RESULT</div>
          <h2 id="task-result-title">Generated task plan</h2>
        </div>

        <div className="task-result-status">
          <CheckCircle2 size={17} />
          <StatusPill status={task.status} />
        </div>
      </div>

      <div className="task-result-instruction">
        <span className="task-detail-label">USER INSTRUCTION</span>
        <p>{task.user_instruction}</p>
      </div>

      <div className="task-result-metadata">
        <div className="task-metadata-item">
          <span className="task-detail-label">TASK ID</span>
          <span className="task-metadata-value">{task.task_id}</span>
        </div>

        <div className="task-metadata-item">
          <span className="task-detail-label">PLANNED ACTIONS</span>
          <span className="task-metadata-value">{actions.length}</span>
        </div>

        <div className="task-metadata-item">
          <span className="task-detail-label">DEPENDENCIES</span>
          <span className="task-metadata-value">{dependencies.length}</span>
        </div>
      </div>

      <div className="task-result-section">
        <div className="task-result-section-heading">
          <h3>Task actions and robot assignments</h3>
          <span>{actions.length} actions</span>
        </div>

        {actions.length > 0 ? (
          <div className="task-action-list">
            {actions.map((action, index) => (
              <TaskActionCard
                key={action.action_id}
                action={action}
                index={index}
                robots={robots}
                selectedRobotId={selections[action.action_id] ?? ''}
                onRobotChange={onRobotChange}
                disabled={isAssigning || task.status !== 'validated'}
              />
            ))}
          </div>
        ) : (
          <p className="task-planner-muted">
            No actions were included in this plan.
          </p>
        )}
      </div>

      {robotLoadError && (
        <div className="task-planner-error" role="alert">
          <AlertCircle size={18} />
          <span>{robotLoadError}</span>
        </div>
      )}

      {assignmentError && (
        <div className="task-planner-error" role="alert">
          <AlertCircle size={18} />
          <span>{assignmentError}</span>
        </div>
      )}

      {actions.length > 0 && (
        <div className="task-assignment-footer">
          <p className="task-planner-muted">
            {allAssigned
              ? 'Every action has an explicit robot assignment.'
              : 'Select an eligible robot for every action before saving assignments.'}
          </p>

          <button
            className="task-planner-submit"
            type="button"
            onClick={onAssign}
            disabled={!canAssign || isAssigning}
          >
            {isAssigning ? (
              <>
                <LoaderCircle className="task-planner-spinner" size={17} />
                Saving assignments...
              </>
            ) : (
              <>
                <CheckCircle2 size={17} />
                Save robot assignments
              </>
            )}
          </button>
        </div>
      )}

      {dependencies.length > 0 && (
        <div className="task-result-section">
          <div className="task-result-section-heading">
            <h3>Action dependencies</h3>
            <span>{dependencies.length} relationships</span>
          </div>

          <div className="task-dependency-list">
            {dependencies.map((dependency, index) => (
              <div
                className="task-dependency-item"
                key={`${dependency.prerequisite_action_id}-${dependency.dependent_action_id}-${index}`}
              >
                <GitBranch size={16} />
                <span>{dependency.prerequisite_action_id}</span>
                <ArrowRight size={15} />
                <span>{dependency.dependent_action_id}</span>
              </div>
            ))}
          </div>
        </div>
      )}

      <div className="task-plan-safety-footer">
        <ShieldCheck size={17} />
        <span>
          Robot assignments are saved for review. Assigning robots does not
          execute commands or interact with physical hardware.
        </span>
      </div>
    </section>
  )
}

function TaskPlannerPage({ onTaskCreated }) {
  const [instruction, setInstruction] = useState('')
  const [isSubmitting, setIsSubmitting] = useState(false)
  const [isAssigning, setIsAssigning] = useState(false)
  const [task, setTask] = useState(null)
  const [robots, setRobots] = useState([])
  const [selections, setSelections] = useState({})
  const [error, setError] = useState('')
  const [assignmentError, setAssignmentError] = useState('')
  const [robotLoadError, setRobotLoadError] = useState('')
  const [validationMessage, setValidationMessage] = useState('')

  async function handleSubmit(event) {
    event.preventDefault()

    const normalizedInstruction = instruction.trim()

    if (!normalizedInstruction) {
      setValidationMessage('Enter a task instruction before planning.')
      return
    }

    if (normalizedInstruction.length > MAX_INSTRUCTION_LENGTH) {
      setValidationMessage(
        `Instructions must be ${MAX_INSTRUCTION_LENGTH} characters or fewer.`,
      )
      return
    }

    setValidationMessage('')
    setError('')
    setAssignmentError('')
    setRobotLoadError('')
    setTask(null)
    setRobots([])
    setSelections({})
    setIsSubmitting(true)

    try {
      const plannedTask = await gripApi.createTask(normalizedInstruction)
      setTask(plannedTask)
      onTaskCreated?.()

      try {
        const robotResponse = await gripApi.getRobots()
        setRobots(robotResponse.items ?? [])
      } catch {
        setRobotLoadError(
          'The task was created, but the robot registry could not be loaded. Refresh and try again.',
        )
      }
    } catch (requestError) {
      setError(getPlanningErrorMessage(requestError))
    } finally {
      setIsSubmitting(false)
    }
  }

  function handleRobotChange(actionId, robotId) {
    setSelections((current) => ({
      ...current,
      [actionId]: robotId,
    }))
    setAssignmentError('')
  }

  async function handleAssign() {
    if (!task || task.status !== 'validated') {
      return
    }

    const assignments = (task.actions ?? []).map((action) => ({
      action_id: action.action_id,
      robot_id: selections[action.action_id],
    }))

    if (
      assignments.length === 0 ||
      assignments.some((assignment) => !assignment.robot_id)
    ) {
      setAssignmentError(
        'Select an available compatible robot for every action.',
      )
      return
    }

    setIsAssigning(true)
    setAssignmentError('')

    try {
      const updatedTask = await gripApi.assignTaskRobots(
        task.task_id,
        assignments,
      )

      setTask(updatedTask)
      setSelections(
        Object.fromEntries(
          updatedTask.actions.map((action) => [
            action.action_id,
            action.robot_id ?? '',
          ]),
        ),
      )
      onTaskCreated?.()
    } catch (requestError) {
      setAssignmentError(getAssignmentErrorMessage(requestError))
    } finally {
      setIsAssigning(false)
    }
  }

  return (
    <section className="task-planner-page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">GRIP PLATFORM MODULE</div>
          <h1>Task Planner</h1>
          <p>
            Translate natural-language instructions into structured,
            validated robot task plans.
          </p>
        </div>
      </div>

      <div className="task-planner-safety">
        <div className="task-planner-safety-icon">
          <ShieldCheck size={20} />
        </div>

        <div>
          <strong>Planning and assignment only</strong>
          <p>
            GRIP interprets and validates instructions, then lets you assign
            registered robots. This module does not execute commands or
            interact with physical hardware.
          </p>
        </div>

        <span className="task-planner-mode-label">NO EXECUTION</span>
      </div>

      <section className="task-planner-form-panel panel">
        <div className="task-planner-panel-heading">
          <div className="task-planner-heading-icon">
            <Sparkles size={19} />
          </div>

          <div>
            <h2>Describe your task</h2>
            <p>Write an instruction in natural language.</p>
          </div>
        </div>

        <form onSubmit={handleSubmit}>
          <label
            className="task-planner-input-label"
            htmlFor="task-instruction"
          >
            TASK INSTRUCTION
          </label>

          <textarea
            id="task-instruction"
            className="task-planner-textarea"
            value={instruction}
            onChange={(event) => {
              setInstruction(event.target.value)
              setValidationMessage('')
            }}
            placeholder="Example: Move to the kitchen, inspect the table, and report any objects detected."
            maxLength={MAX_INSTRUCTION_LENGTH}
            rows={5}
            disabled={isSubmitting}
            aria-describedby="task-instruction-help"
          />

          <div className="task-planner-form-meta">
            <span id="task-instruction-help">
              Be specific about the task and its intended target.
            </span>

            <span className="task-planner-character-count">
              {instruction.length}/{MAX_INSTRUCTION_LENGTH}
            </span>
          </div>

          {validationMessage && (
            <p className="task-planner-inline-error" role="alert">
              <AlertCircle size={15} />
              {validationMessage}
            </p>
          )}

          {error && (
            <div className="task-planner-error" role="alert">
              <AlertCircle size={18} />
              <span>{error}</span>
            </div>
          )}

          <div className="task-planner-form-footer">
            <span className="task-planner-submit-note">
              <ShieldCheck size={15} />
              Validation and assignment only · No execution
            </span>

            <button
              className="task-planner-submit"
              type="submit"
              disabled={isSubmitting || !instruction.trim()}
            >
              {isSubmitting ? (
                <>
                  <LoaderCircle className="task-planner-spinner" size={17} />
                  Generating plan...
                </>
              ) : (
                <>
                  <Sparkles size={17} />
                  Generate task plan
                </>
              )}
            </button>
          </div>
        </form>
      </section>

      {task ? (
        <TaskPlanResult
          task={task}
          robots={robots}
          selections={selections}
          onRobotChange={handleRobotChange}
          onAssign={handleAssign}
          isAssigning={isAssigning}
          assignmentError={assignmentError}
          robotLoadError={robotLoadError}
        />
      ) : (
        <div className="task-planner-empty">
          <div className="task-planner-empty-icon">
            <GitBranch size={23} />
          </div>
          <h2>Your task plan will appear here</h2>
          <p>
            Submit an instruction to generate a structured plan and inspect
            its actions and dependencies.
          </p>
        </div>
      )}
    </section>
  )
}

export default TaskPlannerPage
