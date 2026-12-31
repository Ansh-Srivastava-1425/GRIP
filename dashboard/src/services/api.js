const API_BASE_URL = (
  import.meta.env.VITE_API_BASE_URL ?? '/api/v1'
).replace(/\/+$/, '')

export class ApiError extends Error {
  constructor(message, { code = 'API_ERROR', status = null } = {}) {
    super(message)
    this.name = 'ApiError'
    this.code = code
    this.status = status
  }
}

async function request(endpoint, options = {}) {
  let response

  const headers = {
    Accept: 'application/json',
    ...(options.body !== undefined
      ? { 'Content-Type': 'application/json' }
      : {}),
  }

  try {
    response = await fetch(`${API_BASE_URL}${endpoint}`, {
      headers,
      ...options,
    })
  } catch {
    throw new ApiError('Unable to connect to the GRIP API.', {
      code: 'NETWORK_ERROR',
    })
  }

  let payload

  try {
    payload = await response.json()
  } catch {
    throw new ApiError('The GRIP API returned an invalid response.', {
      code: 'INVALID_RESPONSE',
      status: response.status,
    })
  }

  if (!response.ok) {
    throw new ApiError(
      payload?.error?.message ?? 'The API request could not be completed.',
      {
        code: payload?.error?.code ?? 'HTTP_ERROR',
        status: response.status,
      },
    )
  }

  return payload
}

export const gripApi = {
  getHealth: () => request('/health'),

  getSystemInfo: () => request('/system'),

  getCapabilities: () => request('/capabilities'),

  getRobots: () => request('/robots'),

  getTasks: () => request('/tasks'),

  getTask: (taskId) => {
    if (typeof taskId !== 'string' || taskId.trim() === '') {
      throw new TypeError('A valid task ID is required.')
    }

    return request(`/tasks/${encodeURIComponent(taskId)}`)
  },

  assignTaskRobots: (taskId, assignments) => {
    if (typeof taskId !== 'string' || taskId.trim() === '') {
      throw new TypeError('A valid task ID is required.')
    }

    if (!Array.isArray(assignments) || assignments.length === 0) {
      throw new TypeError('At least one robot assignment is required.')
    }

    return request(
      `/tasks/${encodeURIComponent(taskId)}/assignments`,
      {
        method: 'POST',
        body: JSON.stringify({ assignments }),
      },
    )
  },

  executeTask: (taskId) => {
    if (typeof taskId !== 'string' || taskId.trim() === '') {
      throw new TypeError('A valid task ID is required.')
    }

    return request(
      `/tasks/${encodeURIComponent(taskId)}/execute`,
      { method: 'POST' },
    )
  },

  createTask: (instruction) => {
    if (typeof instruction !== 'string' || instruction.trim() === '') {
      throw new TypeError('A valid task instruction is required.')
    }

    return request('/tasks', {
      method: 'POST',
      body: JSON.stringify({
        instruction: instruction.trim(),
      }),
    })
  },
}
