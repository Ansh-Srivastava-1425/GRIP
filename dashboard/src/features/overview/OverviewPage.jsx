
import {
  Activity,
  AlertTriangle,
  CheckCircle2,
  Clock3,
  Cpu,
  RefreshCw,
  Workflow,
  XCircle,
} from 'lucide-react'

import StatusBadge from '../../components/ui/StatusBadge.jsx'
import MetricCard from './components/MetricCard.jsx'

const ACTIVE_STATUSES = new Set([
  'pending',
  'validated',
  'executing',
  'blocked',
  'interrupted',
])

function EmptyState({ message }) {
  return <div className="overview-empty-state">{message}</div>
}

function OverviewPage({ data, onRefresh }) {
  const capabilities = data.capabilities?.items ?? []
  const tasks = data.tasks?.items ?? []

  const totalTasks = data.tasks?.total ?? 0
  const activeTasks = tasks.filter((task) =>
    ACTIVE_STATUSES.has(task.status),
  ).length
  const completedTasks = tasks.filter(
    (task) => task.status === 'completed',
  ).length
  const failedTasks = tasks.filter(
    (task) => task.status === 'failed',
  ).length

  const metrics = [
    {
      label: 'Registered Capabilities',
      value: data.capabilities?.total ?? '—',
      detail: 'Available task capabilities',
      icon: Cpu,
      color: 'cyan',
    },
    {
      label: 'Total Tasks',
      value: data.tasks?.total ?? '—',
      detail: 'Registered task plans',
      icon: Workflow,
      color: 'blue',
    },
    {
      label: 'Unfinished Tasks',
      value: data.tasks ? activeTasks : '—',
      detail: 'Unfinished task plans',
      icon: Activity,
      color: 'amber',
    },
    {
      label: 'Completed Tasks',
      value: data.tasks ? completedTasks : '—',
      detail: 'Successfully completed plans',
      icon: CheckCircle2,
      color: 'green',
    },
  ]

  const resourceErrors = data.resourceErrors ?? []

  return (
    <>
      <section className="page-heading">
        <div>
          <div className="eyebrow">PLATFORM / OVERVIEW</div>
          <h1>System Overview</h1>
          <p>Live application status and registered platform resources.</p>
        </div>

        <button
          className="overview-refresh"
          type="button"
          onClick={onRefresh}
          disabled={data.status === 'loading'}
        >
          <RefreshCw
            size={14}
            className={data.status === 'loading' ? 'refresh-spinning' : ''}
          />
          Refresh data
        </button>
      </section>

      {data.status === 'disconnected' && (
        <section className="overview-error" role="alert">
          <XCircle size={18} />
          <div>
            <strong>API connection unavailable</strong>
            <p>
              {data.error ??
                'Unable to retrieve API health information.'}
            </p>
          </div>
        </section>
      )}

      {resourceErrors.length > 0 && (
        <section className="overview-warning" role="alert">
          <AlertTriangle size={18} />
          <div>
            <strong>Some dashboard data is unavailable</strong>
            <p>
              Unable to load: {resourceErrors.join(', ')}.
              Other available information is still displayed.
            </p>
          </div>
        </section>
      )}

      <section className="metrics-grid" aria-label="Platform metrics">
        {metrics.map((metric) => (
          <MetricCard key={metric.label} metric={metric} />
        ))}
      </section>

      <section className="panel overview-system-panel">
        <div className="panel-heading">
          <div>
            <h2>System Information</h2>
            <p>Application configuration reported by the GRIP API</p>
          </div>
          <span className={`overview-api-indicator api-status-${data.status}`}>
            {data.status}
          </span>
        </div>

        {data.system ? (
          <div className="system-info-grid">
            <div>
              <span>Application</span>
              <strong>{data.system.name}</strong>
            </div>
            <div>
              <span>Version</span>
              <strong>{data.system.version}</strong>
            </div>
            <div>
              <span>Environment</span>
              <strong>{data.system.environment}</strong>
            </div>
          </div>
        ) : (
          <EmptyState message="System information is currently unavailable." />
        )}
      </section>

      <section className="section-block overview-section">
        <div className="section-heading">
          <div>
            <h2>Registered Capabilities</h2>
            <p>Operations and targets currently registered with GRIP</p>
          </div>
          <span className="section-count">
            {data.capabilities
              ? `${data.capabilities.total} CAPABILITIES`
              : 'UNAVAILABLE'}
          </span>
        </div>

        {capabilities.length > 0 ? (
          <div className="capability-grid">
            {capabilities.map((capability) => (
              <article className="capability-card" key={capability.name}>
                <div className="capability-card-icon">
                  <Cpu size={18} />
                </div>
                <h3>{capability.name}</h3>
                <p>Supported targets</p>
                <div className="capability-targets">
                  {capability.targets.map((target) => (
                    <span key={target}>{target}</span>
                  ))}
                </div>
              </article>
            ))}
          </div>
        ) : (
          <EmptyState
            message={
              data.capabilities
                ? 'No capabilities are currently registered.'
                : 'Capability information is currently unavailable.'
            }
          />
        )}
      </section>

      <section className="panel overview-tasks-panel">
        <div className="panel-heading">
          <div>
            <h2>Registered Tasks</h2>
            <p>Task plans registered with the application</p>
          </div>
          <span className="section-count">
            {data.tasks ? `${totalTasks} TASKS` : 'UNAVAILABLE'}
          </span>
        </div>

        {tasks.length > 0 ? (
          <div className="overview-task-list">
            {tasks.slice(0, 6).map((task) => (
              <article className="overview-task-item" key={task.task_id}>
                <div className="overview-task-icon">
                  <Workflow size={17} />
                </div>
                <div className="overview-task-content">
                  <strong>{task.user_instruction}</strong>
                  <span>
                    {task.action_count} actions · ID: {task.task_id}
                  </span>
                </div>
                <StatusBadge status={task.status} />
              </article>
            ))}
          </div>
        ) : (
          <EmptyState
            message={
              data.tasks
                ? 'No task plans have been registered yet.'
                : 'Task information is currently unavailable.'
            }
          />
        )}

        {data.tasks && failedTasks > 0 && (
          <div className="overview-task-summary">
            <XCircle size={15} />
            {failedTasks} failed {failedTasks === 1 ? 'task' : 'tasks'}
          </div>
        )}
      </section>

      <footer className="page-footer">
        <span>GRIP · General Robotics Intelligence Platform</span>
        <span>
          <Clock3 size={12} />
          API data · Robot telemetry not currently exposed
        </span>
      </footer>
    </>
  )
}

export default OverviewPage
