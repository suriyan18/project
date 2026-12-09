import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { apiRequest } from '../api'
import MetricCard from '../components/MetricCard'
import RecentActivity from '../components/RecentActivity'
import TrendChart from '../components/TrendChart'

const categoryConfig = {
  Student: { icon: 'S', title: 'Student dashboard', subtitle: 'Study rhythm, focus and recovery', metrics: ['concentration', 'sleepHours', 'exerciseMinutes', 'wellbeing'] },
  Employee: { icon: 'E', title: 'Employee dashboard', subtitle: 'Work routine, breaks and sustainable energy', metrics: ['workingHours', 'breaks', 'energy', 'stress'] },
  Athlete: { icon: 'A', title: 'Athlete dashboard', subtitle: 'Training load, performance and recovery', metrics: ['trainingMinutes', 'exerciseMinutes', 'sleepHours', 'energy'] },
  Individual: { icon: 'I', title: 'Individual dashboard', subtitle: 'Daily habits, goals and personal wellbeing', metrics: ['hydrationLiters', 'exerciseMinutes', 'wellbeing', 'activeGoals'] },
}

const metricLabels = {
  concentration: ['Concentration', '', 'Focus'],
  sleepHours: ['Sleep', ' hrs', 'Rest'],
  exerciseMinutes: ['Exercise', ' min', 'Movement'],
  wellbeing: ['Wellbeing', '/10', 'Balance'],
  workingHours: ['Working time', ' hrs', 'Routine'],
  breaks: ['Daily breaks', '', 'Recovery'],
  energy: ['Energy', '/10', 'Vitality'],
  stress: ['Stress', '/10', 'Load'],
  trainingMinutes: ['Training', ' min', 'Performance'],
  hydrationLiters: ['Hydration', ' L', 'Daily care'],
  activeGoals: ['Active goals', '', 'Progress'],
}

export default function Dashboard({ user, onAuthenticated }) {
  const { category = 'student' } = useParams()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [cricketTraining, setCricketTraining] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  const categoryName = category.charAt(0).toUpperCase() + category.slice(1)
  const config = categoryConfig[categoryName] || categoryConfig.Individual
  const userCategories = user.categories || []

  useEffect(() => {
    let active = true
    const isAthlete = categoryName === 'Athlete'
    Promise.all([
      apiRequest(`/api/dashboard/${category.toLowerCase()}`),
      isAthlete ? apiRequest('/api/cricket-training/overview').catch(() => null) : Promise.resolve(null),
    ])
      .then(([result, trainingResult]) => {
        if (!active) return
        setData(result)
        setCricketTraining(trainingResult)
      })
      .catch((requestError) => { if (active) setError(requestError.message) })
      .finally(() => { if (active) setLoading(false) })
    return () => { active = false }
  }, [category, categoryName])

  const logout = async () => {
    try { await apiRequest('/api/auth/logout', { method: 'POST', body: '{}' }) } finally { onAuthenticated(null); navigate('/') }
  }

  const switchCategory = (name) => {
    setLoading(true)
    setData(null)
    setError('')
    navigate(`/dashboard/${name.toLowerCase()}`)
  }

  return (
    <main className="dashboard-page">
      <aside className="dashboard-sidebar">
        <Link className="brand dashboard-brand" to="/"><span className="brand-mark">M</span><span>MindMotion <b>AI</b></span></Link>
        <div className="dashboard-nav-label">Dashboards</div>
        <nav className="dashboard-nav">
          {userCategories.map((name) => <button type="button" key={name} className={categoryName === name ? 'active' : ''} onClick={() => switchCategory(name)}><span>{categoryConfig[name]?.icon || 'I'}</span>{name}</button>)}
        </nav>
        <Link className="sidebar-profile" to="/tracking"><span>+</span><div><strong>Daily tracking</strong><small>Habits and check-in</small></div></Link>
        <Link className="sidebar-profile" to="/profile"><span>{user.fullName.charAt(0).toUpperCase()}</span><div><strong>{user.fullName}</strong><small>View profile</small></div></Link>
        <Link className="sidebar-profile" to="/sports"><span>P</span><div><strong>Physical & cricket</strong><small>Activities and matches</small></div></Link>
        <Link className="sidebar-profile" to="/cricket-training"><span>N</span><div><strong>Cricket neuro-training</strong><small>Personalised skill &amp; focus plan</small></div></Link>
        <Link className="sidebar-profile" to="/insights"><span>AI</span><div><strong>AI insights</strong><small>Trends and recommendations</small></div></Link>
        <Link className="sidebar-profile" to="/reports"><span>R</span><div><strong>Progress reports</strong><small>Daily, weekly and monthly</small></div></Link>
        <button type="button" className="logout-button" onClick={logout}>Log out <span>→</span></button>
      </aside>

      <section className="dashboard-content">
        <header className="dashboard-header">
          <div><span className="section-kicker">Personal overview</span><h1>{config.title}</h1><p>{config.subtitle}</p></div>
          <div className="dashboard-category-switch">
            {userCategories.map((name) => <button type="button" key={name} className={categoryName === name ? 'active' : ''} onClick={() => switchCategory(name)}>{name}</button>)}
          </div>
        </header>

        {loading && <div className="dashboard-state"><span className="state-spinner" />Loading your {categoryName.toLowerCase()} data...</div>}
        {!loading && error && <div className="dashboard-state error-state"><strong>Unable to load this dashboard</strong><p>{error}</p><button type="button" onClick={() => navigate('/profile')}>Open profile</button></div>}

        {!loading && !error && data && (
          <>
            <section className="metric-grid">
              {config.metrics.map((key) => {
                const [label, unit, icon] = metricLabels[key]
                return <MetricCard key={key} label={label} unit={unit} value={data.summary[key]} icon={icon.slice(0, 1)} />
              })}
            </section>

            <div className="dashboard-grid">
              <TrendChart data={data.checkIns} title="Mood and wellbeing trend" dataKey="mood" />
              <RecentActivity
                items={categoryName === 'Athlete'
                  ? (data.cricketMatches || []).map((match) => ({
                      metric_name: `${match.opponent} · ${match.format}`,
                      sport: 'Cricket',
                      record_date: match.match_date,
                      metric_value: `${match.runs ?? '—'} runs`,
                    }))
                  : data.activities}
                type={categoryName === 'Athlete' ? 'sport' : 'activity'}
              />
            </div>

            <section className="goal-strip">
              <div><span className="section-kicker">Primary goal</span><h3>{user.profile?.primaryGoal || 'Set a personal goal in your profile'}</h3></div>
              <Link to="/profile">Manage goals →</Link>
            </section>

            {categoryName === 'Athlete' && cricketTraining && (
              <section className="athlete-neuro-section" aria-label="Neuroplasticity-Based Cricket Training and Personalised Advice">
                <div className="athlete-neuro-header">
                  <div>
                    <span className="section-kicker">Neuroplasticity-based cricket training</span>
                    <h2>Personalised Cricket Advice &amp; Motor-Learning Plan</h2>
                    <p>{cricketTraining.personalizedFeedback.summary}</p>
                  </div>
                  <Link className="athlete-neuro-cta" to="/cricket-training">Open Cricket Training Hub →</Link>
                </div>

                <div className="athlete-neuro-pills">
                  <span>{cricketTraining.profile.role}</span>
                  <span>{cricketTraining.profile.battingHandedness}</span>
                  <span>Bowling: {cricketTraining.profile.bowlingArm}</span>
                  <span>{cricketTraining.profile.experienceLevel}</span>
                  <span>{cricketTraining.profile.preferredFormat}</span>
                </div>

                <div className="athlete-neuro-kpis">
                  <article><span>Daily practice</span><strong>{cricketTraining.dailyPractice.totalMinutes} min</strong><small>{cricketTraining.dailyPractice.adjustmentNote}</small></article>
                  <article><span>Difficulty level</span><strong>{cricketTraining.difficulty.level}</strong><small>{cricketTraining.difficulty.rationale}</small></article>
                  <article><span>Weekly progress</span><strong>{cricketTraining.weeklyProgress.adherencePct}%</strong><small>{cricketTraining.weeklyProgress.totalMinutes} / {cricketTraining.weeklyProgress.weeklyTargetMinutes} min</small></article>
                  <article><span>Sessions this week</span><strong>{cricketTraining.weeklyProgress.sessionsCompleted}</strong><small>{cricketTraining.weeklyProgress.totalImageryMinutes} min mental imagery</small></article>
                </div>

                <div className="athlete-neuro-grid">
                  <div className="athlete-neuro-card">
                    <h3>Identified improvement areas</h3>
                    <ul>
                      {cricketTraining.improvementAreas.slice(0, 4).map((area) => (
                        <li key={area.key}>
                          <strong>{area.title} ({area.priority})</strong>
                          <span>{area.evidence}</span>
                        </li>
                      ))}
                    </ul>
                  </div>

                  <div className="athlete-neuro-card">
                    <h3>Recommended neuro-motor exercises</h3>
                    <ul>
                      {cricketTraining.recommendedExercises.map((exercise) => (
                        <li key={exercise.id}>
                          <strong>{exercise.title} · {exercise.targetMinutes} min</strong>
                          <span>{exercise.domain} — {exercise.handednessAdaptation}</span>
                        </li>
                      ))}
                    </ul>
                  </div>
                </div>
              </section>
            )}
          </>
        )}
      </section>
    </main>
  )
}
