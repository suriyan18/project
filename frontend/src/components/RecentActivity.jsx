export default function RecentActivity({ items, type = 'activity' }) {
  if (!items?.length) {
    return <section className="activity-panel"><header><span>Latest entries</span><h3>Recent activity</h3></header><div className="activity-empty">No activity recorded yet.</div></section>
  }

  return (
    <section className="activity-panel">
      <header><span>Latest entries</span><h3>Recent activity</h3></header>
      <div className="activity-list">
        {items.slice(0, 5).map((item, index) => (
          <article key={`${type}-${index}`}>
            <span className="activity-dot">{type === 'sport' ? 'C' : 'A'}</span>
            <div>
              <strong>{type === 'sport' ? item.metric_name : item.activity_type}</strong>
              <small>{type === 'sport' ? `${item.sport} · ${item.record_date}` : `${item.duration_minutes || '—'} minutes · ${item.intensity || 'Recorded'}`}</small>
            </div>
            {type === 'sport' && <b>{item.metric_value}</b>}
          </article>
        ))}
      </div>
    </section>
  )
}
