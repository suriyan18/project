import { Link } from 'react-router-dom'

export default function AuthLayout({ eyebrow, title, subtitle, children }) {
  return (
    <main className="auth-page">
      <Link className="auth-brand brand" to="/" aria-label="MindMotion AI home">
        <span className="brand-mark">M</span>
        <span>MindMotion <b>AI</b></span>
      </Link>
      <section className="auth-panel">
        <div className="auth-copy">
          <span className="section-kicker">{eyebrow}</span>
          <h1>{title}</h1>
          <p>{subtitle}</p>
          <div className="auth-accent"><span /><strong>One account. Every part of you.</strong></div>
        </div>
        <div className="auth-card">{children}</div>
      </section>
    </main>
  )
}
