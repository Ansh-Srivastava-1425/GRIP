import StatusBadge from '../../../components/ui/StatusBadge.jsx'

function RobotCard({ robot }) {
  const Icon = robot.icon

  return (
    <article className="robot-card">
      <div className="robot-card-top">
        <div className="robot-identity">
          <div className="robot-icon">
            <Icon size={20} />
          </div>
          <div>
            <h3>{robot.name}</h3>
            <p>{robot.type}</p>
          </div>
        </div>
        <StatusBadge status={robot.status} />
      </div>

      <div className="robot-divider" />

      <div className="robot-detail">
        <span>Location</span>
        <strong>{robot.location}</strong>
      </div>
      <div className="robot-detail">
        <span>Battery</span>
        <strong>{robot.battery}</strong>
      </div>
      <div className="robot-detail">
        <span>Current task</span>
        <strong>{robot.task}</strong>
      </div>
    </article>
  )
}

export default RobotCard
