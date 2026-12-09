import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import AuthLayout from '../components/AuthLayout'
import { apiRequest } from '../api'

const choices = ['Student', 'Employee', 'Athlete', 'Individual']

export default function Register({ onAuthenticated }) {
  const navigate = useNavigate()
  const [form, setForm] = useState({ fullName: '', email: '', password: '', confirmPassword: '', categories: [] })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const update = (event) => setForm({ ...form, [event.target.name]: event.target.value })
  const toggleCategory = (category) => setForm((current) => ({
    ...current,
    categories: current.categories.includes(category)
      ? current.categories.filter((item) => item !== category)
      : [...current.categories, category],
  }))

  const submit = async (event) => {
    event.preventDefault()
    setError('')
    if (!form.fullName.trim() || form.fullName.trim().length < 2) return setError('Enter your full name.')
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(form.email)) return setError('Enter a valid email address.')
    if (form.password.length < 8) return setError('Password must be at least 8 characters.')
    if (form.password !== form.confirmPassword) return setError('Passwords do not match.')
    if (!form.categories.length) return setError('Select at least one category.')

    setBusy(true)
    try {
      const data = await apiRequest('/api/auth/register', { method: 'POST', body: JSON.stringify(form) })
      onAuthenticated(data.user)
      navigate(`/dashboard/${data.user.categories?.[0]?.toLowerCase() || 'individual'}`)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthLayout eyebrow="Create your account" title="Begin with where you are." subtitle="Choose one or more categories to personalise your MindMotion experience.">
      <form className="auth-form" onSubmit={submit} noValidate>
        {error && <div className="form-error" role="alert">{error}</div>}
        <label>Full name<input name="fullName" value={form.fullName} onChange={update} placeholder="Alex Morgan" autoComplete="name" /></label>
        <label>Email address<input name="email" type="email" value={form.email} onChange={update} placeholder="alex@example.com" autoComplete="email" /></label>
        <div className="form-row">
          <label>Password<input name="password" type="password" value={form.password} onChange={update} placeholder="8+ characters" autoComplete="new-password" /></label>
          <label>Confirm password<input name="confirmPassword" type="password" value={form.confirmPassword} onChange={update} placeholder="Repeat password" autoComplete="new-password" /></label>
        </div>
        <fieldset>
          <legend>I identify as</legend>
          <div className="category-options">
            {choices.map((choice) => (
              <button type="button" className={form.categories.includes(choice) ? 'selected' : ''} aria-pressed={form.categories.includes(choice)} onClick={() => toggleCategory(choice)} key={choice}>{choice}</button>
            ))}
          </div>
        </fieldset>
        <button className="auth-submit" type="submit" disabled={busy}>{busy ? 'Creating account...' : 'Create account'} <span>→</span></button>
        <p className="auth-switch">Already have an account? <Link to="/login">Sign in</Link></p>
      </form>
    </AuthLayout>
  )
}
