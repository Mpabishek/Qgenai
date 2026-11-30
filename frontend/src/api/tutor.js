import { prepareTutorChatMessages } from '../lib/tutorChatState.js'

const API_BASE_URL = import.meta.env?.VITE_API_BASE_URL || 'http://127.0.0.1:8000/api/v1'

async function readResponse(response) {
  if (response.ok) return response.json()

  const payload = await response.json().catch(() => null)
  const detail = payload?.detail
  const message = detail?.code === 'provider_setup_required'
    ? `AI Tutor setup is incomplete. Configure these backend settings: ${Array.isArray(detail.missing_settings) && detail.missing_settings.length ? detail.missing_settings.join(', ') : 'provider credentials'}.`
    : typeof detail === 'string'
    ? detail
    : detail?.message || payload?.message

  throw new Error(message || `Tutor request failed with status ${response.status}`)
}

function authHeaders(accessToken) {
  if (!accessToken) throw new Error('Your sign-in session has expired. Please sign in again.')
  return {
    Authorization: `Bearer ${accessToken}`,
    'Content-Type': 'application/json',
  }
}

export async function fetchTutorOverview(accessToken, fetchImpl = fetch) {
  const response = await fetchImpl(`${API_BASE_URL}/tutor/overview`, {
    method: 'GET',
    headers: authHeaders(accessToken),
  })
  return readResponse(response)
}

export async function requestTutorLesson(topicId, accessToken, fetchImpl = fetch) {
  const response = await fetchImpl(`${API_BASE_URL}/tutor/lesson`, {
    method: 'POST',
    headers: authHeaders(accessToken),
    body: JSON.stringify({ topic_id: topicId }),
  })
  return readResponse(response)
}

export async function sendTutorChat({ topic, reviewTopicId, messages }, accessToken, fetchImpl = fetch) {
  const response = await fetchImpl(`${API_BASE_URL}/tutor/chat`, {
    method: 'POST',
    headers: authHeaders(accessToken),
    body: JSON.stringify({
      topic: topic || null,
      review_topic_id: reviewTopicId || null,
      messages: prepareTutorChatMessages(messages),
    }),
  })
  return readResponse(response)
}
