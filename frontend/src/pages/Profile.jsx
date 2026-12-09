import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { apiRequest } from '../api'
import './Dashboard.css'

const choices = ['Student', 'Employee', 'Athlete', 'Individual']

export default function Profile({ user, onAuthenticated }) {
  const navigate = useNavigate()
  const [form, setForm] = useState({
    fullName: user.fullName,
    timezone: user.profile?.timezone || 'UTC',
    dateOfBirth: user.profile?.dateOfBirth || '',
    primaryGoal: user.profile?.primaryGoal || '',
    categories: user.categories || [],
  })
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const toggleCategory = (category) => setForm((current) => ({
    ...current,
    categories: current.categories.includes(category)
      ? current.categories.filter((item) => item !== category)
      : [...current.categories, category],
  }))

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    setMessage('')
    if (form.fullName.trim().length < 2) return setError('Full name must be at least 2 characters.')
    if (!form.categories.length) return setError('Select at least one category.')

    setBusy(true)
    try {
      const data = await apiRequest('/api/profile', { method: 'PUT', body: JSON.stringify(form) })
      onAuthenticated(data.user)
      setMessage('Profile updated successfully.')
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  const logout = async () => {
    try {
      await apiRequest('/api/auth/logout', { method: 'POST', body: '{}' })
    } finally {
      onAuthenticated(null)
      navigate('/')
    }
  }

  return (
    <main className="profile-page">
      <aside className="profile-sidebar">
        <Link className="brand" to="/"><span className="brand-mark">M</span><span>MindMotion <b>AI</b></span></Link>
        <div className="profile-nav"><span className="active">Profile</span><Link to={`/dashboard/${(user.categories?.[0] || 'individual').toLowerCase()}`}>Dashboard <small>Open</small></Link><Link to="/tracking">Daily tracking <small>Open</small></Link><Link to="/sports">Physical & cricket <small>Open</small></Link></div>
        <button type="button" className="logout-button" onClick={logout}>Log out <span>→</span></button>
      </aside>
      <section className="profile-content">
        <header className="profile-header"><div><span className="section-kicker">My account</span><h1>Profile settings</h1></div><div className="profile-avatar">{user.fullName.charAt(0).toUpperCase()}</div></header>
        <form className="profile-form" onSubmit={submit}>
          {error && <div className="form-error" role="alert">{error}</div>}
          {message && <div className="form-success" role="status">{message}</div>}
          <div className="profile-section">
            <h2>Personal details</h2>
            <div className="form-grid">
              <label>Full name<input value={form.fullName} onChange={(event) => setForm({ ...form, fullName: event.target.value })} /></label>
              <label>Email address<input value={user.email} disabled /></label>
              <label>Date of birth<input type="date" value={form.dateOfBirth} onChange={(event) => setForm({ ...form, dateOfBirth: event.target.value })} /></label>
              <label>Timezone<input value={form.timezone} onChange={(event) => setForm({ ...form, timezone: event.target.value })} placeholder="UTC" /></label>
            </div>
          </div>
          <div className="profile-section">
            <h2>Your categories</h2>
            <p>Select every role that applies. Each category can shape a relevant dashboard later.</p>
            <div className="category-options profile-options">
              {choices.map((choice) => <button type="button" key={choice} className={form.categories.includes(choice) ? 'selected' : ''} aria-pressed={form.categories.includes(choice)} onClick={() => toggleCategory(choice)}>{choice}</button>)}
            </div>
          </div>
          <div className="profile-section">
            <h2>Primary goal</h2>
            <label>What would you like to improve?<input value={form.primaryGoal} maxLength="255" onChange={(event) => setForm({ ...form, primaryGoal: event.target.value })} placeholder="Improve my sleep and daily focus" /></label>
          </div>
          <button className="auth-submit profile-save" type="submit" disabled={busy}>{busy ? 'Saving...' : 'Save changes'} <span>→</span></button>
        </form>
      </section>
    </main>
  )
}
