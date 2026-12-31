
import { useEffect, useState } from 'react'
import { Bell, Workflow } from 'lucide-react'

import { gripApi } from './services/api.js'
import Sidebar from './components/layout/Sidebar.jsx'
import OverviewPage from './features/overview/OverviewPage.jsx'
import TaskPlannerPage from './features/task-planner/TaskPlannerPage.jsx'
import ExecutionMonitorPage from './features/execution-monitor/ExecutionMonitorPage.jsx'
import './App.css'

function ComingSoonPage({ page }) {
  return (
    <section className="coming-soon">
      <div className="coming-soon-icon">
        <Workflow size={30} />
      </div>
      <div className="eyebrow">GRIP PLATFORM MODULE</div>
      <h1>{page}</h1>
      <p>
        This module is part of the planned GRIP interface. Its implementation
        will follow the backend integration and safety requirements.
      </p>
      <span className="coming-soon-label">UNDER DEVELOPMENT</span>
    </section>
  )
}

function App() {
  const [activePage, setActivePage] = useState('Overview')
  const [refreshKey, setRefreshKey] = useState(0)

  const [dashboardData, setDashboardData] = useState({
    status: 'loading',
    system: null,
    capabilities: null,
    tasks: null,
    resourceErrors: [],
    error: null,
  })

  useEffect(() => {
    let cancelled = false

    async function loadDashboardData() {
      setDashboardData((current) => ({
        ...current,
        status: 'loading',
        error: null,
        resourceErrors: [],
      }))

      const results = await Promise.allSettled([
        gripApi.getHealth(),
        gripApi.getSystemInfo(),
        gripApi.getCapabilities(),
        gripApi.getTasks(),
      ])

      if (cancelled) {
        return
      }

      const [health, system, capabilities, tasks] = results

      const apiConnected =
        health.status === 'fulfilled' &&
        health.value.status === 'ok'

      const resourceErrors = [
        {
          name: 'System information',
          result: system,
        },
        {
          name: 'Capabilities',
          result: capabilities,
        },
        {
          name: 'Tasks',
          result: tasks,
        },
      ]
        .filter(({ result }) => result.status === 'rejected')
        .map(({ name }) => name)

      setDashboardData({
        status: apiConnected ? 'connected' : 'disconnected',

        system:
          system.status === 'fulfilled'
            ? system.value
            : null,

        capabilities:
          capabilities.status === 'fulfilled'
            ? capabilities.value
            : null,

        tasks:
          tasks.status === 'fulfilled'
            ? tasks.value
            : null,

        resourceErrors,

        error:
          apiConnected
            ? null
            : health.status === 'rejected'
              ? health.reason.message
              : 'The GRIP API health check returned an unexpected status.',
      })
    }

    loadDashboardData()

    return () => {
      cancelled = true
    }
  }, [refreshKey])

  function refreshDashboard() {
    setRefreshKey((current) => current + 1)
  }

  const environmentLabel = {
    loading: 'CONNECTING TO API',
    connected: 'API CONNECTED',
    disconnected: 'API DISCONNECTED',
  }[dashboardData.status]

  return (
    <div className="app-shell">
      <Sidebar
        activePage={activePage}
        onNavigate={setActivePage}
        apiStatus={dashboardData.status}
      />

      <main className="main-area">
        <header className="topbar">
          <div className="topbar-context">
            <span className="topbar-label">GRIP PLATFORM</span>
            <span className="topbar-separator">/</span>
            <span>{activePage}</span>
          </div>

          <div className="topbar-actions">
            <span className="environment-badge">
              <span />
              {environmentLabel}
            </span>

            <div className="topbar-divider" />

            <div
              className="notification-indicator"
              aria-label="Notifications"
            >
              <Bell size={18} />
              <span />
            </div>
          </div>
        </header>

        <div className="page-content">
          {activePage === 'Overview' ? (
            <OverviewPage
              data={dashboardData}
              onRefresh={refreshDashboard}
            />
          ) : activePage === 'Task Planner' ? (
            <TaskPlannerPage onTaskCreated={refreshDashboard} />
          ) : activePage === 'Execution Monitor' ? (
            <ExecutionMonitorPage />
          ) : (
            <ComingSoonPage page={activePage} />
          )}
        </div>
      </main>
    </div>
  )
}

export default App
