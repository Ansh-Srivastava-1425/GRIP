import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import StatusBadge from './StatusBadge.jsx'

describe('StatusBadge', () => {
  it.each([
    ['pending', 'status-pending'],
    ['validated', 'status-validated'],
    ['executing', 'status-executing'],
    ['completed', 'status-completed'],
    ['failed', 'status-failed'],
    ['blocked', 'status-blocked'],
    ['interrupted', 'status-interrupted'],
  ])('renders %s with the correct status class', (status, className) => {
    render(<StatusBadge status={status} />)

    const badge = screen.getByLabelText(`Task status: ${status}`)

    expect(badge).toHaveClass('status-badge', className)
    expect(badge).toHaveTextContent(status)
  })

  it('normalizes status values for class selection', () => {
    render(<StatusBadge status="COMPLETED" />)

    expect(screen.getByLabelText('Task status: COMPLETED')).toHaveClass(
      'status-completed',
    )
  })

  it('uses the unknown class for unsupported statuses', () => {
    render(<StatusBadge status="unknown-state" />)

    expect(
      screen.getByLabelText('Task status: unknown-state'),
    ).toHaveClass('status-unknown')
  })

  it('handles a missing status safely', () => {
    render(<StatusBadge />)

    expect(screen.getByLabelText('Task status: Unknown')).toHaveTextContent(
      'Unknown',
    )
    expect(screen.getByLabelText('Task status: Unknown')).toHaveClass(
      'status-unknown',
    )
  })

  it('handles a non-string status safely', () => {
    render(<StatusBadge status={null} />)

    expect(screen.getByLabelText('Task status: Unknown')).toHaveClass(
      'status-unknown',
    )
  })
})
