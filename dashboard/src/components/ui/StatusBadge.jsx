const STATUS_CLASSES = {
  pending: 'status-pending',
  validated: 'status-validated',
  executing: 'status-executing',
  completed: 'status-completed',
  failed: 'status-failed',
  blocked: 'status-blocked',
  interrupted: 'status-interrupted',
}

function StatusBadge({ status }) {
  const normalizedStatus =
    typeof status === 'string' ? status.toLowerCase() : ''

  const statusClass =
    STATUS_CLASSES[normalizedStatus] ?? 'status-unknown'

  const label =
    typeof status === 'string' && status.trim()
      ? status
      : 'Unknown'

  return (
    <span
      className={`status-badge ${statusClass}`}
      aria-label={`Task status: ${label}`}
    >
      <span className="status-dot" aria-hidden="true" />
      {label}
    </span>
  )
}

export default StatusBadge
