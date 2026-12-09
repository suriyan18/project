export async function apiRequest(path, options = {}) {
  const response = await fetch(path, {
    credentials: 'include',
    headers: { 'Content-Type': 'application/json', ...(options.headers || {}) },
    ...options,
  })

  let data = null
  try {
    data = await response.json()
  } catch {
    data = null
  }

  if (!response.ok) {
    const backendUnavailable = response.status === 502 || response.status === 503
    const error = new Error(
      backendUnavailable
        ? 'MindMotion backend is unavailable. Start Flask on port 5000 and verify MySQL.'
        : (data?.error || 'The request could not be completed.'),
    )
    error.status = response.status
    throw error
  }
  return data
}
