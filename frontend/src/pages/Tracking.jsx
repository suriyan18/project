import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { LineChart, Line, CartesianGrid, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { apiRequest } from '../api'
import './Tracking.css'

const today = new Date().toISOString().slice(0, 10)

function Rating({ label, value, onChange, minimum = 1, maximum = 10, low, high }) {
  return (
    <fieldset className="rating-field">
      <legend>{label}<span>{value ? `${value}/${maximum}` : 'Optional'}</span></legend>
      <div className="rating-options">
        {Array.from({ length: maximum - minimum + 1 }, (_, index) => minimum + index).map((rating) => (
          <button type="button" key={rating} className={value === rating ? 'active' : ''} onClick={() => onChange(value === rating ? '' : rating)}>{rating}</button>
        ))}
      </div>
      {(low || high) && <div className="rating-scale"><span>{low}</span><span>{high}</span></div>}
    </fieldset>
  )
}

export default function Tracking({ user, onAuthenticated }) {
  const navigate = useNavigate()
  const [tab, setTab] = useState('habits')
  const [habits, setHabits] = useState([])
  const [checkIns, setCheckIns] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')
  const [range, setRange] = useState('daily')
  const [habitForm, setHabitForm] = useState({ habitDate: today, sleepHours: '', sleepQuality: '', hydrationLiters: '', exerciseMinutes: '', breaksCount: '', energy: '', concentration: '' })
  const [checkInForm, setCheckInForm] = useState({ checkInDate: today, mood: '', stress: '', energy: '', concentration: '', notes: '' })

  const load = async () => {
    setLoading(true)
    setError('')
    try {
      const [habitData, checkInData] = await Promise.all([apiRequest('/api/tracking/habits'), apiRequest('/api/tracking/check-ins')])
      setHabits(habitData.entries)
      setCheckIns(checkInData.entries)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true
    Promise.all([apiRequest('/api/tracking/habits'), apiRequest('/api/tracking/check-ins')])
      .then(([habitData, checkInData]) => {
        if (active) {
          setHabits(habitData.entries)
          setCheckIns(checkInData.entries)
        }
      })
      .catch((requestError) => { if (active) setError(requestError.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [])

  const submitHabits = async (event) => {
    event.preventDefault()
    setError(''); setMessage('')
    try {
      await apiRequest('/api/tracking/habits', { method: 'POST', body: JSON.stringify(habitForm) })
      setMessage('Daily habits saved.')
      await load()
    } catch (requestError) { setError(requestError.message) }
  }

  const submitCheckIn = async (event) => {
    event.preventDefault()
    setError(''); setMessage('')
    try {
      await apiRequest('/api/tracking/check-ins', { method: 'POST', body: JSON.stringify(checkInForm) })
      setMessage('Wellbeing check-in saved.')
      await load()
    } catch (requestError) { setError(requestError.message) }
  }

  const editHabit = (entry) => {
    setHabitForm({ habitDate: entry.habit_date, sleepHours: entry.sleep_hours ?? '', sleepQuality: entry.sleep_quality ?? '', hydrationLiters: entry.hydration_liters ?? '', exerciseMinutes: entry.exercise_minutes ?? '', breaksCount: entry.breaks_count ?? '', energy: entry.energy ?? '', concentration: entry.concentration ?? '' })
    setTab('habits'); window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const editCheckIn = (entry) => {
    setCheckInForm({ checkInDate: entry.check_in_date, mood: entry.mood ?? '', stress: entry.stress ?? '', energy: entry.energy ?? '', concentration: entry.concentration ?? '', notes: entry.notes ?? '' })
    setTab('check-ins'); window.scrollTo({ top: 0, behavior: 'smooth' })
  }

  const deleteEntry = async (kind, id) => {
    if (!window.confirm('Delete this record?')) return
    setError(''); setMessage('')
    try {
      await apiRequest(`/api/tracking/${kind}/${id}`, { method: 'DELETE', body: '{}' })
      setMessage('Record deleted.')
      await load()
    } catch (requestError) { setError(requestError.message) }
  }

  const logout = async () => {
    try { await apiRequest('/api/auth/logout', { method: 'POST', body: '{}' }) } finally { onAuthenticated(null); navigate('/') }
  }

  const chartData = tab === 'habits'
    ? habits.slice().reverse().map((entry) => ({ date: entry.habit_date?.slice(5), value: entry.sleep_hours ?? entry.exercise_minutes ?? 0 }))
    : checkIns.slice().reverse().map((entry) => ({ date: entry.check_in_date?.slice(5), value: entry.mood ?? 0 }))

  return (
    <main className="tracking-page">
      <aside className="dashboard-sidebar">
        <Link className="brand dashboard-brand" to="/"><span className="brand-mark">M</span><span>MindMotion <b>AI</b></span></Link>
        <div className="dashboard-nav-label">Wellness tools</div>
        <nav className="tracking-nav"><button type="button" className={tab === 'habits' ? 'active' : ''} onClick={() => setTab('habits')}><span>H</span>Daily habits</button><button type="button" className={tab === 'check-ins' ? 'active' : ''} onClick={() => setTab('check-ins')}><span>W</span>Wellbeing</button><Link to={`/dashboard/${user.categories?.[0]?.toLowerCase() || 'individual'}`}><span>D</span>Dashboards</Link></nav>
        <button type="button" className="logout-button" onClick={logout}>Log out <span>→</span></button>
      </aside>

      <section className="tracking-content">
        <header className="tracking-header"><div><span className="section-kicker">Daily tracking</span><h1>{tab === 'habits' ? 'Habit journal' : 'Wellbeing check-in'}</h1><p>Record what feels relevant. All questions are optional.</p></div><div className="tracking-tabs"><button type="button" className={tab === 'habits' ? 'active' : ''} onClick={() => setTab('habits')}>Habits</button><button type="button" className={tab === 'check-ins' ? 'active' : ''} onClick={() => setTab('check-ins')}>Check-in</button></div></header>

        {error && <div className="form-error" role="alert">{error}</div>}{message && <div className="form-success" role="status">{message}</div>}

        {tab === 'habits' ? (
          <form className="tracking-form" onSubmit={submitHabits}>
            <section className="tracking-section"><header><span>Today</span><h2>Daily habits</h2></header><div className="tracking-grid">
              <label>Date<input type="date" value={habitForm.habitDate} max={today} onChange={(event) => setHabitForm({ ...habitForm, habitDate: event.target.value })} /></label>
              <label>Sleep duration<input type="number" min="0" max="24" step="0.25" value={habitForm.sleepHours} onChange={(event) => setHabitForm({ ...habitForm, sleepHours: event.target.value })} placeholder="Hours" /></label>
              <Rating label="Sleep quality" minimum={1} maximum={5} value={habitForm.sleepQuality ? Number(habitForm.sleepQuality) : ''} onChange={(value) => setHabitForm({ ...habitForm, sleepQuality: value })} low="Poor" high="Excellent" />
              <label>Water intake<input type="number" min="0" max="20" step="0.1" value={habitForm.hydrationLiters} onChange={(event) => setHabitForm({ ...habitForm, hydrationLiters: event.target.value })} placeholder="Litres" /></label>
              <label>Exercise duration<input type="number" min="0" max="1440" value={habitForm.exerciseMinutes} onChange={(event) => setHabitForm({ ...habitForm, exerciseMinutes: event.target.value })} placeholder="Minutes" /></label>
              <label>Daily breaks<input type="number" min="0" max="100" value={habitForm.breaksCount} onChange={(event) => setHabitForm({ ...habitForm, breaksCount: event.target.value })} placeholder="Count" /></label>
            </div></section>
            <section className="tracking-section"><header><span>Optional</span><h2>How did you feel?</h2></header><div className="rating-row"><Rating label="Energy" value={habitForm.energy ? Number(habitForm.energy) : ''} onChange={(value) => setHabitForm({ ...habitForm, energy: value })} low="Low" high="High" /><Rating label="Concentration" value={habitForm.concentration ? Number(habitForm.concentration) : ''} onChange={(value) => setHabitForm({ ...habitForm, concentration: value })} low="Low" high="High" /></div></section>
            <button className="auth-submit profile-save" type="submit">Save habits <span>→</span></button>
          </form>
        ) : (
          <form className="tracking-form" onSubmit={submitCheckIn}>
            <section className="tracking-section"><header><span>Optional check-in</span><h2>Mental wellbeing</h2></header>
              <label className="date-label">Check-in date<input type="date" value={checkInForm.checkInDate} max={today} onChange={(event) => setCheckInForm({ ...checkInForm, checkInDate: event.target.value })} /></label>
              <div className="rating-grid"><Rating label="Mood" value={checkInForm.mood ? Number(checkInForm.mood) : ''} onChange={(value) => setCheckInForm({ ...checkInForm, mood: value })} low="Very low" high="Very good" /><Rating label="Stress" value={checkInForm.stress ? Number(checkInForm.stress) : ''} onChange={(value) => setCheckInForm({ ...checkInForm, stress: value })} low="Low" high="High" /><Rating label="Energy" value={checkInForm.energy ? Number(checkInForm.energy) : ''} onChange={(value) => setCheckInForm({ ...checkInForm, energy: value })} low="Low" high="High" /><Rating label="Concentration" value={checkInForm.concentration ? Number(checkInForm.concentration) : ''} onChange={(value) => setCheckInForm({ ...checkInForm, concentration: value })} low="Low" high="High" /></div>
              <label className="journal-label">Personal journal <span>Optional</span><textarea maxLength="5000" value={checkInForm.notes} onChange={(event) => setCheckInForm({ ...checkInForm, notes: event.target.value })} placeholder="Write freely about your day..." /></label>
            </section>
            <button className="auth-submit profile-save" type="submit">Save check-in <span>→</span></button>
          </form>
        )}

        <section className="tracking-history">
          <div className="history-heading"><div><span className="section-kicker">History</span><h2>{tab === 'habits' ? 'Habit progress' : 'Wellbeing trends'}</h2></div><div className="range-switch"><button type="button" className={range === 'daily' ? 'active' : ''} onClick={() => setRange('daily')}>Daily</button><button type="button" className={range === 'weekly' ? 'active' : ''} onClick={() => setRange('weekly')}>Weekly</button></div></div>
          {loading ? <div className="history-empty">Loading history...</div> : chartData.length ? (
            <div className="tracking-chart"><ResponsiveContainer width="100%" height="100%"><LineChart data={chartData}><CartesianGrid stroke="#edf2f1" vertical={false} /><XAxis dataKey="date" tick={{ fontSize: 11, fill: '#91a0ad' }} /><YAxis domain={[0, tab === 'habits' ? 24 : 10]} tick={{ fontSize: 11, fill: '#91a0ad' }} /><Tooltip /><Line type="monotone" dataKey="value" stroke="#0e9b95" strokeWidth={3} dot={{ fill: '#0e9b95', r: 3 }} /></LineChart></ResponsiveContainer></div>
          ) : <div className="history-empty">No {tab === 'habits' ? 'habit' : 'check-in'} records yet.</div>}

          <div className="history-list">
            {(tab === 'habits' ? habits : checkIns).slice(0, 10).map((entry) => (
              <article key={entry.id}><div><strong>{tab === 'habits' ? entry.habit_date : entry.check_in_date}</strong><small>{tab === 'habits' ? `${entry.sleep_hours ?? '—'} hrs sleep · ${entry.hydration_liters ?? '—'} L water` : `Mood ${entry.mood ?? '—'} · Stress ${entry.stress ?? '—'} · Energy ${entry.energy ?? '—'}`}</small></div><button type="button" onClick={() => tab === 'habits' ? editHabit(entry) : editCheckIn(entry)}>Edit</button><button type="button" className="delete" onClick={() => deleteEntry(tab === 'habits' ? 'habits' : 'check-ins', entry.id)}>Delete</button></article>
            ))}
          </div>
        </section>
      </section>
    </main>
  )
}
