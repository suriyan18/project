import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { LineChart, Line, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { apiRequest } from '../api'
import './Insights.css'

export default function Insights({ user, onAuthenticated }) {
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    apiRequest('/api/insights')
      .then((result) => { if (active) setData(result) })
      .catch((requestError) => { if (active) setError(requestError.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  const logout = async () => {
    try { await apiRequest('/api/auth/logout', { method: 'POST', body: '{}' }) } finally { onAuthenticated(null); navigate('/') }
  }

  return (
    <main className="insights-page">
      <aside className="dashboard-sidebar">
        <Link className="brand dashboard-brand" to="/"><span className="brand-mark">M</span><span>MindMotion <b>AI</b></span></Link>
        <div className="dashboard-nav-label">AI analysis</div>
        <nav className="insights-nav"><button type="button" className="active"><span>I</span>AI insights</button><Link to={`/dashboard/${user.categories?.[0]?.toLowerCase() || 'individual'}`}><span>D</span>Dashboard</Link><Link to="/tracking"><span>H</span>Tracking</Link><Link to="/sports"><span>P</span>Physical</Link></nav>
        <button type="button" className="logout-button" onClick={logout}>Log out <span>→</span></button>
      </aside>

      <section className="insights-content">
        <header className="insights-header"><div><span className="section-kicker">Personal analysis</span><h1>AI insights</h1><p>Transparent patterns from your own MindMotion records.</p></div><span className="record-badge">{data?.availableForAnalysis ?? 0} usable observations</span></header>

        {loading && <div className="insights-state"><span className="state-spinner" />Analysing your recorded history...</div>}
        {!loading && error && <div className="insights-state error-state"><strong>Insights unavailable</strong><p>{error}</p></div>}

        {!loading && !error && data && (
          <>
            <section className="source-banner"><div><span>Data source</span><strong>{data.dataStatus === 'real_user_records' ? 'Real participant data' : 'No usable participant data'}</strong></div><p>{data.disclaimer}</p></section>

            <div className="insight-summary-grid">
              <article><span>Habit records</span><strong>{data.recordCounts.habits}</strong></article>
              <article><span>Check-ins</span><strong>{data.recordCounts.checkIns}</strong></article>
              <article><span>Activities</span><strong>{data.recordCounts.activities}</strong></article>
              <article><span>Category</span><strong>{data.category}</strong></article>
            </div>

            <section className="recommendations-section">
              <div className="insights-section-heading"><div><span>Personalised suggestions</span><h2>Reasons behind your next step</h2></div></div>
              <div className="recommendation-grid">
                {data.recommendations.map((item, index) => (
                  <article key={`${item.title}-${index}`}><span className="recommendation-number">0{index + 1}</span><div><h3>{item.title}</h3><p>{item.suggestion}</p><small>Why: {item.reason}</small><em>{item.source}</em></div></article>
                ))}
              </div>
            </section>

            <div className="model-grid">
              <section className="model-panel"><div className="insights-section-heading"><div><span>Historical trend</span><h2>Personal progress</h2></div></div>{data.trends.length ? <div className="insights-chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={data.trends}><CartesianGrid stroke="#edf2f1" vertical={false} /><XAxis dataKey="date" tick={{ fill:'#91a0ad',fontSize:10 }} /><YAxis domain={[0,10]} tick={{ fill:'#91a0ad',fontSize:10 }} /><Tooltip /><Line type="monotone" dataKey="mood" stroke="#0e9b95" strokeWidth={3} dot={{ r:3,fill:'#0e9b95' }} /><Line type="monotone" dataKey="energy" stroke="#d6ba76" strokeWidth={2} dot={false} /></LineChart></ResponsiveContainer></div> : <div className="insights-empty">No mood or energy trend is available yet.</div>}</section>

              <section className="model-panel"><div className="insights-section-heading"><div><span>Supervised evaluation</span><h2>Model comparison</h2></div></div>{data.supervisedEvaluation.status === 'evaluated' ? <div className="metric-table"><div className="metric-table-row header"><span>Model</span><span>MAE</span><span>RMSE</span><span>R²</span></div>{Object.entries(data.supervisedEvaluation.models).map(([name, metrics]) => <div className="metric-table-row" key={name}><strong>{name}</strong><span>{metrics.mae}</span><span>{metrics.rmse}</span><span>{metrics.r2 ?? '—'}</span></div>)}<div className="metric-table-row baseline"><strong>Rule baseline</strong><span>{data.supervisedEvaluation.ruleBaseline.mae}</span><span>{data.supervisedEvaluation.ruleBaseline.rmse}</span><span>{data.supervisedEvaluation.ruleBaseline.r2 ?? '—'}</span></div><small>{data.supervisedEvaluation.trainingRows} training · {data.supervisedEvaluation.testingRows} test · chronological split</small></div> : <div className="insights-empty"><strong>{data.supervisedEvaluation.status === 'insufficient_data' ? 'Not enough data for evaluation' : 'Evaluation unavailable'}</strong><p>{data.supervisedEvaluation.message}</p></div>}</section>
            </div>

            <section className="cluster-panel"><div className="insights-section-heading"><div><span>Pattern exploration</span><h2>K-Means habit groups</h2></div></div>{data.clustering.status === 'explored' ? <div className="cluster-grid">{data.clustering.clusters.map((cluster) => <article key={cluster.cluster}><span>Group {cluster.cluster}</span><strong>{cluster.observations} observations</strong><div><p>Sleep: {cluster.averageSleepHours ?? '—'} hrs</p><p>Exercise: {cluster.averageExerciseMinutes ?? '—'} min</p><p>Energy: {cluster.averageEnergy ?? '—'}/10</p><p>Concentration: {cluster.averageConcentration ?? '—'}/10</p></div></article>)}</div> : <div className="insights-empty"><strong>Clustering not available yet</strong><p>{data.clustering.message}</p></div>}</section>

            <section className="method-panel"><span>Research method</span><h2>How this analysis works</h2><div><p><strong>Decision Tree</strong> — interpretable nonlinear model for next-mood comparison.</p><p><strong>Random Forest</strong> — ensemble of decision trees for the same target.</p><p><strong>Rule baseline</strong> — training-period mean mood, not a random prediction.</p><p><strong>K-Means</strong> — exploratory grouping of sleep, exercise, energy and concentration patterns.</p></div><small>R² can be negative on a small test set and does not indicate that a model is medically useful.</small></section>
          </>
        )}
      </section>
    </main>
  )
}
