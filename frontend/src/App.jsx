import { useEffect, useState } from 'react'
import { BrowserRouter, Link, Navigate, Route, Routes } from 'react-router-dom'
import './App.css'
import { apiRequest } from './api'
import ProtectedRoute from './components/ProtectedRoute'
import Dashboard from './pages/Dashboard'
import Login from './pages/Login'
import Profile from './pages/Profile'
import Register from './pages/Register'
import Tracking from './pages/Tracking'
import Sports from './pages/Sports'
import Insights from './pages/Insights'
import NeuroCricketTraining from './pages/NeuroCricketTraining'
import Reports from './pages/Reports'

const categories = [
  { name: 'Students', icon: '01', text: 'Build focus, study rhythms and healthy daily habits.' },
  { name: 'Employees', icon: '02', text: 'Balance workload, recovery and sustained energy.' },
  { name: 'Athletes', icon: '03', text: 'Track training, sport performance and recovery.' },
  { name: 'General', icon: '04', text: 'Understand wellbeing patterns and make progress.' },
]

function LandingPage() {
  const [health, setHealth] = useState(null)

  useEffect(() => {
    fetch('/api/health', { credentials: 'include' })
      .then((response) => response.json())
      .then(setHealth)
      .catch(() => setHealth({ status: 'degraded', database: 'unavailable' }))
  }, [])

  return (
    <main>
      <nav className="nav-shell" aria-label="Primary navigation">
        <Link className="brand" to="/" aria-label="MindMotion AI home"><span className="brand-mark">M</span><span>MindMotion <b>AI</b></span></Link>
        <div className="nav-links"><a href="#platform">Platform</a><a href="#categories">For you</a><a href="#insights">Insights</a></div>
        <Link className="nav-action" to="/register">Get started</Link>
      </nav>

      <section className="hero" id="top">
        <div className="hero-copy">
          <div className="eyebrow"><span /> Integrated wellbeing intelligence</div>
          <h1>Move better.<br /><em>Live stronger.</em></h1>
          <p>MindMotion AI brings mental wellbeing, daily habits and physical performance into one clear, personalised picture.</p>
          <div className="hero-actions"><Link className="primary-button" to="/register">Explore your dashboard <span>↗</span></Link><a className="text-link" href="#platform">Discover the platform</a></div>
        </div>
        <div className="hero-visual" aria-label="MindMotion wellbeing overview">
          <div className="orb orb-one" /><div className="orb orb-two" />
          <div className="wellbeing-card">
            <div className="card-heading"><span>Weekly wellbeing</span><span className="trend">+12%</span></div>
            <div className="score-row"><strong>82</strong><div><span>Wellbeing score</span><small>Building steadily</small></div></div>
            <div className="chart-bars" aria-hidden="true">{[44, 58, 52, 68, 62, 76, 82].map((height, index) => <span key={index} style={{ height: `${height}%` }} />)}</div>
            <div className="chart-days"><span>M</span><span>T</span><span>W</span><span>T</span><span>F</span><span>S</span><span>S</span></div>
          </div>
          <div className="habit-card"><span className="habit-icon">✓</span><div><b>7 day streak</b><small>Habits completed</small></div></div>
        </div>
      </section>

      <section className="status-strip" id="platform">
        <div><strong>One account</strong><span>Multiple life roles</span></div><div><strong>Daily insights</strong><span>From your own patterns</span></div><div><strong>Private by design</strong><span>User-level data control</span></div>
        <div className={`api-status ${health?.status === 'ready' ? 'online' : ''}`}><span /> API: {health?.status === 'ready' ? 'Connected' : 'Checking'}</div>
      </section>

      <section className="categories" id="categories">
        <div className="section-heading"><div><span className="section-kicker">Designed around you</span><h2>One platform.<br />Four perspectives.</h2></div><p>Choose every category that fits your life. MindMotion adapts the experience without forcing you into one role.</p></div>
        <div className="category-grid">{categories.map((category) => <article className="category-card" key={category.name}><span className="category-number">{category.icon}</span><h3>{category.name}</h3><p>{category.text}</p><span className="card-arrow">→</span></article>)}</div>
      </section>

      <section className="insight-banner" id="insights"><div><span className="section-kicker light">From information to action</span><h2>Understand patterns.<br />Take the next step.</h2></div><p>MindMotion learns from the data you choose to record and compares transparent rule-based guidance with machine-learning insights.</p></section>
    </main>
  )
}

function App() {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    apiRequest('/api/auth/me').then((data) => setUser(data.user)).catch(() => setUser(null)).finally(() => setLoading(false))
  }, [])

  const defaultCategory = user?.categories?.[0]

  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/login" element={user ? <Navigate to={defaultCategory ? `/dashboard/${defaultCategory.toLowerCase()}` : '/profile'} replace /> : <Login onAuthenticated={setUser} />} />
        <Route path="/register" element={user ? <Navigate to={defaultCategory ? `/dashboard/${defaultCategory.toLowerCase()}` : '/profile'} replace /> : <Register onAuthenticated={setUser} />} />
        <Route path="/profile" element={<ProtectedRoute user={user} loading={loading}><Profile user={user} onAuthenticated={setUser} /></ProtectedRoute>} />
        <Route path="/dashboard/:category" element={<ProtectedRoute user={user} loading={loading}><Dashboard user={user} onAuthenticated={setUser} /></ProtectedRoute>} />
        <Route path="/tracking" element={<ProtectedRoute user={user} loading={loading}><Tracking user={user} onAuthenticated={setUser} /></ProtectedRoute>} />
        <Route path="/sports" element={<ProtectedRoute user={user} loading={loading}><Sports user={user} onAuthenticated={setUser} /></ProtectedRoute>} />
        <Route path="/cricket-training" element={<ProtectedRoute user={user} loading={loading}><NeuroCricketTraining user={user} onAuthenticated={setUser} /></ProtectedRoute>} />
        <Route path="/insights" element={<ProtectedRoute user={user} loading={loading}><Insights user={user} onAuthenticated={setUser} /></ProtectedRoute>} />
        <Route path="/reports" element={<ProtectedRoute user={user} loading={loading}><Reports user={user} onAuthenticated={setUser} /></ProtectedRoute>} />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </BrowserRouter>
  )
}

export default App
