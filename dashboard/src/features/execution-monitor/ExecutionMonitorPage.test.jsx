
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { ApiError, gripApi } from '../../services/api.js'
import ExecutionMonitorPage from './ExecutionMonitorPage.jsx'

vi.mock('../../services/api.js', () => ({
  ApiError: class ApiError extends Error {
    constructor(message, { code = 'API_ERROR', status = null } = {}) {
      super(message)
      this.name = 'ApiError'
      this.code = code
      this.status = status
    }
  },
  gripApi: {
    getTasks: vi.fn(),
    getTask: vi.fn(),
    executeTask: vi.fn(),
  },
}))

const taskSummary = {
  task_id: 'task-1',
  user_instruction: 'Move to the kitchen',
  status: 'validated',
  action_count: 1,
}

const taskDetail = {
  ...taskSummary,
  actions: [
    {
      action_id: 'action-1',
      capability: 'navigation',
      target: 'kitchen',
      status: 'pending',
      failure_reason: null,
      robot_id: 'robot-001',
      result_message: null,
    },
  ],
  dependencies: [],
}

function setupSuccessfulApi() {
  gripApi.getTasks.mockResolvedValue({
    items: [taskSummary],
    total: 1,
  })
  gripApi.getTask.mockResolvedValue(taskDetail)
}

describe('ExecutionMonitorPage', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    setupSuccessfulApi()
  })

  it('loads the task queue and displays selected task details', async () => {
    render(<ExecutionMonitorPage />)

    expect(await screen.findByText('Move to the kitchen')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', {
      name: /Move to the kitchen/,
    }))

    expect(await screen.findByText('USER INSTRUCTION')).toBeInTheDocument()
    expect(screen.getByText('action-1')).toBeInTheDocument()
    expect(screen.getByText('Target: kitchen')).toBeInTheDocument()
    expect(gripApi.getTask).toHaveBeenCalledWith('task-1')
  })

  it('executes a validated task and updates its displayed status', async () => {
    gripApi.executeTask.mockResolvedValue({
      ...taskDetail,
      status: 'completed',
      actions: [
        { ...taskDetail.actions[0], status: 'completed' },
      ],
    })

    render(<ExecutionMonitorPage />)

    fireEvent.click(await screen.findByRole('button', {
      name: /Move to the kitchen/,
    }))

    const executeButton = await screen.findByRole('button', {
      name: /Execute simulation/,
    })

    fireEvent.click(executeButton)

    await waitFor(() => {
      expect(gripApi.executeTask).toHaveBeenCalledWith('task-1')
    })

    expect(
      await screen.findByRole('button', { name: /Simulation completed/ }),
    ).toBeDisabled()
    expect(screen.getAllByText('completed').length).toBeGreaterThan(0)
  })

  it('displays the assigned robot and simulator result and failure details', async () => {
    gripApi.getTask.mockResolvedValue({
      ...taskDetail,
      actions: [
        {
          ...taskDetail.actions[0],
          result_message: 'Navigation completed successfully.',
          failure_reason: 'Previous retry failed.',
        },
      ],
    })

    render(<ExecutionMonitorPage />)

    fireEvent.click(await screen.findByRole('button', {
      name: /Move to the kitchen/,
    }))

    expect(await screen.findByText('Assigned robot: robot-001')).toBeInTheDocument()
    expect(screen.getByText('Result: Navigation completed successfully.')).toBeInTheDocument()
    expect(screen.getByText('Failure: Previous retry failed.')).toBeInTheDocument()
  })

  it('blocks execution when any action has no robot assignment', async () => {
    gripApi.getTask.mockResolvedValue({
      ...taskDetail,
      actions: [
        {
          ...taskDetail.actions[0],
          robot_id: null,
        },
      ],
    })

    render(<ExecutionMonitorPage />)

    fireEvent.click(await screen.findByRole('button', {
      name: /Move to the kitchen/,
    }))

    expect(await screen.findByText('Assigned robot: Unassigned')).toBeInTheDocument()
    expect(
      screen.getByText(/Assign an available compatible robot to every action/),
    ).toBeInTheDocument()

    const executeButton = screen.getByRole('button', {
      name: /Execute simulation/,
    })

    expect(executeButton).toBeDisabled()

    fireEvent.click(executeButton)
    expect(gripApi.executeTask).not.toHaveBeenCalled()
  })

  it('does not permit execution when a task has no actions', async () => {
    gripApi.getTask.mockResolvedValue({
      ...taskDetail,
      actions: [],
    })

    render(<ExecutionMonitorPage />)

    fireEvent.click(await screen.findByRole('button', {
      name: /Move to the kitchen/,
    }))

    expect(
      await screen.findByRole('button', { name: /Execute simulation/ }),
    ).toBeDisabled()

    expect(gripApi.executeTask).not.toHaveBeenCalled()
  })

  it('shows a clear message when a robot assignment is rejected before execution', async () => {
    gripApi.executeTask.mockRejectedValue(
      new ApiError('Robot assignment rejected', {
        code: 'ROBOT_ASSIGNMENT_REJECTED',
        status: 409,
      }),
    )

    render(<ExecutionMonitorPage />)

    fireEvent.click(await screen.findByRole('button', {
      name: /Move to the kitchen/,
    }))

    fireEvent.click(await screen.findByRole('button', {
      name: /Execute simulation/,
    }))

    expect(await screen.findByRole('alert')).toHaveTextContent(
      /A robot assignment is no longer valid or available/,
    )

    expect(gripApi.executeTask).toHaveBeenCalledTimes(1)
    expect(gripApi.getTask).toHaveBeenCalledTimes(1)
  })

  it('shows an interruption message and does not retry automatically', async () => {
    gripApi.executeTask.mockRejectedValue(
      new ApiError('Execution interrupted', {
        code: 'EXECUTION_INTERRUPTED',
        status: 500,
      }),
    )

    render(<ExecutionMonitorPage />)

    fireEvent.click(await screen.findByRole('button', {
      name: /Move to the kitchen/,
    }))

    fireEvent.click(await screen.findByRole('button', {
      name: /Execute simulation/,
    }))

    expect(
      await screen.findByRole('alert'),
    ).toHaveTextContent(/Execution was interrupted/)

    expect(gripApi.executeTask).toHaveBeenCalledTimes(1)
    expect(gripApi.getTask).toHaveBeenCalledTimes(1)
  })

  it('does not allow an older detail response to replace a newer selection', async () => {
    const secondSummary = {
      ...taskSummary,
      task_id: 'task-2',
      user_instruction: 'Turn on the desk light',
    }

    let resolveFirst
    let resolveSecond

    gripApi.getTasks.mockResolvedValue({
      items: [taskSummary, secondSummary],
      total: 2,
    })

    gripApi.getTask
      .mockImplementationOnce(() => new Promise((resolve) => {
        resolveFirst = resolve
      }))
      .mockImplementationOnce(() => new Promise((resolve) => {
        resolveSecond = resolve
      }))

    render(<ExecutionMonitorPage />)

    const firstTask = await screen.findByRole('button', {
      name: /Move to the kitchen/,
    })
    const secondTask = screen.getByRole('button', {
      name: /Turn on the desk light/,
    })

    fireEvent.click(firstTask)
    fireEvent.click(secondTask)

    resolveSecond({
      ...taskDetail,
      task_id: 'task-2',
      user_instruction: 'Turn on the desk light',
    })

    expect(
      await screen.findByText('task-2'),
    ).toBeInTheDocument()

    resolveFirst(taskDetail)

    await waitFor(() => {
      expect(
        document.querySelector('.monitor-detail-heading h2'),
      ).toHaveTextContent('task-2')
    })

    expect(
      document.querySelector('.monitor-instruction p'),
    ).toHaveTextContent('Turn on the desk light')

    expect(screen.queryByText('Move to the kitchen', {
      selector: '.monitor-instruction p',
    })).not.toBeInTheDocument()
  })

  it('invalidates pending details when refresh removes the selected task', async () => {
    let resolveDetails

    gripApi.getTask.mockImplementationOnce(
      () => new Promise((resolve) => {
        resolveDetails = resolve
      }),
    )
    gripApi.getTasks
      .mockResolvedValueOnce({ items: [taskSummary], total: 1 })
      .mockResolvedValueOnce({ items: [], total: 0 })

    render(<ExecutionMonitorPage />)

    fireEvent.click(await screen.findByRole('button', {
      name: /Move to the kitchen/,
    }))

    fireEvent.click(screen.getByRole('button', { name: /Refresh tasks/ }))

    expect(await screen.findByText('Select a task')).toBeInTheDocument()

    resolveDetails(taskDetail)

    await waitFor(() => {
      expect(screen.getByText('Select a task')).toBeInTheDocument()
    })

    expect(
      document.querySelector('.monitor-detail-heading'),
    ).not.toBeInTheDocument()
  })

  it('shows a useful message when the task list cannot be loaded', async () => {
    gripApi.getTasks.mockRejectedValue(new Error('Offline'))

    render(<ExecutionMonitorPage />)

    expect(await screen.findByRole('alert')).toHaveTextContent(
      'Unable to load tasks from the GRIP API.',
    )
  })

  it('disables task selection and refresh while execution is pending', async () => {
    let resolveExecution

    gripApi.executeTask.mockImplementation(
      () => new Promise((resolve) => {
        resolveExecution = resolve
      }),
    )

    gripApi.getTasks.mockResolvedValue({
      items: [
        taskSummary,
        {
          ...taskSummary,
          task_id: 'task-2',
          user_instruction: 'Turn on the desk light',
        },
      ],
      total: 2,
    })

    render(<ExecutionMonitorPage />)

    fireEvent.click(await screen.findByRole('button', {
      name: /Move to the kitchen/,
    }))

    fireEvent.click(await screen.findByRole('button', {
      name: /Execute simulation/,
    }))

    await waitFor(() => {
      expect(gripApi.executeTask).toHaveBeenCalledWith('task-1')
    })

    expect(
      screen.getByRole('button', { name: /Turn on the desk light/ }),
    ).toBeDisabled()

    expect(
      screen.getByRole('button', { name: /Refresh tasks/ }),
    ).toBeDisabled()

    expect(
      screen.getByRole('button', { name: /Executing simulation/ }),
    ).toBeDisabled()

    resolveExecution({
      ...taskDetail,
      status: 'completed',
      actions: [
        { ...taskDetail.actions[0], status: 'completed' },
      ],
    })
  })
})
