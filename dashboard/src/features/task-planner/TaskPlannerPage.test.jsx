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

function mockFetchSequence(responses) {
  const fetchMock = vi.fn()

  for (const { payload, ok = true, status = 200 } of responses) {
    fetchMock.mockResolvedValueOnce({
      ok,
      status,
      json: vi.fn().mockResolvedValue(payload),
    })
  }

  vi.stubGlobal('fetch', fetchMock)
  return fetchMock
}

const mockRobots = {
  items: [
    {
      robot_id: 'robot-move',
      name: 'Movement Robot',
      status: 'available',
      capabilities: ['move_to'],
    },
    {
      robot_id: 'robot-inspect',
      name: 'Inspection Robot',
      status: 'available',
      capabilities: ['inspect'],
    },
    {
      robot_id: 'robot-busy',
      name: 'Busy Robot',
      status: 'busy',
      capabilities: ['move_to', 'inspect'],
    },
    {
      robot_id: 'robot-incompatible',
      name: 'Incompatible Robot',
      status: 'available',
      capabilities: ['grasp'],
    },
  ],
  total: 4,
}

const mockAssignedTask = {
  ...mockTask,
  actions: mockTask.actions.map((action) => ({
    ...action,
    robot_id: action.action_id === 'action-1' ? 'robot-move' : 'robot-inspect',
  })),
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
      screen.getByText(
        /Assigning robots does not execute commands or interact with physical hardware/i,
      ),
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

  it('offers only available robots that support each action capability', async () => {
    mockFetchSequence([
      { payload: mockTask, status: 201 },
      { payload: mockRobots },
    ])

    render(<TaskPlannerPage />)

    fireEvent.change(screen.getByLabelText('TASK INSTRUCTION'), {
      target: { value: 'Move to the kitchen and inspect the table.' },
    })
    fireEvent.click(screen.getByRole('button', { name: /generate task plan/i }))

    const selects = await screen.findAllByLabelText('ASSIGNED ROBOT')

    expect(selects).toHaveLength(2)

    const moveOptions = Array.from(selects[0].options).map((option) => option.value)
    const inspectOptions = Array.from(selects[1].options).map((option) => option.value)

    expect(moveOptions).toContain('robot-move')
    expect(moveOptions).not.toContain('robot-busy')
    expect(moveOptions).not.toContain('robot-incompatible')

    expect(inspectOptions).toContain('robot-inspect')
    expect(inspectOptions).not.toContain('robot-busy')
    expect(inspectOptions).not.toContain('robot-incompatible')
  })

  it('keeps assignment submission disabled until every action has a robot', async () => {
    mockFetchSequence([
      { payload: mockTask, status: 201 },
      { payload: mockRobots },
    ])

    render(<TaskPlannerPage />)

    fireEvent.change(screen.getByLabelText('TASK INSTRUCTION'), {
      target: { value: 'Move to the kitchen and inspect the table.' },
    })
    fireEvent.click(screen.getByRole('button', { name: /generate task plan/i }))

    const selects = await screen.findAllByLabelText('ASSIGNED ROBOT')
    const assignButton = screen.getByRole('button', { name: /save robot assignments/i })

    expect(assignButton).toBeDisabled()

    fireEvent.change(selects[0], { target: { value: 'robot-move' } })
    expect(assignButton).toBeDisabled()

    fireEvent.change(selects[1], { target: { value: 'robot-inspect' } })
    expect(assignButton).toBeEnabled()
  })

  it('submits the complete explicit assignment batch and displays saved assignments', async () => {
    const fetchMock = mockFetchSequence([
      { payload: mockTask, status: 201 },
      { payload: mockRobots },
      { payload: mockAssignedTask },
    ])
    const onTaskCreated = vi.fn()

    render(<TaskPlannerPage onTaskCreated={onTaskCreated} />)

    fireEvent.change(screen.getByLabelText('TASK INSTRUCTION'), {
      target: { value: 'Move to the kitchen and inspect the table.' },
    })
    fireEvent.click(screen.getByRole('button', { name: /generate task plan/i }))

    const selects = await screen.findAllByLabelText('ASSIGNED ROBOT')
    fireEvent.change(selects[0], { target: { value: 'robot-move' } })
    fireEvent.change(selects[1], { target: { value: 'robot-inspect' } })

    fireEvent.click(screen.getByRole('button', { name: /save robot assignments/i }))

    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledTimes(3)
    })

    expect(fetchMock).toHaveBeenLastCalledWith(
      '/api/v1/tasks/task-123/assignments',
      expect.objectContaining({
        method: 'POST',
        body: JSON.stringify({
          assignments: [
            { action_id: 'action-1', robot_id: 'robot-move' },
            { action_id: 'action-2', robot_id: 'robot-inspect' },
          ],
        }),
      }),
    )

    await waitFor(() => {
      expect(onTaskCreated).toHaveBeenCalledTimes(2)
    })

    await waitFor(() => {
      expect(selects[0]).toHaveValue('robot-move')
      expect(selects[1]).toHaveValue('robot-inspect')
    })

  })

  it('shows a clear message when the robot registry cannot be loaded', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce({
        ok: true,
        status: 201,
        json: vi.fn().mockResolvedValue(mockTask),
      })
      .mockRejectedValueOnce(new Error('Registry unavailable'))

    vi.stubGlobal('fetch', fetchMock)

    render(<TaskPlannerPage />)

    fireEvent.change(screen.getByLabelText('TASK INSTRUCTION'), {
      target: { value: 'Move to the kitchen and inspect the table.' },
    })
    fireEvent.click(screen.getByRole('button', { name: /generate task plan/i }))

    expect(
      await screen.findByText(
        'The task was created, but the robot registry could not be loaded. Refresh and try again.',
      ),
    ).toBeInTheDocument()

    expect(screen.getAllByLabelText('ASSIGNED ROBOT')).toHaveLength(2)
    expect(screen.getByRole('button', { name: /save robot assignments/i })).toBeDisabled()
  })

  it('shows the backend rejection when the assignment batch is refused', async () => {
    mockFetchSequence([
      { payload: mockTask, status: 201 },
      { payload: mockRobots },
      {
        payload: {
          error: {
            code: 'ROBOT_ASSIGNMENT_REJECTED',
            message: 'Robot robot-move is no longer available.',
          },
        },
        ok: false,
        status: 409,
      },
    ])

    render(<TaskPlannerPage />)

    fireEvent.change(screen.getByLabelText('TASK INSTRUCTION'), {
      target: { value: 'Move to the kitchen and inspect the table.' },
    })
    fireEvent.click(screen.getByRole('button', { name: /generate task plan/i }))

    const selects = await screen.findAllByLabelText('ASSIGNED ROBOT')
    fireEvent.change(selects[0], { target: { value: 'robot-move' } })
    fireEvent.change(selects[1], { target: { value: 'robot-inspect' } })
    fireEvent.click(screen.getByRole('button', { name: /save robot assignments/i }))

    expect(
      await screen.findByText(
        /Robot assignment rejected: Robot robot-move is no longer available/i,
      ),
    ).toBeInTheDocument()
  })

})
