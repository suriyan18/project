export default function MetricCard({ label, value, unit = '', trend, icon }) {
  return (
    <article className="metric-card">
      <div className="metric-card-top"><span className="metric-icon">{icon}</span>{trend && <span className="metric-trend">{trend}</span>}</div>
      <strong>{value === null || value === undefined ? '—' : value}<small>{unit}</small></strong>
      <span className="metric-label">{label}</span>
    </article>
  )
}
