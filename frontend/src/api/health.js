const apiBaseUrl = (import.meta.env.VITE_API_BASE_URL || 'http://127.0.0.1:8000').replace(/\/$/, '')

export async function getBackendHealth() {
  const response = await fetch(`${apiBaseUrl}/api/v1/health`)

  if (!response.ok) {
    throw new Error(`The backend returned HTTP ${response.status}.`)
  }

  const data = await response.json()

  if (!data?.status || !data?.service || !data?.version) {
    throw new Error('The backend returned an unexpected health response.')
  }

  return data
}
