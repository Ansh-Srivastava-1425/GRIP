import { useEffect, useRef, useState } from 'react'
import {
  AlertCircle,
  CheckCircle2,
  Clock3,
  LoaderCircle,
  Play,
  RefreshCw,
  ShieldCheck,
  Workflow,
} from 'lucide-react'

import { ApiError, gripApi } from '../../services/api.js'
import './ExecutionMonitorPage.css'

function StatusPill({ status }) {
  const normalized = String(status ?? 'unknown').toLowerCase()

  return (
    <span className={`monitor-status monitor-status-${normalized}`}>
      {normalized.replaceAll('_', ' ')}
    </span>
  )
}

function getMonitorError(error) {
  if (error instanceof ApiError) {
    if (error.code === 'TASK_NOT_EXECUTABLE') {
      return 'This task is no longer eligible for execution. Refresh its status.'
    }

    if (error.code === 'ROBOT_ASSIGNMENT_REJECTED') {
      return 'A robot assignment is no longer valid or available. Refresh the task and save valid robot assignments before executing again.'
    }

    if (error.code === 'SIMULATION_UNAVAILABLE') {
      return 'Simulation execution is currently unavailable.'
    }

    if (error.code === 'EXECUTION_INTERRUPTED') {
      return 'Execution was interrupted. The task requires state reconciliation before any further action.'
    }

    if (error.code === 'NETWORK_ERROR') {
      return 'Unable to connect to the GRIP API. Check that the backend is running.'
    }
  }

  return 'The request could not be completed. Refresh the task and try again if it remains eligible.'
}

function TaskList({ tasks, selectedTaskId, onSelect, disabled }) {
  if (tasks.length === 0) {
    return (
      <div className="monitor-empty">
        <Workflow size={25} />
        <strong>No tasks available</strong>
        <p>Create a task in Task Planner to see it here.</p>
      </div>
    )
  }

  return (
    <div className="monitor-task-list">
      {tasks.map((task) => (
        <button
          className={`monitor-task-item ${
            selectedTaskId === task.task_id ? 'is-selected' : ''
          }`}
          key={task.task_id}
          type="button"
          disabled={disabled}
          onClick={() => onSelect(task.task_id)}
          aria-pressed={selectedTaskId === task.task_id}
        >
          <span className="monitor-task-item-top">
            <span className="monitor-task-id">{task.task_id}</span>
            <StatusPill status={task.status} />
          </span>

          <span className="monitor-task-instruction">
            {task.user_instruction}
          </span>

          <span className="monitor-task-meta">
            {task.action_count} {task.action_count === 1 ? 'action' : 'actions'}
          </span>
        </button>
      ))}
    </div>
  )
}

function TaskDetails({ task }) {
  return (
    <div className="monitor-detail-content">
      <div className="monitor-detail-heading">
        <div>
          <span className="eyebrow">TASK DETAILS</span>
          <h2>{task.task_id}</h2>
        </div>
        <StatusPill status={task.status} />
      </div>

      <div className="monitor-instruction">
        <span className="monitor-detail-label">USER INSTRUCTION</span>
        <p>{task.user_instruction}</p>
      </div>

      <div className="monitor-section-heading">
        <h3>Execution actions</h3>
        <span>{task.actions?.length ?? 0} actions</span>
      </div>

      {task.actions?.length ? (
        <div className="monitor-action-list">
          {task.actions.map((action, index) => (
            <article className="monitor-action" key={action.action_id}>
              <span className="monitor-action-index">
                {String(index + 1).padStart(2, '0')}
              </span>

              <div className="monitor-action-body">
                <div className="monitor-action-top">
                  <strong>{action.capability}</strong>
                  <StatusPill status={action.status} />
                </div>
                <span className="monitor-action-target">
                  Target: {action.target}
                </span>
                <span className="monitor-action-assignment">
                  Assigned robot: {action.robot_id || 'Unassigned'}
                </span>
                <span className="monitor-action-id">{action.action_id}</span>
                {action.result_message && (
                  <span className="monitor-action-result">
                    Result: {action.result_message}
                  </span>
                )}
                {action.failure_reason && (
                  <span className="monitor-action-error">
                    Failure: {action.failure_reason}
                  </span>
                )}
              </div>
            </article>
          ))}
        </div>
      ) : (
        <p className="monitor-muted">This task contains no actions.</p>
      )}

      {task.dependencies?.length > 0 && (
        <div className="monitor-dependencies">
          <div className="monitor-section-heading">
            <h3>Action dependencies</h3>
            <span>{task.dependencies.length} relationships</span>
          </div>

          {task.dependencies.map((dependency, index) => (
            <div
              className="monitor-dependency"
              key={`${dependency.prerequisite_action_id}-${dependency.dependent_action_id}-${index}`}
            >
              <span>{dependency.prerequisite_action_id}</span>
              <span aria-hidden="true">→</span>
              <span>{dependency.dependent_action_id}</span>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}

export default function ExecutionMonitorPage() {
  const [tasks, setTasks] = useState([])
  const [selectedTaskId, setSelectedTaskId] = useState(null)
  const [selectedTask, setSelectedTask] = useState(null)
  const [isLoading, setIsLoading] = useState(true)
  const [isLoadingDetails, setIsLoadingDetails] = useState(false)
  const [isExecuting, setIsExecuting] = useState(false)
  const [error, setError] = useState('')
  const [listError, setListError] = useState('')
  const selectedTaskIdRef = useRef(null)
  const detailRequestId = useRef(0)

  async function loadTasks() {
    setIsLoading(true)
    setListError('')

    try {
      const result = await gripApi.getTasks()
      setTasks(result.items ?? [])

      const currentSelectedTaskId = selectedTaskIdRef.current

      if (currentSelectedTaskId) {
        const stillExists = result.items?.some(
          (task) => task.task_id === currentSelectedTaskId,
        )

        if (!stillExists) {
          selectedTaskIdRef.current = null
          detailRequestId.current += 1
          setSelectedTaskId(null)
          setSelectedTask(null)
          setIsLoadingDetails(false)
          setError('')
        }
      }
    } catch {
      setListError('Unable to load tasks from the GRIP API.')
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    let cancelled = false

    async function initialLoad() {
      try {
        const result = await gripApi.getTasks()

        if (!cancelled) {
          setTasks(result.items ?? [])
        }
      } catch {
        if (!cancelled) {
          setListError('Unable to load tasks from the GRIP API.')
        }
      } finally {
        if (!cancelled) {
          setIsLoading(false)
        }
      }
    }

    initialLoad()

    return () => {
      cancelled = true
    }
  }, [])

  async function handleSelectTask(taskId) {
    const requestId = ++detailRequestId.current
    selectedTaskIdRef.current = taskId
    setSelectedTaskId(taskId)
    setSelectedTask(null)
    setError('')
    setIsLoadingDetails(true)

    try {
      const task = await gripApi.getTask(taskId)
      if (requestId === detailRequestId.current) {
        setSelectedTask(task)
      }
    } catch (requestError) {
      if (requestId === detailRequestId.current) {
        setError(getMonitorError(requestError))
      }
    } finally {
      if (requestId === detailRequestId.current) {
        setIsLoadingDetails(false)
      }
    }
  }

  const actions = selectedTask?.actions ?? []
  const hasCompleteRobotAssignments =
    actions.length > 0 &&
    actions.every(
      (action) => typeof action.robot_id === 'string' && action.robot_id.trim(),
    )

  async function handleExecute() {
    if (
      !selectedTask ||
      selectedTask.status !== 'validated' ||
      !hasCompleteRobotAssignments ||
      isExecuting
    ) {
      return
    }

    const executingTaskId = selectedTask.task_id
    setError('')
    setIsExecuting(true)

    try {
      const updatedTask = await gripApi.executeTask(executingTaskId)
      if (selectedTaskIdRef.current === executingTaskId) {
        setSelectedTask(updatedTask)
      }

      setTasks((current) =>
        current.map((task) =>
          task.task_id === updatedTask.task_id
            ? {
                ...task,
                status: updatedTask.status,
                action_count: updatedTask.actions.length,
              }
            : task,
        ),
      )
    } catch (requestError) {
      setError(getMonitorError(requestError))

      if (
        requestError instanceof ApiError &&
        requestError.code === 'TASK_NOT_EXECUTABLE'
      ) {
        try {
          const refreshedTask = await gripApi.getTask(executingTaskId)
          if (selectedTaskIdRef.current === executingTaskId) {
            setSelectedTask(refreshedTask)
          }
        } catch {
          // Keep the original error visible if the refresh also fails.
        }
      }
    } finally {
      setIsExecuting(false)
    }
  }

  return (
    <section className="execution-monitor-page">
      <div className="page-heading">
        <div>
          <div className="eyebrow">GRIP PLATFORM MODULE</div>
          <h1>Execution Monitor</h1>
          <p>
            Inspect task execution states and monitor simulator activity.
          </p>
        </div>

        <button
          className="monitor-refresh-button"
          type="button"
          onClick={loadTasks}
          disabled={isLoading || isExecuting}
        >
          <RefreshCw size={15} />
          Refresh tasks
        </button>
      </div>

      <div className="monitor-simulation-notice">
        <div className="monitor-notice-icon">
          <ShieldCheck size={20} />
        </div>
        <div>
          <strong>Simulation-only execution</strong>
          <p>
            Execution requests are restricted to the GRIP simulator.
            This interface does not issue commands to physical robots.
          </p>
        </div>
        <span>HARDWARE DISABLED</span>
      </div>

      {listError && (
        <div className="monitor-error" role="alert">
          <AlertCircle size={18} />
          {listError}
        </div>
      )}

      <div className="monitor-layout">
        <section className="monitor-panel panel">
          <div className="monitor-panel-heading">
            <div>
              <h2>Task queue</h2>
              <p>{tasks.length} registered tasks</p>
            </div>
            <Clock3 size={19} />
          </div>

          {isLoading ? (
            <div className="monitor-loading">
              <LoaderCircle className="monitor-spinner" size={20} />
              Loading tasks...
            </div>
          ) : (
            <TaskList
              tasks={tasks}
              selectedTaskId={selectedTaskId}
              onSelect={handleSelectTask}
              disabled={isExecuting}
            />
          )}
        </section>

        <section className="monitor-panel monitor-details-panel panel">
          {!selectedTaskId ? (
            <div className="monitor-detail-placeholder">
              <Workflow size={29} />
              <h2>Select a task</h2>
              <p>
                Choose a task from the queue to inspect its actions and
                execution state.
              </p>
            </div>
          ) : isLoadingDetails ? (
            <div className="monitor-loading">
              <LoaderCircle className="monitor-spinner" size={20} />
              Loading task details...
            </div>
          ) : selectedTask ? (
            <>
              <TaskDetails task={selectedTask} />

              {error && (
                <div className="monitor-error" role="alert">
                  <AlertCircle size={18} />
                  {error}
                </div>
              )}

              <div className="monitor-execution-footer">
                <div className="monitor-execution-note">
                  <ShieldCheck size={16} />
                  <span>
                    {selectedTask.status === 'interrupted'
                      ? 'Execution was interrupted. State reconciliation is required.'
                      : selectedTask.status !== 'validated'
                        ? 'Only validated tasks can be executed.'
                        : hasCompleteRobotAssignments
                          ? 'All actions have assigned robots. This plan is eligible for simulator execution.'
                          : 'Assign an available compatible robot to every action before execution.'}
                  </span>
                </div>

                <button
                  className="monitor-execute-button"
                  type="button"
                  onClick={handleExecute}
                  disabled={
                    selectedTask.status !== 'validated' ||
                    isExecuting ||
                    !hasCompleteRobotAssignments
                  }
                >
                  {isExecuting ? (
                    <>
                      <LoaderCircle className="monitor-spinner" size={16} />
                      Executing simulation...
                    </>
                  ) : selectedTask.status === 'completed' ? (
                    <>
                      <CheckCircle2 size={16} />
                      Simulation completed
                    </>
                  ) : (
                    <>
                      <Play size={16} />
                      Execute simulation
                    </>
                  )}
                </button>
              </div>
            </>
          ) : (
            <div className="monitor-detail-placeholder">
              <AlertCircle size={25} />
              <h2>Task details unavailable</h2>
              <p>{error || 'Unable to retrieve this task.'}</p>
            </div>
          )}
        </section>
      </div>
    </section>
  )
}
