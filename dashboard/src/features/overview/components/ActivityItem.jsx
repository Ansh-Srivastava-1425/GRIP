import {
  Activity,
  AlertTriangle,
  CheckCircle2,
} from 'lucide-react'

function ActivityItem({ activity }) {
  return (
    <div className="activity-item">
      <div className={`activity-marker marker-${activity.status}`}>
        {activity.status === 'success' ? (
          <CheckCircle2 size={15} />
        ) : activity.status === 'warning' ? (
          <AlertTriangle size={15} />
        ) : (
          <Activity size={15} />
        )}
      </div>
      <div className="activity-content">
        <strong>{activity.title}</strong>
        <p>{activity.description}</p>
      </div>
      <time>{activity.time}</time>
    </div>
  )
}

export default ActivityItem
