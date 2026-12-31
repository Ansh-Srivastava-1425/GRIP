
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { beforeEach, describe, expect, it, vi } from 'vitest'

import { gripApi } from './services/api.js'
import App from './App.jsx'

vi.mock('./services/api.js', () => ({
  gripApi: {
    getHealth: vi.fn(),
    getSystemInfo: vi.fn(),
    getCapabilities: vi.fn(),
    getRobots: vi.fn(),
    getTasks: vi.fn(),
    getTask: vi.fn(),
    executeTask: vi.fn(),
    createTask: vi.fn(),
  },
}))

const mockDashboardData = {
  health: { status: 'ok' },
  system: {
    name: 'GRIP',
    version: '0.2.0',
    environment: 'development',
  },
  capabilities: {
    items: [{ name: 'move_to', targets: ['mobile_robot'] }],
    total: 1,
  },
  robots: {
    items: [],
    total: 0,
  },
  tasks: {
    items: [
      {
        task_id: 'task-1',
        user_instruction: 'Move to the kitchen',
        status: 'completed',
        action_count: 1,
      },
    ],
    total: 1,
  },
}

function mockSuccessfulApi() {
  gripApi.getHealth.mockResolvedValue(mockDashboardData.health)
  gripApi.getSystemInfo.mockResolvedValue(mockDashboardData.system)
  gripApi.getCapabilities.mockResolvedValue(mockDashboardData.capabilities)
  gripApi.getRobots.mockResolvedValue(mockDashboardData.robots)
  gripApi.getTasks.mockResolvedValue(mockDashboardData.tasks)
}

describe('GRIP dashboard', () => {
  beforeEach(() => {
    vi.clearAllMocks()
    mockSuccessfulApi()
  })

  it('shows the loading state while API requests are pending', () => {
    gripApi.getHealth.mockReturnValue(new Promise(() => {}))
    gripApi.getSystemInfo.mockReturnValue(new Promise(() => {}))
    gripApi.getCapabilities.mockReturnValue(new Promise(() => {}))
    gripApi.getRobots.mockReturnValue(new Promise(() => {}))
    gripApi.getTasks.mockReturnValue(new Promise(() => {}))

    render(<App />)

    expect(screen.getByText('CONNECTING TO API')).toBeInTheDocument()
    expect(
      screen.getByText('System information is currently unavailable.'),
    ).toBeInTheDocument()
  })

  it('renders live system, capability, and task data when connected', async () => {
    render(<App />)

    expect(await screen.findByText('API CONNECTED')).toBeInTheDocument()

    const systemPanel = screen.getByRole('heading', {
      name: 'System Information',
    }).closest('section')

    expect(systemPanel).toHaveTextContent('GRIP')
    expect(screen.getByText('0.2.0')).toBeInTheDocument()
    expect(screen.getByText('development')).toBeInTheDocument()

    expect(
      screen.getByRole('heading', { name: 'Registered Capabilities' }),
    ).toBeInTheDocument()

    expect(screen.getByText('move_to')).toBeInTheDocument()
    expect(screen.getByText('mobile_robot')).toBeInTheDocument()
    expect(screen.getByText('Move to the kitchen')).toBeInTheDocument()
    expect(screen.getByText('completed')).toBeInTheDocument()

    expect(
      screen.queryByText('Some dashboard data is unavailable'),
    ).not.toBeInTheDocument()
  })

  it('shows an API error when the health request fails', async () => {
    gripApi.getHealth.mockRejectedValue(new Error('API offline'))

    render(<App />)

    expect(
      await screen.findByText('API connection unavailable'),
    ).toBeInTheDocument()

    expect(screen.getByText('API offline')).toBeInTheDocument()
    expect(screen.getByText('API DISCONNECTED')).toBeInTheDocument()
  })

  it('keeps the API connected and warns when capabilities fail', async () => {
    gripApi.getCapabilities.mockRejectedValue(
      new Error('Capability service unavailable'),
    )

    render(<App />)

    expect(await screen.findByText('API CONNECTED')).toBeInTheDocument()

    expect(
      await screen.findByText('Some dashboard data is unavailable'),
    ).toBeInTheDocument()

    expect(
      screen.getByText(
        /Unable to load: Capabilities/,
      ),
    ).toBeInTheDocument()

    expect(
      screen.getByText('Capability information is currently unavailable.'),
    ).toBeInTheDocument()

    expect(
      screen.getByRole('heading', { name: 'System Information' })
        .closest('section'),
    ).toHaveTextContent('GRIP')
    expect(screen.getByText('Move to the kitchen')).toBeInTheDocument()

    expect(
      screen.queryByText('API connection unavailable'),
    ).not.toBeInTheDocument()
  })

  it('warns when system information fails but other resources remain available', async () => {
    gripApi.getSystemInfo.mockRejectedValue(
      new Error('System service unavailable'),
    )

    render(<App />)

    expect(
      await screen.findByText('Some dashboard data is unavailable'),
    ).toBeInTheDocument()

    expect(
      screen.getByText(/Unable to load: System information/),
    ).toBeInTheDocument()

    expect(screen.getByText('move_to')).toBeInTheDocument()
    expect(screen.getByText('Move to the kitchen')).toBeInTheDocument()
    expect(await screen.findByText('API CONNECTED')).toBeInTheDocument()
  })

  it('warns when task information fails but other resources remain available', async () => {
    gripApi.getTasks.mockRejectedValue(
      new Error('Task service unavailable'),
    )

    render(<App />)

    expect(
      await screen.findByText('Some dashboard data is unavailable'),
    ).toBeInTheDocument()

    expect(
      screen.getByText(/Unable to load: Tasks/),
    ).toBeInTheDocument()

    expect(screen.getByText('move_to')).toBeInTheDocument()

    expect(
      screen.getByText('Task information is currently unavailable.'),
    ).toBeInTheDocument()

    expect(await screen.findByText('API CONNECTED')).toBeInTheDocument()
  })

  it('refreshes all dashboard resources when requested', async () => {
    render(<App />)

    await waitFor(() => {
      expect(gripApi.getHealth).toHaveBeenCalledTimes(1)
      expect(gripApi.getSystemInfo).toHaveBeenCalledTimes(1)
      expect(gripApi.getCapabilities).toHaveBeenCalledTimes(1)
      expect(gripApi.getRobots).toHaveBeenCalledTimes(1)
      expect(gripApi.getTasks).toHaveBeenCalledTimes(1)
    })

    fireEvent.click(screen.getByRole('button', { name: /refresh data/i }))

    await waitFor(() => {
      expect(gripApi.getHealth).toHaveBeenCalledTimes(2)
      expect(gripApi.getSystemInfo).toHaveBeenCalledTimes(2)
      expect(gripApi.getCapabilities).toHaveBeenCalledTimes(2)
      expect(gripApi.getRobots).toHaveBeenCalledTimes(2)
      expect(gripApi.getTasks).toHaveBeenCalledTimes(2)
    })
  })

  it('opens Robot Fleet and displays the empty registry state', async () => {
    render(<App />)

    await screen.findByText('API CONNECTED')

    fireEvent.click(
      screen.getByRole('button', { name: 'Robot Fleet' }),
    )

    expect(
      screen.getByRole('heading', { name: 'Robot Fleet' }),
    ).toBeInTheDocument()

    expect(
      screen.getByText('No robots are currently registered with GRIP.'),
    ).toBeInTheDocument()
  })

  it('opens Robot Fleet and displays registered robot details', async () => {
    gripApi.getRobots.mockResolvedValue({
      items: [
        {
          robot_id: 'robot-002',
          name: 'Inspection Robot',
          manufacturer: 'GRIP Labs',
          model: 'Scout',
          description: 'Indoor inspection simulator.',
          status: 'available',
          capabilities: ['navigation', 'object_detection'],
        },
      ],
      total: 1,
    })

    render(<App />)
    await screen.findByText('API CONNECTED')

    fireEvent.click(screen.getByRole('button', { name: 'Robot Fleet' }))

    expect(
      await screen.findByRole('heading', { name: 'Inspection Robot' }),
    ).toBeInTheDocument()
    expect(screen.getByText('robot-002')).toBeInTheDocument()
    expect(screen.getByText('GRIP Labs')).toBeInTheDocument()
    expect(screen.getByText('Scout')).toBeInTheDocument()
    expect(screen.getByText('Indoor inspection simulator.')).toBeInTheDocument()
    expect(screen.getByText('available')).toBeInTheDocument()
    expect(screen.getByText('navigation')).toBeInTheDocument()
    expect(screen.getByText('object_detection')).toBeInTheDocument()
  })

  it('keeps the dashboard connected when robot inventory is unavailable', async () => {
    gripApi.getRobots.mockRejectedValue(
      new Error('Robot inventory service unavailable'),
    )

    render(<App />)
    await screen.findByText('API CONNECTED')

    fireEvent.click(screen.getByRole('button', { name: 'Robot Fleet' }))

    expect(
      screen.getByText('Robot inventory is currently unavailable.'),
    ).toBeInTheDocument()
    expect(screen.getByText('API CONNECTED')).toBeInTheDocument()
  })

  it('navigates to the Command Center placeholder', () => {
    render(<App />)

    fireEvent.click(
      screen.getByRole('button', { name: 'Command Center' }),
    )

    expect(
      screen.getByRole('heading', { name: 'Command Center' }),
    ).toBeInTheDocument()

    expect(screen.getByText('UNDER DEVELOPMENT')).toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: 'Command Center' }),
    ).toHaveAttribute('aria-current', 'page')
  })

  it('returns to the Overview page through navigation', () => {
    render(<App />)

    fireEvent.click(
      screen.getByRole('button', { name: 'Task Planner' }),
    )

    fireEvent.click(
      screen.getByRole('button', { name: 'Overview' }),
    )

    expect(
      screen.getByRole('heading', { name: 'System Overview' }),
    ).toBeInTheDocument()

    expect(
      screen.getByRole('button', { name: 'Overview' }),
    ).toHaveAttribute('aria-current', 'page')
  })
  it('opens the Execution Monitor and loads the selected task details', async () => {
    gripApi.getTasks.mockResolvedValue({
      items: [
        {
          ...mockDashboardData.tasks.items[0],
          status: 'validated',
          action_count: 1,
        },
      ],
      total: 1,
    })

    gripApi.getTask.mockResolvedValue({
      ...mockDashboardData.tasks.items[0],
      status: 'validated',
      actions: [
        {
          action_id: 'action-app-1',
          capability: 'navigation',
          target: 'kitchen',
          status: 'pending',
          failure_reason: null,
        },
      ],
      dependencies: [],
    })

    render(<App />)

    fireEvent.click(
      screen.getByRole('button', { name: 'Execution Monitor' }),
    )

    expect(
      await screen.findByRole('heading', { name: 'Execution Monitor' }),
    ).toBeInTheDocument()

    fireEvent.click(
      await screen.findByRole('button', { name: /Move to the kitchen/ }),
    )

    expect(await screen.findByText('USER INSTRUCTION')).toBeInTheDocument()
    expect(screen.getByText('action-app-1')).toBeInTheDocument()
    expect(gripApi.getTask).toHaveBeenCalledWith('task-1')
  })

  it('submits a task through the Task Planner application flow', async () => {
    gripApi.createTask.mockResolvedValue({
      task_id: 'task-app-123',
      user_instruction: 'Move to the kitchen.',
      status: 'validated',
      actions: [
        {
          action_id: 'action-app-1',
          capability: 'move_to',
          target: 'kitchen',
          status: 'pending',
          failure_reason: null,
        },
      ],
      dependencies: [],
    })

    render(<App />)

    await waitFor(() => {
      expect(gripApi.getHealth).toHaveBeenCalledTimes(1)
    })

    fireEvent.click(
      screen.getByRole('button', { name: 'Task Planner' }),
    )

    expect(
      screen.getByRole('heading', { name: 'Task Planner' }),
    ).toBeInTheDocument()

    fireEvent.change(screen.getByLabelText('TASK INSTRUCTION'), {
      target: { value: 'Move to the kitchen.' },
    })

    fireEvent.click(
      screen.getByRole('button', { name: /generate task plan/i }),
    )

    expect(
      await screen.findByRole('heading', { name: 'Generated task plan' }),
    ).toBeInTheDocument()

    expect(gripApi.createTask).toHaveBeenCalledWith('Move to the kitchen.')
    expect(screen.getByText('task-app-123')).toBeInTheDocument()

    await waitFor(() => {
      expect(gripApi.getHealth).toHaveBeenCalledTimes(2)
    })
  })
})
