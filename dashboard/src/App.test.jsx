import { fireEvent, render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'

import App from './App.jsx'

describe('GRIP dashboard', () => {
  it('renders the system overview and its main sections', () => {
    render(<App />)

    expect(
      screen.getByRole('heading', { name: 'System Overview' }),
    ).toBeInTheDocument()

    expect(
      screen.getByRole('heading', { name: 'Robot Fleet' }),
    ).toBeInTheDocument()

    expect(
      screen.getByRole('heading', { name: 'Recent Activity' }),
    ).toBeInTheDocument()

    expect(
      screen.getByRole('heading', { name: 'Safety & Recovery' }),
    ).toBeInTheDocument()
  })

  it('clearly identifies dashboard values as demonstration data', () => {
    render(<App />)

    expect(screen.getByText('DEMO ENVIRONMENT')).toBeInTheDocument()
    expect(screen.getByText('Simulation environment')).toBeInTheDocument()

    expect(
      screen.getByText(/illustrative demo data/i),
    ).toBeInTheDocument()

    expect(
      screen.getByText(/backend connectivity are not configured yet/i),
    ).toBeInTheDocument()
  })

  it('navigates to the Command Center placeholder', () => {
    render(<App />)

    fireEvent.click(
      screen.getByRole('button', { name: 'Command Center' }),
    )

    expect(
      screen.getByRole('heading', { name: 'Command Center' }),
    ).toBeInTheDocument()

    expect(
      screen.getByText('UNDER DEVELOPMENT'),
    ).toBeInTheDocument()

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
})
