import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, describe, expect, it, vi } from 'vitest'

import TaskPlannerPage from './TaskPlannerPage.jsx'

afterEach(() => {
  vi.unstubAllGlobals()
  vi.clearAllMocks()
})

const mockTask = {
  task_id: 'task-123',
  user_instruction: 'Move to the kitchen and inspect the table.',
  status: 'validated',
  actions: [
    {
      action_id: 'action-1',
      capability: 'move_to',
      target: 'kitchen',
      status: 'pending',
      failure_reason: null,
    },
    {
      action_id: 'action-2',
      capability: 'inspect',
      target: 'table',
      status: 'pending',
      failure_reason: null,
    },
  ],
  dependencies: [
    {
      prerequisite_action_id: 'action-1',
      dependent_action_id: 'action-2',
    },
  ],
}

function mockFetch(payload, { ok = true, status = 201 } = {}) {
  const fetchMock = vi.fn().mockResolvedValue({
    ok,
    status,
    json: vi.fn().mockResolvedValue(payload),
  })

  vi.stubGlobal('fetch', fetchMock)

  return fetchMock
}

describe('TaskPlannerPage', () => {
  it('renders the planning form and safety boundary', () => {
    render(<TaskPlannerPage />)

    expect(
      screen.getByRole('heading', { name: 'Task Planner' }),
    ).toBeInTheDocument()

    expect(
      screen.getByLabelText('TASK INSTRUCTION'),
    ).toBeInTheDocument()

    expect(screen.getByText('NO EXECUTION')).toBeInTheDocument()

    expect(
      screen.getByText('Your task plan will appear here'),
    ).toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: /generate task plan/i }),
    ).toBeDisabled()
  })

  it('submits a trimmed instruction and renders the validated task plan', async () => {
    const fetchMock = mockFetch(mockTask)
    const onTaskCreated = vi.fn()

    render(<TaskPlannerPage onTaskCreated={onTaskCreated} />)

    fireEvent.change(screen.getByLabelText('TASK INSTRUCTION'), {
      target: {
        value: '  Move to the kitchen and inspect the table.  ',
      },
    })

    fireEvent.click(
      screen.getByRole('button', { name: /generate task plan/i }),
    )

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledWith(
        '/api/v1/tasks',
        expect.objectContaining({
          method: 'POST',
          body: JSON.stringify({
            instruction: 'Move to the kitchen and inspect the table.',
          }),
        }),
      )
    })

    expect(
      await screen.findByRole('heading', { name: 'Generated task plan' }),
    ).toBeInTheDocument()

    expect(screen.getByText('task-123')).toBeInTheDocument()
    expect(screen.getByText('move_to')).toBeInTheDocument()
    expect(screen.getByText('inspect')).toBeInTheDocument()
    expect(screen.getByText('kitchen')).toBeInTheDocument()
    expect(screen.getByText('table')).toBeInTheDocument()
    expect(screen.getAllByText('action-1')).toHaveLength(2)
    expect(screen.getAllByText('action-2')).toHaveLength(2)

    expect(onTaskCreated).toHaveBeenCalledTimes(1)

    expect(
      screen.getByText(/No robot commands have been executed/i),
    ).toBeInTheDocument()
  })

  it('rejects an empty instruction without calling the API', async () => {
    const fetchMock = mockFetch(mockTask)

    render(<TaskPlannerPage />)

    const input = screen.getByLabelText('TASK INSTRUCTION')

    fireEvent.change(input, {
      target: { value: '   ' },
    })

    expect(
      screen.getByRole('button', { name: /generate task plan/i }),
    ).toBeDisabled()

    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('shows a safe validation message when the backend rejects a plan', async () => {
    mockFetch(
      {
        error: {
          code: 'TASK_VALIDATION_FAILED',
          message: 'Task validation failed.',
          issues: [
            {
              code: 'UNKNOWN_CAPABILITY',
              action_id: 'action-1',
            },
          ],
        },
      },
      { ok: false, status: 422 },
    )

    render(<TaskPlannerPage />)

    fireEvent.change(screen.getByLabelText('TASK INSTRUCTION'), {
      target: { value: 'Perform an unsupported task.' },
    })

    fireEvent.click(
      screen.getByRole('button', { name: /generate task plan/i }),
    )

    expect(
      await screen.findByText(
        'GRIP could not validate this task plan. Refine the instruction and try again.',
      ),
    ).toBeInTheDocument()
  })

  it('shows a connection error when the API is unavailable', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockRejectedValue(new Error('Connection refused')),
    )

    render(<TaskPlannerPage />)

    fireEvent.change(screen.getByLabelText('TASK INSTRUCTION'), {
      target: { value: 'Move to the kitchen.' },
    })

    fireEvent.click(
      screen.getByRole('button', { name: /generate task plan/i }),
    )

    expect(
      await screen.findByText(
        'Unable to connect to the GRIP API. Check that the backend is running.',
      ),
    ).toBeInTheDocument()
  })

  it('does not refresh the dashboard when planning fails', async () => {
    const onTaskCreated = vi.fn()

    vi.stubGlobal(
      'fetch',
      vi.fn().mockRejectedValue(new Error('Connection refused')),
    )

    render(<TaskPlannerPage onTaskCreated={onTaskCreated} />)

    fireEvent.change(screen.getByLabelText('TASK INSTRUCTION'), {
      target: { value: 'Move to the kitchen.' },
    })

    fireEvent.click(
      screen.getByRole('button', { name: /generate task plan/i }),
    )

    await screen.findByRole('alert')

    expect(onTaskCreated).not.toHaveBeenCalled()
  })
})
