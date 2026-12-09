import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import AuthLayout from '../components/AuthLayout'
import { apiRequest } from '../api'

export default function Login({ onAuthenticated }) {
  const navigate = useNavigate()
  const [form, setForm] = useState({ email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) return setError('Enter a valid email address.')
    if (!form.password) return setError('Enter your password.')

    setBusy(true)
    try {
      const data = await apiRequest('/api/auth/login', { method: 'POST', body: JSON.stringify(form) })
      onAuthenticated(data.user)
      navigate(`/dashboard/${data.user.categories?.[0]?.toLowerCase() || 'individual'}`)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthLayout eyebrow="Welcome back" title="Your progress is waiting." subtitle="Sign in to view your wellbeing and performance profile.">
      <form className="auth-form" onSubmit={submit} noValidate>
        {error && <div className="form-error" role="alert">{error}</div>}
        <label>Email address<input type="email" value={form.email} onChange={(event) => setForm({ ...form, email: event.target.value })} placeholder="alex@example.com" autoComplete="email" /></label>
        <label>Password<input type="password" value={form.password} onChange={(event) => setForm({ ...form, password: event.target.value })} placeholder="Enter password" autoComplete="current-password" /></label>
        <button className="auth-submit" type="submit" disabled={busy}>{busy ? 'Signing in...' : 'Sign in'} <span>→</span></button>
        <p className="auth-switch">New to MindMotion? <Link to="/register">Create account</Link></p>
      </form>
    </AuthLayout>
  )
}
