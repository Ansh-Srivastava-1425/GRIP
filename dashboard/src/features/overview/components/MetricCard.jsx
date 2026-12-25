function MetricCard({ metric }) {
  const Icon = metric.icon

  return (
    <article className="metric-card">
      <div className={`metric-icon metric-${metric.color}`}>
        <Icon size={19} />
      </div>
      <div className="metric-label">{metric.label}</div>
      <div className="metric-value">{metric.value}</div>
      <div className="metric-detail">{metric.detail}</div>
    </article>
  )
}

export default MetricCard
