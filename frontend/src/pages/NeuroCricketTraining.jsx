import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { apiRequest } from '../api'
import './NeuroCricketTraining.css'

const today = new Date().toISOString().slice(0, 10)

const goalPresets = {
  Batter: [
    'Rotate strike against spin and reduce dot balls',
    'Improve late visual cue reading against high pace',
    'Maintain composure during powerplay and chase overs',
  ],
  Bowler: [
    'Improve channel landing accuracy above 70%',
    'Reduce wides and no-balls under pressure overs',
    'Build sharper tactical variation across batter handedness',
  ],
  'All-rounder': [
    'Switch focus cleanly between bowling spells and batting',
    'Maintain consistent strike rotation and economy rate',
    'Balance dual-discipline training load without fatigue',
  ],
}

const emptySessionForm = {
  id: null,
  sessionDate: today,
  cricketFormat: 'T20',
  sessionFocus: 'All-round',
  durationMinutes: '55',
  difficultyLevel: 'Progressive',
  battingBallsFaced: '',
  battingRunsScored: '',
  battingDotBalls: '',
  battingMistimedShots: '',
  bowlingBallsBowled: '',
  bowlingTargetHits: '',
  bowlingExtras: '',
  reactionScore: '7',
  focusRating: '7',
  imageryMinutes: '8',
  bilateralDrillCompleted: true,
  variablePracticeUsed: true,
  exercisesCompleted: [],
  perceivedEffort: '6',
  confidenceAfter: '7',
  selfReflection: '',
}

export default function NeuroCricketTraining({ user, onAuthenticated }) {
  const navigate = useNavigate()
  const [tab, setTab] = useState('overview')
  const [domainFilter, setDomainFilter] = useState('All')
  const [overview, setOverview] = useState(null)
  const [sessions, setSessions] = useState([])
  const [profileForm, setProfileForm] = useState({
    role: 'Batter',
    battingHandedness: 'Right-handed',
    bowlingArm: 'Not applicable',
    battingStyle: '',
    bowlingStyle: '',
    experienceLevel: 'Club / School',
    experienceYears: '',
    preferredFormat: 'T20',
    trainingGoal: '',
    dailyTargetMinutes: '55',
    focusAreas: '',
  })
  const [sessionForm, setSessionForm] = useState(emptySessionForm)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [message, setMessage] = useState('')

  const syncFromOverview = (data, sessionList) => {
    setOverview(data)
    setSessions(sessionList || data.recentSessions || [])
    if (data?.profile) {
      setProfileForm({
        role: data.profile.role || 'Batter',
        battingHandedness: data.profile.battingHandedness || 'Right-handed',
        bowlingArm: data.profile.bowlingArm || (data.profile.role === 'Batter' ? 'Not applicable' : 'Right-arm'),
        battingStyle: data.profile.battingStyle || '',
        bowlingStyle: data.profile.bowlingStyle || '',
        experienceLevel: data.profile.experienceLevel || 'Club / School',
        experienceYears: data.profile.experienceYears ?? '',
        preferredFormat: data.profile.preferredFormat || 'T20',
        trainingGoal: data.profile.trainingGoal || '',
        dailyTargetMinutes: data.profile.dailyTargetMinutes ?? String(data.dailyPractice?.totalMinutes || 55),
        focusAreas: data.profile.focusAreas || '',
      })
    }
  }

  const loadData = async () => {
    setLoading(true)
    setError('')
    try {
      const [overviewData, sessionData] = await Promise.all([
        apiRequest('/api/cricket-training/overview'),
        apiRequest('/api/cricket-training/sessions'),
      ])
      syncFromOverview(overviewData, sessionData.entries)
    } catch (requestError) {
      setError(requestError.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    let active = true
    Promise.all([
      apiRequest('/api/cricket-training/overview'),
      apiRequest('/api/cricket-training/sessions'),
    ])
      .then(([overviewData, sessionData]) => {
        if (active) syncFromOverview(overviewData, sessionData.entries)
      })
      .catch((requestError) => {
        if (active) setError(requestError.message)
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [])

  const saveProfile = async (event) => {
    event.preventDefault()
    setError('')
    setMessage('')
    try {
      await apiRequest('/api/cricket-training/profile', {
        method: 'PUT',
        body: JSON.stringify(profileForm),
      })
      setMessage('Cricket profile and neuro-training preferences saved.')
      await loadData()
      setTab('overview')
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  const saveSession = async (event) => {
    event.preventDefault()
    setError('')
    setMessage('')
    try {
      await apiRequest('/api/cricket-training/sessions', {
        method: 'POST',
        body: JSON.stringify(sessionForm),
      })
      setMessage(sessionForm.id ? 'Training session updated.' : 'Training session and reflection logged.')
      setSessionForm({
        ...emptySessionForm,
        cricketFormat: overview?.profile?.preferredFormat === 'Multi-format' ? 'Practice' : (overview?.profile?.preferredFormat || 'T20'),
        difficultyLevel: overview?.difficulty?.level || 'Progressive',
      })
      await loadData()
      setTab('overview')
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  const editSession = (entry) => {
    setSessionForm({
      id: entry.id,
      sessionDate: entry.session_date,
      cricketFormat: entry.cricket_format || 'Practice',
      sessionFocus: entry.session_focus || 'All-round',
      durationMinutes: entry.duration_minutes ?? '',
      difficultyLevel: entry.difficulty_level || 'Progressive',
      battingBallsFaced: entry.batting_balls_faced ?? '',
      battingRunsScored: entry.batting_runs_scored ?? '',
      battingDotBalls: entry.batting_dot_balls ?? '',
      battingMistimedShots: entry.batting_mistimed_shots ?? '',
      bowlingBallsBowled: entry.bowling_balls_bowled ?? '',
      bowlingTargetHits: entry.bowling_target_hits ?? '',
      bowlingExtras: entry.bowling_extras ?? '',
      reactionScore: entry.reaction_score ?? '',
      focusRating: entry.focus_rating ?? '',
      imageryMinutes: entry.imagery_minutes ?? '',
      bilateralDrillCompleted: Boolean(entry.bilateral_drill_completed),
      variablePracticeUsed: Boolean(entry.variable_practice_used),
      exercisesCompleted: entry.exercises_completed || [],
      perceivedEffort: entry.perceived_effort ?? '',
      confidenceAfter: entry.confidence_after ?? '',
      selfReflection: entry.self_reflection || '',
    })
    setTab('log')
  }

  const deleteSession = async (sessionId) => {
    if (!window.confirm('Delete this training session?')) return
    setError('')
    setMessage('')
    try {
      await apiRequest(`/api/cricket-training/sessions/${sessionId}`, { method: 'DELETE', body: '{}' })
      setMessage('Training session deleted.')
      await loadData()
    } catch (requestError) {
      setError(requestError.message)
    }
  }

  const toggleExerciseCheck = (title) => {
    setSessionForm((current) => ({
      ...current,
      exercisesCompleted: current.exercisesCompleted.includes(title)
        ? current.exercisesCompleted.filter((item) => item !== title)
        : [...current.exercisesCompleted, title],
    }))
  }

  const logout = async () => {
    try {
      await apiRequest('/api/auth/logout', { method: 'POST', body: '{}' })
    } finally {
      onAuthenticated(null)
      navigate('/')
    }
  }

  const profile = overview?.profile
  const exercises = overview?.recommendedExercises || []
  const filteredExercises =
    domainFilter === 'All' ? exercises : exercises.filter((item) => item.domain === domainFilter)
  const athleteRoute = user?.categories?.includes('Athlete')
    ? '/dashboard/athlete'
    : `/dashboard/${(user?.categories?.[0] || 'individual').toLowerCase()}`

  return (
    <main className="neuro-cricket-page">
      <aside className="dashboard-sidebar">
        <Link className="brand dashboard-brand" to="/">
          <span className="brand-mark">M</span>
          <span>MindMotion <b>AI</b></span>
        </Link>
        <div className="dashboard-nav-label">Cricket Neuro-Training</div>
        <nav className="neuro-nav">
          <button type="button" className={tab === 'overview' ? 'active' : ''} onClick={() => setTab('overview')}>
            <span>N</span>Training plan
          </button>
          <button type="button" className={tab === 'profile' ? 'active' : ''} onClick={() => setTab('profile')}>
            <span>P</span>Player profile
          </button>
          <button type="button" className={tab === 'log' ? 'active' : ''} onClick={() => setTab('log')}>
            <span>L</span>Log &amp; reflect
          </button>
          <Link to={athleteRoute}><span>A</span>Athlete dashboard</Link>
          <Link to="/sports"><span>C</span>Matches &amp; fitness</Link>
          <Link to="/insights"><span>AI</span>AI insights</Link>
        </nav>
        <button type="button" className="logout-button" onClick={logout}>Log out <span>→</span></button>
      </aside>

      <section className="neuro-content">
        <header className="neuro-header">
          <div>
            <span className="section-kicker">Motor learning &amp; cognitive skill lab</span>
            <h1>Neuroplasticity Cricket Training</h1>
            <p>Personalised, evidence-informed cricket training based on your handedness, role, match stats, and reflections.</p>
          </div>
          <div className="neuro-tabs">
            <button type="button" className={tab === 'overview' ? 'active' : ''} onClick={() => setTab('overview')}>Training plan</button>
            <button type="button" className={tab === 'profile' ? 'active' : ''} onClick={() => setTab('profile')}>Player profile</button>
            <button type="button" className={tab === 'log' ? 'active' : ''} onClick={() => setTab('log')}>Log session</button>
          </div>
        </header>

        {error && <div className="form-error" role="alert">{error}</div>}
        {message && <div className="form-success" role="status">{message}</div>}

        {loading && <div className="dashboard-state"><span className="state-spinner" />Analysing your cricket profile and training history...</div>}

        {!loading && overview && (
          <>
            <section className="neuro-profile-strip">
              <div className="neuro-pill-row">
                <span className="neuro-pill">{profile.role}</span>
                <span className="neuro-pill">{profile.battingHandedness}</span>
                <span className="neuro-pill">Bowling: {profile.bowlingArm}</span>
                <span className="neuro-pill navy">{profile.experienceLevel}</span>
                <span className="neuro-pill navy">{profile.preferredFormat}</span>
              </div>
              <button type="button" className="neuro-chip" onClick={() => setTab('profile')}>
                {profile.configured ? 'Edit cricket profile →' : 'Complete cricket profile →'}
              </button>
            </section>

            <section className="neuro-summary-grid">
              <article className="neuro-summary-card">
                <span>Daily practice duration</span>
                <strong>{overview.dailyPractice.totalMinutes} min</strong>
                <small>{overview.dailyPractice.adjustmentNote}</small>
              </article>
              <article className="neuro-summary-card">
                <span>Difficulty level</span>
                <strong>{overview.difficulty.level}</strong>
                <small>{overview.difficulty.rationale}</small>
              </article>
              <article className="neuro-summary-card">
                <span>Weekly progress</span>
                <strong>{overview.weeklyProgress.adherencePct}%</strong>
                <small>{overview.weeklyProgress.totalMinutes} / {overview.weeklyProgress.weeklyTargetMinutes} min · {overview.weeklyProgress.sessionsCompleted} sessions</small>
              </article>
              <article className="neuro-summary-card">
                <span>Focus &amp; reaction</span>
                <strong>
                  {overview.performanceSummary.training.averageFocusRating ?? '—'} / {overview.performanceSummary.training.averageReactionScore ?? '—'}
                </strong>
                <small>Avg focus (/10) · Avg reaction (/10)</small>
              </article>
            </section>

            {tab === 'overview' && (
              <>
                <section className="neuro-feedback-banner">
                  <span>Personalised training feedback</span>
                  <h2>{overview.personalizedFeedback.headline}</h2>
                  <p>{overview.personalizedFeedback.summary}</p>
                  <div className="neuro-feedback-safety">{overview.personalizedFeedback.safetyPrinciple}</div>
                </section>

                <div className="neuro-two-col">
                  <section className="neuro-panel">
                    <div className="neuro-panel-header">
                      <div>
                        <span>7-day progress</span>
                        <h3>Weekly training &amp; cognitive consistency</h3>
                      </div>
                      <span className="neuro-pill">{overview.weeklyProgress.totalImageryMinutes} min imagery</span>
                    </div>
                    <div className="neuro-progress-bar-wrap">
                      <div className="neuro-progress-bar-track">
                        <div className="neuro-progress-bar-fill" style={{ width: `${overview.weeklyProgress.adherencePct}%` }} />
                      </div>
                    </div>
                    <div className="neuro-chart-box">
                      <ResponsiveContainer width="100%" height="100%">
                        <BarChart data={overview.weeklyProgress.dailySeries}>
                          <CartesianGrid stroke="#edf2f1" vertical={false} />
                          <XAxis dataKey="label" tick={{ fill: '#7b8997', fontSize: 11 }} />
                          <YAxis tick={{ fill: '#7b8997', fontSize: 11 }} />
                          <Tooltip />
                          <Bar dataKey="minutes" name="Practice min" fill="#0e9b95" radius={[4, 4, 0, 0]} />
                        </BarChart>
                      </ResponsiveContainer>
                    </div>
                    <div className="neuro-mini-stats">
                      <div><span>Bilateral drills</span><strong>{overview.weeklyProgress.bilateralSessions}</strong></div>
                      <div><span>Variable blocks</span><strong>{overview.weeklyProgress.variablePracticeSessions}</strong></div>
                      <div><span>Focus delta</span><strong>{overview.weeklyProgress.focusDelta !== null ? `${overview.weeklyProgress.focusDelta > 0 ? '+' : ''}${overview.weeklyProgress.focusDelta}` : '—'}</strong></div>
                      <div><span>Reaction delta</span><strong>{overview.weeklyProgress.reactionDelta !== null ? `${overview.weeklyProgress.reactionDelta > 0 ? '+' : ''}${overview.weeklyProgress.reactionDelta}` : '—'}</strong></div>
                    </div>
                  </section>

                  <section className="neuro-panel">
                    <div className="neuro-panel-header">
                      <div>
                        <span>Daily session blueprint</span>
                        <h3>{overview.dailyPractice.totalMinutes}-minute structured plan</h3>
                      </div>
                    </div>
                    <div className="neuro-phase-list">
                      {overview.dailyPractice.breakdown.map((phase) => (
                        <div className="neuro-phase-item" key={phase.phase}>
                          <span>{phase.phase}</span>
                          <strong>{phase.minutes} min</strong>
                        </div>
                      ))}
                    </div>
                    <div className="neuro-mini-stats">
                      <div><span>Match runs</span><strong>{overview.performanceSummary.batting.totalRuns}</strong></div>
                      <div><span>Strike rate</span><strong>{overview.performanceSummary.batting.matchStrikeRate ?? '—'}</strong></div>
                      <div><span>Wickets</span><strong>{overview.performanceSummary.bowling.totalWickets}</strong></div>
                      <div><span>Target acc.</span><strong>{overview.performanceSummary.bowling.targetAccuracyPct !== null ? `${overview.performanceSummary.bowling.targetAccuracyPct}%` : '—'}</strong></div>
                    </div>
                  </section>
                </div>

                <section className="neuro-panel">
                  <div className="neuro-panel-header">
                    <div>
                      <span>Diagnostic findings</span>
                      <h3>Identified improvement areas</h3>
                    </div>
                  </div>
                  <div className="neuro-areas-grid">
                    {overview.improvementAreas.map((area) => (
                      <article className="neuro-area-card" key={area.key}>
                        <div className="neuro-area-top">
                          <span className={`priority-badge ${area.priority.toLowerCase()}`}>{area.priority} priority</span>
                          <span className="neuro-area-domain">{area.domain}</span>
                        </div>
                        <h4>{area.title}</h4>
                        <p>{area.evidence}</p>
                        <small>Next focus: {area.actionFocus}</small>
                      </article>
                    ))}
                  </div>
                </section>

                <section className="neuro-panel">
                  <div className="neuro-panel-header">
                    <div>
                      <span>Role &amp; handedness-tailored drills</span>
                      <h3>Recommended exercises for {profile.role}</h3>
                    </div>
                  </div>
                  <div className="domain-filter-row">
                    {['All', ...overview.domains].map((domain) => (
                      <button
                        type="button"
                        key={domain}
                        className={domainFilter === domain ? 'active' : ''}
                        onClick={() => setDomainFilter(domain)}
                      >
                        {domain}
                      </button>
                    ))}
                  </div>
                  <div className="neuro-exercise-grid">
                    {filteredExercises.map((exercise) => (
                      <article className="neuro-exercise-card" key={exercise.id}>
                        <div className="neuro-exercise-meta">
                          <span>{exercise.domain}</span>
                          <span>{exercise.targetMinutes} min · {exercise.difficulty}</span>
                        </div>
                        <h4>{exercise.title}</h4>
                        <p>{exercise.description}</p>
                        <div className="neuro-exercise-detail">
                          <strong>Style adaptation:</strong> {exercise.handednessAdaptation}
                        </div>
                        <div className="neuro-exercise-detail">
                          <strong>Why suggested:</strong> {exercise.reason}
                        </div>
                        <div className="neuro-exercise-detail">
                          <strong>Technique safety:</strong> {exercise.safetyNote}
                        </div>
                      </article>
                    ))}
                  </div>
                </section>

                <section className="neuro-panel">
                  <div className="neuro-panel-header">
                    <div>
                      <span>Scikit-learn analysis</span>
                      <h3>Trend slopes, K-Means states &amp; driver importance</h3>
                    </div>
                  </div>
                  <div className="neuro-ml-grid">
                    <div className="neuro-ml-card">
                      <strong>Chronological metric slopes</strong>
                      <p>Strike rate slope: {overview.mlAnalysis.trends.strikeRateSlope ?? 'Needs ≥ 3 matches'}</p>
                      <p>Economy slope: {overview.mlAnalysis.trends.economySlope ?? 'Needs ≥ 3 bowling matches'}</p>
                      <p>Focus slope: {overview.mlAnalysis.trends.focusSlope ?? 'Needs ≥ 3 sessions'}</p>
                      <p>Reaction slope: {overview.mlAnalysis.trends.reactionSlope ?? 'Needs ≥ 3 sessions'}</p>
                    </div>
                    <div className="neuro-ml-card">
                      <strong>K-Means training state clusters</strong>
                      {overview.mlAnalysis.clustering.status === 'explored' ? (
                        overview.mlAnalysis.clustering.clusters.map((cluster) => (
                          <p key={cluster.cluster}>
                            State {cluster.cluster} ({cluster.sessions} sessions): Focus {cluster.avgFocusRating ?? '—'}/10 · Confidence {cluster.avgConfidence ?? '—'}/10
                          </p>
                        ))
                      ) : (
                        <p>{overview.mlAnalysis.clustering.message}</p>
                      )}
                    </div>
                    <div className="neuro-ml-card">
                      <strong>Random Forest / Tree drivers</strong>
                      {overview.mlAnalysis.driverModel.status === 'evaluated' ? (
                        overview.mlAnalysis.driverModel.topDrivers.map((driver) => (
                          <p key={driver.feature}>{driver.feature}: {Math.round(driver.importance * 100)}% weight</p>
                        ))
                      ) : (
                        <p>{overview.mlAnalysis.driverModel.message}</p>
                      )}
                    </div>
                  </div>
                </section>

                <section className="neuro-disclaimer">{overview.disclaimer}</section>
              </>
            )}

            {tab === 'profile' && (
              <form className="neuro-panel" onSubmit={saveProfile}>
                <div className="neuro-panel-header">
                  <div>
                    <span>Player configuration</span>
                    <h3>Handedness, role, experience &amp; training goals</h3>
                  </div>
                </div>
                <div className="neuro-form-grid">
                  <label>
                    Player role
                    <select
                      value={profileForm.role}
                      onChange={(event) => {
                        const nextRole = event.target.value
                        setProfileForm((curr) => ({
                          ...curr,
                          role: nextRole,
                          bowlingArm: nextRole === 'Batter' ? curr.bowlingArm : (curr.bowlingArm === 'Not applicable' ? 'Right-arm' : curr.bowlingArm),
                        }))
                      }}
                    >
                      <option>Batter</option>
                      <option>Bowler</option>
                      <option>All-rounder</option>
                    </select>
                  </label>
                  <label>
                    Batting handedness
                    <select
                      value={profileForm.battingHandedness}
                      onChange={(event) => setProfileForm({ ...profileForm, battingHandedness: event.target.value })}
                    >
                      <option>Right-handed</option>
                      <option>Left-handed</option>
                      <option>Switch-hitter</option>
                    </select>
                  </label>
                  <label>
                    Bowling arm
                    <select
                      value={profileForm.bowlingArm}
                      onChange={(event) => setProfileForm({ ...profileForm, bowlingArm: event.target.value })}
                    >
                      <option>Right-arm</option>
                      <option>Left-arm</option>
                      <option>Ambidextrous</option>
                      <option>Not applicable</option>
                    </select>
                  </label>
                  <label>
                    Experience level
                    <select
                      value={profileForm.experienceLevel}
                      onChange={(event) => setProfileForm({ ...profileForm, experienceLevel: event.target.value })}
                    >
                      <option>Beginner</option>
                      <option>Club / School</option>
                      <option>Academy / County</option>
                      <option>Semi-Pro / Elite</option>
                    </select>
                  </label>
                  <label>
                    Years of cricket experience
                    <input
                      type="number"
                      min="0"
                      max="60"
                      value={profileForm.experienceYears}
                      onChange={(event) => setProfileForm({ ...profileForm, experienceYears: event.target.value })}
                      placeholder="e.g. 4"
                    />
                  </label>
                  <label>
                    Primary cricket format
                    <select
                      value={profileForm.preferredFormat}
                      onChange={(event) => setProfileForm({ ...profileForm, preferredFormat: event.target.value })}
                    >
                      <option>T20</option>
                      <option>ODI</option>
                      <option>Test</option>
                      <option>Multi-format</option>
                    </select>
                  </label>
                  <label>
                    Daily practice target (min)
                    <input
                      type="number"
                      min="15"
                      max="240"
                      value={profileForm.dailyTargetMinutes}
                      onChange={(event) => setProfileForm({ ...profileForm, dailyTargetMinutes: event.target.value })}
                      placeholder="55"
                    />
                  </label>
                  <label>
                    Batting style detail
                    <input
                      value={profileForm.battingStyle}
                      onChange={(event) => setProfileForm({ ...profileForm, battingStyle: event.target.value })}
                      placeholder="e.g. Top-order / Finisher"
                    />
                  </label>
                  <label>
                    Bowling style detail
                    <input
                      value={profileForm.bowlingStyle}
                      onChange={(event) => setProfileForm({ ...profileForm, bowlingStyle: event.target.value })}
                      placeholder="e.g. Medium-fast / Left-arm orthodox"
                    />
                  </label>
                </div>

                <label className="neuro-full-label" style={{ marginTop: 14 }}>
                  Training goal
                  <input
                    maxLength="255"
                    value={profileForm.trainingGoal}
                    onChange={(event) => setProfileForm({ ...profileForm, trainingGoal: event.target.value })}
                    placeholder="What specific cricket skill or cognitive habit do you want to strengthen?"
                  />
                </label>
                <div className="neuro-chip-row">
                  {(goalPresets[profileForm.role] || []).map((preset) => (
                    <button
                      type="button"
                      key={preset}
                      className="neuro-chip"
                      onClick={() => setProfileForm((curr) => ({ ...curr, trainingGoal: preset }))}
                    >
                      + {preset}
                    </button>
                  ))}
                </div>

                <label className="neuro-full-label" style={{ marginTop: 14 }}>
                  Focus areas &amp; notes
                  <input
                    maxLength="500"
                    value={profileForm.focusAreas}
                    onChange={(event) => setProfileForm({ ...profileForm, focusAreas: event.target.value })}
                    placeholder="e.g. Playing spin early, yorker execution, pre-ball focus"
                  />
                </label>

                <button type="submit" className="auth-submit neuro-submit-btn">Save cricket profile <span>→</span></button>
              </form>
            )}

            {tab === 'log' && (
              <>
                <form className="neuro-panel" onSubmit={saveSession}>
                  <div className="neuro-panel-header">
                    <div>
                      <span>Session &amp; reflection tracking</span>
                      <h3>{sessionForm.id ? 'Edit training session' : 'Log cricket training & neuro-cognitive reflection'}</h3>
                    </div>
                  </div>
                  <div className="neuro-form-grid">
                    <label>
                      Session date
                      <input type="date" max={today} value={sessionForm.sessionDate} onChange={(event) => setSessionForm({ ...sessionForm, sessionDate: event.target.value })} />
                    </label>
                    <label>
                      Cricket format
                      <select value={sessionForm.cricketFormat} onChange={(event) => setSessionForm({ ...sessionForm, cricketFormat: event.target.value })}>
                        <option>T20</option>
                        <option>ODI</option>
                        <option>Test</option>
                        <option>Practice</option>
                        <option>Other</option>
                      </select>
                    </label>
                    <label>
                      Session focus
                      <select value={sessionForm.sessionFocus} onChange={(event) => setSessionForm({ ...sessionForm, sessionFocus: event.target.value })}>
                        <option>Batting</option>
                        <option>Bowling</option>
                        <option>All-round</option>
                        <option>Fielding &amp; Reflexes</option>
                        <option>Mental &amp; Focus</option>
                      </select>
                    </label>
                    <label>
                      Duration (minutes)
                      <input type="number" min="5" max="360" value={sessionForm.durationMinutes} onChange={(event) => setSessionForm({ ...sessionForm, durationMinutes: event.target.value })} required />
                    </label>
                    <label>
                      Difficulty level
                      <select value={sessionForm.difficultyLevel} onChange={(event) => setSessionForm({ ...sessionForm, difficultyLevel: event.target.value })}>
                        <option>Foundation</option>
                        <option>Progressive</option>
                        <option>High-Pressure</option>
                      </select>
                    </label>
                    <label>
                      Mental imagery (minutes)
                      <input type="number" min="0" max="120" value={sessionForm.imageryMinutes} onChange={(event) => setSessionForm({ ...sessionForm, imageryMinutes: event.target.value })} />
                    </label>
                  </div>

                  <h4 className="neuro-section-sub">Batting &amp; bowling training inputs</h4>
                  <div className="neuro-form-grid">
                    <label>Balls faced <input type="number" min="0" max="1000" value={sessionForm.battingBallsFaced} onChange={(event) => setSessionForm({ ...sessionForm, battingBallsFaced: event.target.value })} /></label>
                    <label>Runs scored <input type="number" min="0" max="1000" value={sessionForm.battingRunsScored} onChange={(event) => setSessionForm({ ...sessionForm, battingRunsScored: event.target.value })} /></label>
                    <label>Dot balls <input type="number" min="0" max="1000" value={sessionForm.battingDotBalls} onChange={(event) => setSessionForm({ ...sessionForm, battingDotBalls: event.target.value })} /></label>
                    <label>Mistimed shots <input type="number" min="0" max="1000" value={sessionForm.battingMistimedShots} onChange={(event) => setSessionForm({ ...sessionForm, battingMistimedShots: event.target.value })} /></label>
                    <label>Balls bowled <input type="number" min="0" max="600" value={sessionForm.bowlingBallsBowled} onChange={(event) => setSessionForm({ ...sessionForm, bowlingBallsBowled: event.target.value })} /></label>
                    <label>Target-zone hits <input type="number" min="0" max="600" value={sessionForm.bowlingTargetHits} onChange={(event) => setSessionForm({ ...sessionForm, bowlingTargetHits: event.target.value })} /></label>
                    <label>Extras (wides/no-balls) <input type="number" min="0" max="300" value={sessionForm.bowlingExtras} onChange={(event) => setSessionForm({ ...sessionForm, bowlingExtras: event.target.value })} /></label>
                  </div>

                  <h4 className="neuro-section-sub">Cognitive &amp; motor-learning ratings (1–10)</h4>
                  <div className="neuro-form-grid">
                    <label>Reaction &amp; decision (1–10) <input type="number" min="1" max="10" value={sessionForm.reactionScore} onChange={(event) => setSessionForm({ ...sessionForm, reactionScore: event.target.value })} /></label>
                    <label>Focus &amp; concentration (1–10) <input type="number" min="1" max="10" value={sessionForm.focusRating} onChange={(event) => setSessionForm({ ...sessionForm, focusRating: event.target.value })} /></label>
                    <label>Perceived effort (1–10) <input type="number" min="1" max="10" value={sessionForm.perceivedEffort} onChange={(event) => setSessionForm({ ...sessionForm, perceivedEffort: event.target.value })} /></label>
                    <label>Confidence after session (1–10) <input type="number" min="1" max="10" value={sessionForm.confidenceAfter} onChange={(event) => setSessionForm({ ...sessionForm, confidenceAfter: event.target.value })} /></label>
                  </div>

                  <div className="neuro-checkbox-row">
                    <label className="neuro-checkbox">
                      <input type="checkbox" checked={sessionForm.bilateralDrillCompleted} onChange={(event) => setSessionForm({ ...sessionForm, bilateralDrillCompleted: event.target.checked })} />
                      Completed bilateral coordination warm-up
                    </label>
                    <label className="neuro-checkbox">
                      <input type="checkbox" checked={sessionForm.variablePracticeUsed} onChange={(event) => setSessionForm({ ...sessionForm, variablePracticeUsed: event.target.checked })} />
                      Used variable / interleaved practice (varied deliveries or targets)
                    </label>
                  </div>

                  {exercises.length > 0 && (
                    <>
                      <h4 className="neuro-section-sub">Recommended exercises completed</h4>
                      <div className="neuro-checklist-grid">
                        {exercises.map((exercise) => (
                          <label className="neuro-checkbox" key={exercise.id}>
                            <input
                              type="checkbox"
                              checked={sessionForm.exercisesCompleted.includes(exercise.title)}
                              onChange={() => toggleExerciseCheck(exercise.title)}
                            />
                            {exercise.title}
                          </label>
                        ))}
                      </div>
                    </>
                  )}

                  <label className="neuro-full-label" style={{ marginTop: 14 }}>
                    Training reflection
                    <textarea
                      maxLength="2000"
                      value={sessionForm.selfReflection}
                      onChange={(event) => setSessionForm({ ...sessionForm, selfReflection: event.target.value })}
                      placeholder="Which external cue worked best today? How did you reset after mistakes?"
                    />
                  </label>

                  <button type="submit" className="auth-submit neuro-submit-btn">
                    {sessionForm.id ? 'Update training session' : 'Save training session'} <span>→</span>
                  </button>
                </form>

                <section className="neuro-panel">
                  <div className="neuro-panel-header">
                    <div>
                      <span>Recorded logs</span>
                      <h3>Training &amp; reflection history</h3>
                    </div>
                  </div>
                  {sessions.length ? (
                    <div className="neuro-history-list">
                      {sessions.map((entry) => (
                        <article className="neuro-history-item" key={entry.id}>
                          <div>
                            <h4>{entry.session_date} · {entry.session_focus} ({entry.cricket_format}) · {entry.duration_minutes} min</h4>
                            <p>
                              Difficulty: {entry.difficulty_level} · Focus: {entry.focus_rating ?? '—'}/10 · Reaction: {entry.reaction_score ?? '—'}/10 · Confidence: {entry.confidence_after ?? '—'}/10
                              {entry.self_reflection ? ` · Reflection: "${entry.self_reflection}"` : ''}
                            </p>
                          </div>
                          <div className="neuro-history-actions">
                            <button type="button" onClick={() => editSession(entry)}>Edit</button>
                            <button type="button" className="delete" onClick={() => deleteSession(entry.id)}>Delete</button>
                          </div>
                        </article>
                      ))}
                    </div>
                  ) : (
                    <div className="chart-empty">No cricket training sessions logged yet.</div>
                  )}
                </section>
              </>
            )}
          </>
        )}
      </section>
    </main>
  )
}
