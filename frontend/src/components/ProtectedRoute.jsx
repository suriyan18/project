import { Navigate } from 'react-router-dom'

export default function ProtectedRoute({ user, loading, children }) {
  if (loading) return <div className="auth-loading">Loading your profile...</div>
  return user ? children : <Navigate to="/login" replace />
}
