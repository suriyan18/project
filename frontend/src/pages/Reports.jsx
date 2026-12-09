import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { LineChart, Line, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { apiRequest } from '../api'
import './Reports.css'

export default function Reports({ user, onAuthenticated }) {
  const navigate = useNavigate()
  const [period, setPeriod] = useState('weekly')
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    apiRequest(`/api/reports?period=${period}`)
      .then((result) => { if (active) setReport(result) })
      .catch((requestError) => { if (active) setError(requestError.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [period])

  const logout = async () => {
    try { await apiRequest('/api/auth/logout', { method: 'POST', body: '{}' }) } finally { onAuthenticated(null); navigate('/') }
  }

  const trendData = report?.checkIns.map((entry) => ({ date: entry.check_in_date?.slice(5), mood: entry.mood ?? 0 })) || []
  const summary = report?.summary

  return (
    <main className="reports-page">
      <aside className="dashboard-sidebar">
        <Link className="brand dashboard-brand" to="/"><span className="brand-mark">M</span><span>MindMotion <b>AI</b></span></Link>
        <div className="dashboard-nav-label">Reports</div>
        <nav className="reports-nav"><button type="button" className="active"><span>R</span>Progress reports</button><Link to="/insights"><span>AI</span>AI insights</Link><Link to={`/dashboard/${user.categories?.[0]?.toLowerCase() || 'individual'}`}><span>D</span>Dashboard</Link></nav>
        <button type="button" className="logout-button" onClick={logout}>Log out <span>→</span></button>
      </aside>

      <section className="reports-content">
        <header className="reports-header"><div><span className="section-kicker">Personal analytics</span><h1>Progress reports</h1><p>Actual records from your MindMotion account.</p></div><div className="report-periods">{['daily','weekly','monthly'].map((item) => <button type="button" key={item} className={period === item ? 'active' : ''} onClick={() => { setLoading(true); setError(''); setPeriod(item) }}>{item}</button>)}</div></header>

        {loading && <div className="reports-state"><span className="state-spinner" />Loading report...</div>}
        {!loading && error && <div className="reports-state error-state"><strong>Report unavailable</strong><p>{error}</p></div>}

        {!loading && !error && report && (
          <>
            <div className="report-range"><span>Selected period</span><strong>{report.range.start} — {report.range.end}</strong></div>
            <section className="report-summary-grid">
              <article><span>Sleep average</span><strong>{summary.averageSleepHours ?? '—'} <small>hrs</small></strong></article>
              <article><span>Wellbeing mood</span><strong>{summary.averageMood ?? '—'} <small>/10</small></strong></article>
              <article><span>Activity time</span><strong>{summary.totalActivityMinutes} <small>min</small></strong></article>
              <article><span>Distance</span><strong>{summary.totalDistanceKm} <small>km</small></strong></article>
              <article><span>Calories</span><strong>{summary.totalCalories} <small>kcal</small></strong></article>
              <article><span>Cricket runs</span><strong>{summary.cricketRuns} <small>runs</small></strong></article>
            </section>

            <div className="report-grid">
              <section className="report-chart-panel"><header><span>{period} wellbeing trend</span><h2>Mood history</h2></header>{trendData.length ? <div className="report-chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={trendData}><CartesianGrid stroke="#edf2f1" vertical={false} /><XAxis dataKey="date" tick={{ fill:'#91a0ad',fontSize:10 }} /><YAxis domain={[0,10]} tick={{ fill:'#91a0ad',fontSize:10 }} /><Tooltip /><Line type="monotone" dataKey="mood" stroke="#0e9b95" strokeWidth={3} dot={{ r:3,fill:'#0e9b95' }} /></LineChart></ResponsiveContainer></div> : <div className="report-empty">No wellbeing entries in this period.</div>}</section>

              <section className="report-list-panel"><header><span>Record counts</span><h2>Report coverage</h2></header><div className="coverage-list"><div><span>Habit entries</span><strong>{summary.habitsRecorded}</strong></div><div><span>Check-ins</span><strong>{summary.checkInsRecorded}</strong></div><div><span>Activities</span><strong>{summary.activitiesRecorded}</strong></div><div><span>Cricket matches</span><strong>{summary.cricketMatches}</strong></div></div></section>
            </div>

            <section className="recommendation-report"><header><span>AI and rule-based guidance</span><h2>Recommendations in this period</h2></header>{report.recommendations.length ? <div className="recommendation-report-list">{report.recommendations.map((item, index) => <article key={index}><strong>{item.recommendation_text}</strong><small>{item.source_type} · {item.created_at}</small></article>)}</div> : <div className="report-empty">No recommendations were stored in this period.</div>}</section>
            <p className="report-disclaimer">{report.disclaimer}</p>
          </>
        )}
      </section>
    </main>
  )
}
