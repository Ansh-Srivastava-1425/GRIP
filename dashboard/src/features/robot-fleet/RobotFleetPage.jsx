import { Bot, Cpu } from 'lucide-react'

function RobotStatus({ status }) {
  return (
    <span className={`status-badge status-${status}`}>
      <span className="status-dot" />
      {status}
    </span>
  )
}

function RobotFleetPage({ data }) {
  const robots = data.robots?.items ?? []

  return (
    <>
      <section className="page-heading">
        <div>
          <div className="eyebrow">PLATFORM / ROBOT INTEGRATION</div>
          <h1>Robot Fleet</h1>
          <p>Registered robot descriptors, software status, and capabilities.</p>
        </div>
        <span className="section-count">
          {data.robots
            ? `${data.robots.total} ROBOTS`
            : data.status === 'loading'
              ? 'LOADING'
              : 'UNAVAILABLE'}
        </span>
      </section>

      <section className="panel">
        <div className="panel-heading">
          <div>
            <h2>Registered Robots</h2>
            <p>Robot inventory provided by the GRIP registry</p>
          </div>
        </div>

        {!data.robots ? (
          <div className="overview-empty-state" role="status">
            {data.status === 'loading'
              ? 'Loading registered robots...'
              : 'Robot inventory is currently unavailable.'}
          </div>
        ) : robots.length === 0 ? (
          <div className="overview-empty-state" role="status">
            No robots are currently registered with GRIP.
          </div>
        ) : (
          <div className="robot-grid">
            {robots.map((robot) => (
              <article className="robot-card" key={robot.robot_id}>
                <div className="robot-card-top">
                  <div className="robot-identity">
                    <div className="robot-icon">
                      <Bot size={19} />
                    </div>
                    <div>
                      <h3>{robot.name}</h3>
                      <p>{robot.robot_id}</p>
                    </div>
                  </div>
                  <RobotStatus status={robot.status} />
                </div>

                <div className="robot-divider" />

                <div className="robot-detail">
                  <span>Manufacturer</span>
                  <strong>{robot.manufacturer ?? 'Not specified'}</strong>
                </div>
                <div className="robot-detail">
                  <span>Model</span>
                  <strong>{robot.model ?? 'Not specified'}</strong>
                </div>
                {robot.description && (
                  <p className="robot-description">{robot.description}</p>
                )}

                <div className="robot-capabilities">
                  <span><Cpu size={13} /> Capabilities</span>
                  {robot.capabilities.length > 0 ? (
                    <div className="capability-targets">
                      {robot.capabilities.map((capability) => (
                        <span key={capability}>{capability}</span>
                      ))}
                    </div>
                  ) : (
                    <p>No capabilities registered.</p>
                  )}
                </div>
              </article>
            ))}
          </div>
        )}
      </section>

      <section className="overview-warning robot-fleet-notice" role="note">
        Registry status is software-managed. It does not verify physical
        connectivity, hardware health, or live robot telemetry.
      </section>
    </>
  )
}

export default RobotFleetPage
