import { useEffect, useMemo, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { apiRequest } from '../api'
import './Sports.css'

const activityTypes = ['Running', 'Walking', 'Gym', 'Swimming', 'Cycling', 'Yoga', 'Other workout']
const today = new Date().toISOString().slice(0, 10)

export default function Sports({ user, onAuthenticated }) {
  const navigate = useNavigate()
  const [tab, setTab] = useState('activities')
  const [activities, setActivities] = useState([])
  const [matches, setMatches] = useState([])
  const [summary, setSummary] = useState(null)
  const [profile, setProfile] = useState({ role: 'Batter', battingStyle: '', bowlingStyle: '' })
  const [activityForm, setActivityForm] = useState({ id: null, activityType: 'Running', activityDate: today, durationMinutes: '', distanceKm: '', calories: '', intensity: 'Moderate', notes: '' })
  const [matchForm, setMatchForm] = useState({ id: null, matchDate: today, opponent: '', format: 'T20', runs: '', balls: '', fours: '', sixes: '', overs: '', runsConceded: '', wickets: '' })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const load = async () => {
    setLoading(true); setError('')
    try {
      const [activityData, matchData, summaryData, profileData] = await Promise.all([
        apiRequest('/api/physical/activities'),
        apiRequest('/api/physical/cricket/matches'),
        apiRequest('/api/physical/summary'),
        apiRequest('/api/physical/cricket/profile'),
      ])
      setActivities(activityData.entries)
      setMatches(matchData.entries)
      setSummary(summaryData.summary)
      if (profileData.profile) setProfile({ role: profileData.profile.role, battingStyle: profileData.profile.batting_style || '', bowlingStyle: profileData.profile.bowling_style || '' })
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true
    Promise.all([
      apiRequest('/api/physical/activities'),
      apiRequest('/api/physical/cricket/matches'),
      apiRequest('/api/physical/summary'),
      apiRequest('/api/physical/cricket/profile'),
    ]).then(([activityData, matchData, summaryData, profileData]) => {
      if (!active) return
      setActivities(activityData.entries); setMatches(matchData.entries); setSummary(summaryData.summary)
      if (profileData.profile) setProfile({ role: profileData.profile.role, battingStyle: profileData.profile.batting_style || '', bowlingStyle: profileData.profile.bowling_style || '' })
    }).catch((requestError) => { if (active) setError(requestError.message) }).finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  const calculatedPace = useMemo(() => {
    const duration = Number(activityForm.durationMinutes)
    const distance = Number(activityForm.distanceKm)
    return duration > 0 && distance > 0 ? `${Math.floor(duration / distance)}:${Math.round(((duration / distance) % 1) * 60).toString().padStart(2, '0')} /km` : '—'
  }, [activityForm.durationMinutes, activityForm.distanceKm])

  const saveActivity = async (event) => {
    event.preventDefault(); setError(''); setMessage('')
    try {
      const result = await apiRequest('/api/physical/activities', { method: 'POST', body: JSON.stringify(activityForm) })
      setMessage(result.paceMinutesPerKm ? `Activity saved. Running pace: ${result.paceMinutesPerKm.toFixed(2)} min/km.` : 'Activity saved.')
      setActivityForm({ id: null, activityType: 'Running', activityDate: today, durationMinutes: '', distanceKm: '', calories: '', intensity: 'Moderate', notes: '' })
      await load()
    } catch (requestError) { setError(requestError.message) }
  }

  const saveCricketProfile = async () => {
    setError(''); setMessage('')
    try {
      await apiRequest('/api/physical/cricket/profile', { method: 'POST', body: JSON.stringify(profile) })
      setMessage('Cricket profile saved.')
      await load()
    } catch (requestError) { setError(requestError.message) }
  }

  const saveMatch = async (event) => {
    event.preventDefault(); setError(''); setMessage('')
    try {
      const result = await apiRequest('/api/physical/cricket/matches', { method: 'POST', body: JSON.stringify(matchForm) })
      const details = []
      if (result.strikeRate !== null) details.push(`Strike rate ${result.strikeRate}`)
      if (result.economyRate !== null) details.push(`Economy ${result.economyRate}`)
      setMessage(details.length ? `Cricket match saved. ${details.join(' · ')}.` : 'Cricket match saved.')
      setMatchForm({ id: null, matchDate: today, opponent: '', format: 'T20', runs: '', balls: '', fours: '', sixes: '', overs: '', runsConceded: '', wickets: '' })
      await load()
    } catch (requestError) { setError(requestError.message) }
  }

  const deleteRecord = async (kind, id) => {
    if (!window.confirm('Delete this record?')) return
    setError(''); setMessage('')
    try {
      await apiRequest(`/api/physical/${kind}/${id}`, { method: 'DELETE', body: '{}' })
      setMessage('Record deleted.')
      await load()
    } catch (requestError) { setError(requestError.message) }
  }

  const editActivity = (entry) => setActivityForm({ id: entry.id, activityType: entry.activity_type, activityDate: entry.activity_date, durationMinutes: entry.duration_minutes ?? '', distanceKm: entry.distance_km ?? '', calories: entry.calories ?? '', intensity: entry.intensity || 'Moderate', notes: entry.notes || '' })
  const editMatch = (entry) => setMatchForm({ id: entry.id, matchDate: entry.match_date, opponent: entry.opponent, format: entry.format, runs: entry.runs ?? '', balls: entry.balls ?? '', fours: entry.fours ?? '', sixes: entry.sixes ?? '', overs: entry.overs ?? '', runsConceded: entry.runs_conceded ?? '', wickets: entry.wickets ?? '' })

  const distanceChart = activities.slice().reverse().map((entry) => ({ date: entry.activity_date?.slice(5), distance: entry.distance_km || 0 }))
  const cricketChart = matches.slice().reverse().map((entry) => ({ date: entry.match_date?.slice(5), runs: entry.runs || 0, wickets: entry.wickets || 0 }))

  const logout = async () => {
    try { await apiRequest('/api/auth/logout', { method: 'POST', body: '{}' }) } finally { onAuthenticated(null); navigate('/') }
  }

  return (
    <main className="sports-page">
      <aside className="dashboard-sidebar">
        <Link className="brand dashboard-brand" to="/"><span className="brand-mark">M</span><span>MindMotion <b>AI</b></span></Link>
        <div className="dashboard-nav-label">Physical performance</div>
        <nav className="sports-nav"><button type="button" className={tab === 'activities' ? 'active' : ''} onClick={() => setTab('activities')}><span>A</span>Activities</button><button type="button" className={tab === 'cricket' ? 'active' : ''} onClick={() => setTab('cricket')}><span>C</span>Cricket</button><Link to="/cricket-training"><span>N</span>Neuro-Cricket</Link><Link to={`/dashboard/${user.categories?.[0]?.toLowerCase() || 'individual'}`}><span>D</span>Dashboard</Link></nav>
        <button type="button" className="logout-button" onClick={logout}>Log out <span>→</span></button>
      </aside>

      <section className="sports-content">
        <header className="sports-header"><div><span className="section-kicker">Physical performance</span><h1>{tab === 'activities' ? 'Activity tracking' : 'Cricket performance'}</h1><p>{tab === 'activities' ? 'Build a clear view of movement, effort and recovery.' : 'Record your batting and bowling performance.'}</p></div><div className="sports-tabs"><button type="button" className={tab === 'activities' ? 'active' : ''} onClick={() => setTab('activities')}>Activities</button><button type="button" className={tab === 'cricket' ? 'active' : ''} onClick={() => setTab('cricket')}>Cricket</button></div></header>

        {error && <div className="form-error" role="alert">{error}</div>}{message && <div className="form-success" role="status">{message}</div>}

        <section className="sports-summary">
          <article><span>Total distance</span><strong>{summary?.totalDistance ?? '—'} <small>km</small></strong></article>
          <article><span>Active time</span><strong>{summary?.totalDuration ?? '—'} <small>min</small></strong></article>
          <article><span>Calories</span><strong>{summary?.totalCalories ?? '—'} <small>kcal</small></strong></article>
          <article><span>Cricket runs</span><strong>{summary?.totalRuns ?? '—'} <small>runs</small></strong></article>
        </section>

        {tab === 'activities' ? (
          <>
            <form className="sports-form" onSubmit={saveActivity}><div className="sports-form-heading"><span>New entry</span><h2>{activityForm.id ? 'Edit activity' : 'Log an activity'}</h2></div><div className="sports-grid">
              <label>Activity type<select value={activityForm.activityType} onChange={(event) => setActivityForm({ ...activityForm, activityType: event.target.value })}>{activityTypes.map((type) => <option key={type}>{type}</option>)}</select></label>
              <label>Date<input type="date" value={activityForm.activityDate} max={today} onChange={(event) => setActivityForm({ ...activityForm, activityDate: event.target.value })} /></label>
              <label>Duration<input type="number" min="1" max="1440" value={activityForm.durationMinutes} onChange={(event) => setActivityForm({ ...activityForm, durationMinutes: event.target.value })} placeholder="Minutes" /></label>
              <label>Distance<input type="number" min="0.01" max="500" step="0.01" value={activityForm.distanceKm} onChange={(event) => setActivityForm({ ...activityForm, distanceKm: event.target.value })} placeholder="Kilometres" /></label>
              <label>Calories <small>Optional</small><input type="number" min="0" max="10000" value={activityForm.calories} onChange={(event) => setActivityForm({ ...activityForm, calories: event.target.value })} placeholder="kcal" /></label>
              <label>Intensity<select value={activityForm.intensity} onChange={(event) => setActivityForm({ ...activityForm, intensity: event.target.value })}><option>Low</option><option>Moderate</option><option>High</option></select></label>
            </div><label className="sports-notes">Notes<textarea maxLength="1000" value={activityForm.notes} onChange={(event) => setActivityForm({ ...activityForm, notes: event.target.value })} placeholder="How did the session feel?" /></label><div className="pace-and-submit"><div className="pace-display"><span>Calculated pace</span><strong>{calculatedPace}</strong></div><button type="submit" className="auth-submit">{activityForm.id ? 'Update activity' : 'Save activity'} <span>→</span></button></div></form>

            <div className="sports-chart-grid"><section className="chart-panel"><header><span>30 day view</span><h3>Running and workout distance</h3></header>{loading ? <div className="chart-empty">Loading...</div> : distanceChart.length ? <div className="sports-chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={distanceChart}><CartesianGrid stroke="#edf2f1" vertical={false} /><XAxis dataKey="date" tick={{ fill:'#91a0ad',fontSize:11 }} /><YAxis tick={{ fill:'#91a0ad',fontSize:11 }} /><Tooltip /><Line type="monotone" dataKey="distance" stroke="#0e9b95" strokeWidth={3} dot={{ r:3,fill:'#0e9b95' }} /></LineChart></ResponsiveContainer></div> : <div className="chart-empty">No activity records yet.</div>}</section>
            <section className="sports-history"><header><span>Latest entries</span><h3>Workout history</h3></header>{activities.length ? <div className="sports-history-list">{activities.slice(0,8).map((entry) => <article key={entry.id}><div><strong>{entry.activity_type}</strong><small>{entry.activity_date} · {entry.duration_minutes} min · {entry.distance_km ? `${entry.distance_km} km` : 'No distance'}</small></div><button type="button" onClick={() => editActivity(entry)}>Edit</button><button type="button" className="delete" onClick={() => deleteRecord('activities', entry.id)}>Delete</button></article>)}</div> : <div className="chart-empty">No activity records yet.</div>}</section></div>
          </>
        ) : (
          <>
            <section className="cricket-profile"><div><span>Player role</span><h2>Cricket profile</h2></div><div className="cricket-profile-grid"><label>Role<select value={profile.role} onChange={(event) => setProfile({ ...profile, role: event.target.value })}><option>Batter</option><option>Bowler</option><option>All-rounder</option></select></label><label>Batting style<input value={profile.battingStyle} onChange={(event) => setProfile({ ...profile, battingStyle: event.target.value })} placeholder="Right-handed" /></label><label>Bowling style<input value={profile.bowlingStyle} onChange={(event) => setProfile({ ...profile, bowlingStyle: event.target.value })} placeholder="Right-arm medium" /></label><button type="button" className="auth-submit" onClick={saveCricketProfile}>Save profile <span>→</span></button></div></section>

            <form className="sports-form" onSubmit={saveMatch}><div className="sports-form-heading"><span>Match record</span><h2>{matchForm.id ? 'Edit cricket match' : 'Log cricket performance'}</h2></div><div className="cricket-grid">
              <label>Date<input type="date" value={matchForm.matchDate} max={today} onChange={(event) => setMatchForm({ ...matchForm, matchDate: event.target.value })} /></label><label>Opponent<input value={matchForm.opponent} onChange={(event) => setMatchForm({ ...matchForm, opponent: event.target.value })} placeholder="Team name" /></label><label>Format<select value={matchForm.format} onChange={(event) => setMatchForm({ ...matchForm, format: event.target.value })}><option>Test</option><option>ODI</option><option>T20</option><option>Practice</option><option>Other</option></select></label>
              <label>Runs<input type="number" min="0" max="1000" value={matchForm.runs} onChange={(event) => setMatchForm({ ...matchForm, runs: event.target.value })} /></label><label>Balls<input type="number" min="0" max="1000" value={matchForm.balls} onChange={(event) => setMatchForm({ ...matchForm, balls: event.target.value })} /></label><label>Fours<input type="number" min="0" max="1000" value={matchForm.fours} onChange={(event) => setMatchForm({ ...matchForm, fours: event.target.value })} /></label><label>Sixes<input type="number" min="0" max="1000" value={matchForm.sixes} onChange={(event) => setMatchForm({ ...matchForm, sixes: event.target.value })} /></label><label>Overs<input type="number" min="0" max="100" step="0.1" value={matchForm.overs} onChange={(event) => setMatchForm({ ...matchForm, overs: event.target.value })} /></label><label>Runs conceded<input type="number" min="0" max="1000" value={matchForm.runsConceded} onChange={(event) => setMatchForm({ ...matchForm, runsConceded: event.target.value })} /></label><label>Wickets<input type="number" min="0" max="20" value={matchForm.wickets} onChange={(event) => setMatchForm({ ...matchForm, wickets: event.target.value })} /></label>
            </div><button type="submit" className="auth-submit sports-save">{matchForm.id ? 'Update match' : 'Save match'} <span>→</span></button></form>

            <div className="sports-chart-grid"><section className="chart-panel"><header><span>Match history</span><h3>Runs and wickets</h3></header>{cricketChart.length ? <div className="sports-chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={cricketChart}><CartesianGrid stroke="#edf2f1" vertical={false} /><XAxis dataKey="date" tick={{ fill:'#91a0ad',fontSize:11 }} /><YAxis tick={{ fill:'#91a0ad',fontSize:11 }} /><Tooltip /><Line type="monotone" dataKey="runs" stroke="#0e9b95" strokeWidth={3} /><Line type="monotone" dataKey="wickets" stroke="#d6ba76" strokeWidth={3} /></LineChart></ResponsiveContainer></div> : <div className="chart-empty">No cricket matches yet.</div>}</section>
            <section className="sports-history"><header><span>Latest matches</span><h3>Match history</h3></header>{matches.length ? <div className="sports-history-list">{matches.slice(0,8).map((entry) => <article key={entry.id}><div><strong>{entry.opponent} · {entry.format}</strong><small>{entry.match_date} · {entry.runs ?? '—'} runs · SR {entry.strike_rate ?? '—'} · {entry.wickets ?? '—'} wickets</small></div><button type="button" onClick={() => editMatch(entry)}>Edit</button><button type="button" className="delete" onClick={() => deleteRecord('cricket/matches', entry.id)}>Delete</button></article>)}</div> : <div className="chart-empty">No cricket matches yet.</div>}</section></div>
          </>
        )}
      </section>
    </main>
  )
}
