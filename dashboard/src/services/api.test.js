import { afterEach, describe, expect, it, vi } from 'vitest'

import { ApiError, gripApi } from './api.js'

afterEach(() => {
  vi.unstubAllGlobals()
})

function mockResponse(payload, { ok = true, status = 200 } = {}) {
  return {
    ok,
    status,
    json: vi.fn().mockResolvedValue(payload),
  }
}

describe('GRIP API client', () => {
  it('retrieves API health information', async () => {
    const response = mockResponse({ status: 'ok' })
    const fetchMock = vi.fn().mockResolvedValue(response)

    vi.stubGlobal('fetch', fetchMock)

    await expect(gripApi.getHealth()).resolves.toEqual({
      status: 'ok',
    })

    expect(fetchMock).toHaveBeenCalledWith('/api/v1/health', {
      headers: { Accept: 'application/json' },
    })
  })

  it('retrieves system information', async () => {
    const response = mockResponse({
      name: 'GRIP',
      version: '0.2.0',
      environment: 'development',
    })

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response))

    await expect(gripApi.getSystemInfo()).resolves.toEqual({
      name: 'GRIP',
      version: '0.2.0',
      environment: 'development',
    })
  })

  it('retrieves the registered robot collection', async () => {
    const robots = {
      items: [
        {
          robot_id: 'robot-001',
          name: 'Mobile Robot',
          manufacturer: null,
          model: null,
          description: null,
          status: 'available',
          capabilities: ['navigation'],
        },
      ],
      total: 1,
    }

    const fetchMock = vi.fn().mockResolvedValue(mockResponse(robots))
    vi.stubGlobal('fetch', fetchMock)

    await expect(gripApi.getRobots()).resolves.toEqual(robots)

    expect(fetchMock).toHaveBeenCalledWith('/api/v1/robots', {
      headers: { Accept: 'application/json' },
    })
  })

  it('retrieves capabilities and task collections', async () => {
    const fetchMock = vi.fn()
      .mockResolvedValueOnce(mockResponse({ items: [], total: 0 }))
      .mockResolvedValueOnce(mockResponse({ items: [], total: 0 }))

    vi.stubGlobal('fetch', fetchMock)

    await expect(gripApi.getCapabilities()).resolves.toEqual({
      items: [],
      total: 0,
    })

    await expect(gripApi.getTasks()).resolves.toEqual({
      items: [],
      total: 0,
    })

    expect(fetchMock.mock.calls.map(([url]) => url)).toEqual([
      '/api/v1/capabilities',
      '/api/v1/tasks',
    ])
  })

  it('retrieves an individual task using an encoded task ID', async () => {
    const task = {
      task_id: 'task/123',
      user_instruction: 'Move the object',
      status: 'validated',
      actions: [],
      dependencies: [],
    }

    const fetchMock = vi.fn().mockResolvedValue(mockResponse(task))
    vi.stubGlobal('fetch', fetchMock)

    await expect(gripApi.getTask('task/123')).resolves.toEqual(task)

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/v1/tasks/task%2F123',
      { headers: { Accept: 'application/json' } },
    )
  })

  it('submits explicit robot assignments using an encoded task ID', async () => {
    const task = {
      task_id: 'task/123',
      status: 'validated',
      actions: [
        {
          action_id: 'action-1',
          robot_id: 'robot-001',
          result_message: null,
        },
      ],
      dependencies: [],
    }

    const assignments = [
      { action_id: 'action-1', robot_id: 'robot-001' },
    ]
    const fetchMock = vi.fn().mockResolvedValue(mockResponse(task))
    vi.stubGlobal('fetch', fetchMock)

    await expect(
      gripApi.assignTaskRobots('task/123', assignments),
    ).resolves.toEqual(task)

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/v1/tasks/task%2F123/assignments',
      {
        headers: {
          Accept: 'application/json',
          'Content-Type': 'application/json',
        },
        method: 'POST',
        body: JSON.stringify({ assignments }),
      },
    )
  })

  it('rejects invalid robot assignment requests before making a request', () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)

    expect(() => gripApi.assignTaskRobots('  ', [
      { action_id: 'action-1', robot_id: 'robot-001' },
    ])).toThrow(TypeError)

    expect(() => gripApi.assignTaskRobots('task-1', [])).toThrow(TypeError)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('executes a task using an encoded ID and POST request', async () => {
    const task = {
      task_id: 'task/123',
      user_instruction: 'Move the object',
      status: 'completed',
      actions: [],
      dependencies: [],
    }

    const fetchMock = vi.fn().mockResolvedValue(mockResponse(task))
    vi.stubGlobal('fetch', fetchMock)

    await expect(gripApi.executeTask('task/123')).resolves.toEqual(task)

    expect(fetchMock).toHaveBeenCalledWith(
      '/api/v1/tasks/task%2F123/execute',
      {
        headers: { Accept: 'application/json' },
        method: 'POST',
      },
    )
  })

  it('rejects an empty execution task ID before making a request', () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)

    expect(() => gripApi.executeTask('  ')).toThrow(TypeError)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('rejects an empty task ID before making a request', () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)

    expect(() => gripApi.getTask('  ')).toThrow(TypeError)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('converts network failures into ApiError', async () => {
    vi.stubGlobal(
      'fetch',
      vi.fn().mockRejectedValue(new Error('Connection refused')),
    )

    await expect(gripApi.getHealth()).rejects.toMatchObject({
      name: 'ApiError',
      code: 'NETWORK_ERROR',
      status: null,
      message: 'Unable to connect to the GRIP API.',
    })
  })

  it('parses standardized API error responses', async () => {
    const response = mockResponse(
      {
        error: {
          code: 'RESOURCE_NOT_FOUND',
          message: 'The requested resource was not found.',
        },
      },
      { ok: false, status: 404 },
    )

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response))

    await expect(gripApi.getTask('missing-task')).rejects.toMatchObject({
      name: 'ApiError',
      code: 'RESOURCE_NOT_FOUND',
      status: 404,
      message: 'The requested resource was not found.',
    })
  })

  it('handles invalid JSON responses', async () => {
    const response = {
      ok: true,
      status: 200,
      json: vi.fn().mockRejectedValue(new SyntaxError('Invalid JSON')),
    }

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response))

    await expect(gripApi.getHealth()).rejects.toBeInstanceOf(ApiError)

    await expect(gripApi.getHealth()).rejects.toMatchObject({
      code: 'INVALID_RESPONSE',
      status: 200,
    })
  })
  it('creates a task using a trimmed instruction and POST request', async () => {
    const task = {
      task_id: 'task-api-123',
      user_instruction: 'Move to the kitchen.',
      status: 'validated',
      actions: [],
      dependencies: [],
    }

    const fetchMock = vi.fn().mockResolvedValue(
      mockResponse(task, { status: 201 }),
    )
    vi.stubGlobal('fetch', fetchMock)

    await expect(
      gripApi.createTask('  Move to the kitchen.  '),
    ).resolves.toEqual(task)

    expect(fetchMock).toHaveBeenCalledWith('/api/v1/tasks', {
      headers: {
        Accept: 'application/json',
        'Content-Type': 'application/json',
      },
      method: 'POST',
      body: JSON.stringify({ instruction: 'Move to the kitchen.' }),
    })
  })

  it('rejects an empty task instruction before making a request', () => {
    const fetchMock = vi.fn()
    vi.stubGlobal('fetch', fetchMock)

    expect(() => gripApi.createTask('   ')).toThrow(TypeError)
    expect(fetchMock).not.toHaveBeenCalled()
  })

  it('parses task validation errors from the planning endpoint', async () => {
    const response = mockResponse(
      {
        error: {
          code: 'TASK_VALIDATION_FAILED',
          message: 'Task validation failed.',
          issues: [],
        },
      },
      { ok: false, status: 422 },
    )

    vi.stubGlobal('fetch', vi.fn().mockResolvedValue(response))

    await expect(
      gripApi.createTask('Perform an unsupported task.'),
    ).rejects.toMatchObject({
      name: 'ApiError',
      code: 'TASK_VALIDATION_FAILED',
      status: 422,
      message: 'Task validation failed.',
    })
  })
})
