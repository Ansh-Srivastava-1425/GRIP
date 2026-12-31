import {
  ChevronDown,
  Cpu,
  Zap,
  LayoutDashboard,
  Command,
  Network,
  Activity,
  Bot,
  ShieldCheck,
} from 'lucide-react'

const navigation = [
  { label: 'Overview', icon: LayoutDashboard },
  { label: 'Command Center', icon: Command },
  { label: 'Task Planner', icon: Network },
  { label: 'Execution Monitor', icon: Activity },
  { label: 'Robot Fleet', icon: Bot },
  { label: 'Safety & Recovery', icon: ShieldCheck },
]

function Sidebar({ activePage, onNavigate, apiStatus = 'loading' }) {
  const statusLabels = {
    loading: 'Connecting',
    connected: 'Connected',
    disconnected: 'Disconnected',
  }

  const statusDescriptions = {
    loading: 'Checking GRIP HTTP API availability.',
    connected: 'HTTP API is responding. Robot connectivity is not verified.',
    disconnected: 'Unable to reach the GRIP HTTP API.',
  }
  return (
    <aside className="sidebar">
      <div className="brand">
        <div className="brand-mark">
          <Zap size={22} strokeWidth={2.4} />
        </div>
        <div className="brand-copy">
          <span className="brand-name">GRIP</span>
          <span className="brand-subtitle">ROBOTICS PLATFORM</span>
        </div>
      </div>

      <div className="workspace-selector">
        <div className="workspace-icon">
          <Cpu size={17} />
        </div>
        <div className="workspace-copy">
          <span>Workspace</span>
          <strong>Development</strong>
        </div>
        <ChevronDown size={15} />
      </div>

      <div className="sidebar-section-label">PLATFORM</div>

      <nav className="navigation" aria-label="Main navigation">
        {navigation.map(({ label, icon: Icon }) => (
          <button
            key={label}
            type="button"
            className={`nav-item ${activePage === label ? 'active' : ''}`}
            onClick={() => onNavigate(label)}
            aria-label={label}
            title={label}
            aria-current={activePage === label ? 'page' : undefined}
          >
            <Icon size={18} strokeWidth={1.8} aria-hidden="true" />
            <span>{label}</span>
          </button>
        ))}
      </nav>

      <div className="sidebar-bottom">
        <div className="sidebar-system">
          <div className="system-indicator">
            <span className={`system-dot api-status-dot api-status-${apiStatus}`} />
            <span>API status</span>
            <strong>{statusLabels[apiStatus]}</strong>
          </div>
          <p>{statusDescriptions[apiStatus]}</p>
        </div>

        <div className="sidebar-footer">
          <div className="user-avatar">AS</div>
          <div className="user-copy">
            <strong>Developer</strong>
            <span>Local environment</span>
          </div>
          <div className="user-menu">
            <ChevronDown size={16} />
          </div>
        </div>
      </div>
    </aside>
  )
}

export default Sidebar
