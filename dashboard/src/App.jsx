import { useState } from 'react'
import { Bell, Workflow } from 'lucide-react'

import Sidebar from './components/layout/Sidebar.jsx'
import OverviewPage from './features/overview/OverviewPage.jsx'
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

  return (
    <div className="app-shell">
      <Sidebar activePage={activePage} onNavigate={setActivePage} />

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
              DEMO ENVIRONMENT
            </span>
            <div className="topbar-divider" />
            <div className="notification-indicator" aria-label="Notifications">
              <Bell size={18} />
              <span />
            </div>
          </div>
        </header>

        <div className="page-content">
          {activePage === 'Overview' ? (
            <OverviewPage />
          ) : (
            <ComingSoonPage page={activePage} />
          )}
        </div>
      </main>
    </div>
  )
}

export default App
