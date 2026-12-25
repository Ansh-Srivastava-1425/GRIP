import {
  AlertTriangle,
  ArrowUpRight,
  Clock3,
  ShieldCheck,
} from 'lucide-react'

import { activities, metrics, robots } from '../../data/demoData.js'
import StatusBadge from '../../components/ui/StatusBadge.jsx'
import MetricCard from './components/MetricCard.jsx'
import RobotCard from './components/RobotCard.jsx'
import ActivityItem from './components/ActivityItem.jsx'

function OverviewPage() {
  return (
    <>
      <section className="page-heading">
        <div>
          <div className="eyebrow">OPERATIONS / OVERVIEW</div>
          <h1>System Overview</h1>
          <p>Monitor your robotics platform and operational activity.</p>
        </div>
        <div className="snapshot-label">
          <Clock3 size={15} />
          Sample snapshot
        </div>
      </section>

      <section className="demo-notice">
        <div className="demo-notice-icon">
          <AlertTriangle size={18} />
        </div>
        <div>
          <strong>Simulation environment</strong>
          <p>
            These values are illustrative demo data. Live robot telemetry
            and backend connectivity are not configured yet.
          </p>
        </div>
      </section>

      <section className="metrics-grid" aria-label="Platform metrics">
        {metrics.map((metric) => (
          <MetricCard key={metric.label} metric={metric} />
        ))}
      </section>

      <section className="section-block">
        <div className="section-heading">
          <div>
            <h2>Robot Fleet</h2>
            <p>Illustrative robot availability and status</p>
          </div>
          <span className="section-count">03 ROBOTS</span>
        </div>

        <div className="robot-grid">
          {robots.map((robot) => (
            <RobotCard key={robot.name} robot={robot} />
          ))}
        </div>
      </section>

      <div className="bottom-grid">
        <section className="panel activity-panel">
          <div className="panel-heading">
            <div>
              <h2>Recent Activity</h2>
              <p>Sample execution event history</p>
            </div>
            <button className="text-action" type="button" disabled>
              View all <ArrowUpRight size={15} />
            </button>
          </div>

          <div className="activity-list">
            {activities.map((activity) => (
              <ActivityItem key={activity.time} activity={activity} />
            ))}
          </div>
        </section>

        <section className="panel safety-panel">
          <div className="panel-heading">
            <div>
              <h2>Safety & Recovery</h2>
              <p>Sample safety overview</p>
            </div>
            <ShieldCheck size={20} className="safety-heading-icon" />
          </div>

          <div className="safety-summary">
            <div className="safety-number">01</div>
            <div>
              <strong>Pending review</strong>
              <p>Interrupted action requires reconciliation.</p>
            </div>
          </div>

          <div className="safety-detail">
            <div className="safety-detail-icon">
              <AlertTriangle size={17} />
            </div>
            <div>
              <strong>Physical outcome unknown</strong>
              <p>
                Human review is required before any recovery action.
              </p>
            </div>
          </div>

          <div className="safety-footer">
            <span>Recovery policy</span>
            <StatusBadge status="Approval required" />
          </div>
        </section>
      </div>

      <footer className="page-footer">
        <span>GRIP · General Robotics Intelligence Platform</span>
        <span>Development dashboard · Not connected to live robots</span>
      </footer>
    </>
  )
}

export default OverviewPage
