import assert from 'node:assert/strict'
import test from 'node:test'

import { sendTutorChat } from '../src/api/tutor.js'
import {
  createReviewChatStart,
  createTutorChatState,
  prepareTutorChatMessages,
  tutorChatReducer,
} from '../src/lib/tutorChatState.js'


test('starting a new topic clears the previous thread', () => {
  const initial = createTutorChatState()
  const active = tutorChatReducer(initial, {
    type: 'start',
    topic: 'Calculus',
    reviewTopicId: 'topic-1',
    messages: [{ role: 'user', content: 'Teach me derivatives.' }],
  })
  const reset = tutorChatReducer(active, { type: 'new-topic' })

  assert.deepEqual(reset, {
    topic: '',
    reviewTopicId: null,
    messages: [],
    pending: false,
    error: '',
  })
})

test('user message and assistant reply append in order', () => {
  let state = tutorChatReducer(createTutorChatState(), {
    type: 'start',
    topic: 'Algebra',
    reviewTopicId: null,
    messages: [],
  })
  state = tutorChatReducer(state, { type: 'send', content: 'Explain a quadratic.' })
  assert.equal(state.pending, true)
  state = tutorChatReducer(state, { type: 'reply', content: 'A quadratic has degree two.' })

  assert.deepEqual(state.messages, [
    { role: 'user', content: 'Explain a quadratic.' },
    { role: 'assistant', content: 'A quadratic has degree two.' },
  ])
  assert.equal(state.pending, false)
  assert.equal(state.error, '')
})

test('retry reuses the failed user message without duplicating it', () => {
  let state = tutorChatReducer(createTutorChatState(), {
    type: 'start',
    topic: 'Physics',
    reviewTopicId: null,
    messages: [],
  })
  state = tutorChatReducer(state, { type: 'send', content: 'Explain momentum.' })
  state = tutorChatReducer(state, { type: 'fail', message: 'The provider timed out.' })
  const beforeRetry = state.messages
  state = tutorChatReducer(state, { type: 'retry' })

  assert.equal(state.pending, true)
  assert.equal(state.error, '')
  assert.equal(state.messages, beforeRetry)
  assert.equal(state.messages.length, 1)
})

test('failure preserves the composer message and exposes an error', () => {
  let state = tutorChatReducer(createTutorChatState(), {
    type: 'start', topic: 'Chemistry', reviewTopicId: null, messages: [],
  })
  state = tutorChatReducer(state, { type: 'send', content: 'What is a mole?' })
  state = tutorChatReducer(state, { type: 'fail', message: 'Try again shortly.' })

  assert.deepEqual(state.messages, [{ role: 'user', content: 'What is a mole?' }])
  assert.equal(state.pending, false)
  assert.equal(state.error, 'Try again shortly.')
})

test('failed review start clears the pending state and preserves its tutor request', () => {
  const start = createReviewChatStart({
    topic_id: 'topic-kinematics',
    exam: 'JEE',
    subject: 'Physics',
    topic: 'Kinematics',
  })
  let state = tutorChatReducer(createTutorChatState(), {
    type: 'start',
    topic: start.topic,
    reviewTopicId: start.reviewTopicId,
    messages: [],
  })
  state = tutorChatReducer(state, {
    type: 'send',
    content: start.messages[0].content,
    source: 'tutor',
  })
  state = tutorChatReducer(state, {
    type: 'fail',
    message: 'The AI provider request limit or quota was reached. Wait before retrying.',
  })

  assert.equal(state.pending, false)
  assert.equal(state.error.includes('quota'), true)
  assert.deepEqual(state.messages, [{ ...start.messages[0], source: 'tutor' }])
})

test('chat API sends the bearer token and bounded chat payload to QGenAI', async () => {
  let request
  const fetchImpl = async (url, options) => {
    request = { url, options }
    return { ok: true, json: async () => ({ topic: 'Math', reply: 'A function maps inputs to outputs.' }) }
  }
  const messages = [
    { role: 'user', content: 'Explain functions.' },
    { role: 'assistant', content: 'A function maps inputs to outputs.' },
    { role: 'user', content: 'What is the domain?' },
  ]

  const response = await sendTutorChat(
    { topic: 'Math', reviewTopicId: null, messages },
    'supabase-access-token',
    fetchImpl,
  )

  assert.equal(response.reply, 'A function maps inputs to outputs.')
  assert.match(request.url, /\/tutor\/chat$/)
  assert.equal(request.options.method, 'POST')
  assert.equal(request.options.headers.Authorization, 'Bearer supabase-access-token')
  assert.equal(request.options.headers['Content-Type'], 'application/json')
  assert.deepEqual(JSON.parse(request.options.body), {
    topic: 'Math',
    review_topic_id: null,
    messages,
  })
  assert.equal(request.options.body.includes('api_key'), false)
})

test('chat API surfaces the sanitized backend error', async () => {
  const fetchImpl = async () => ({
    ok: false,
    status: 502,
    json: async () => ({ detail: { code: 'provider_error', message: 'The AI provider is temporarily unavailable.' } }),
  })

  await assert.rejects(
    sendTutorChat(
      { topic: 'Math', reviewTopicId: null, messages: [{ role: 'user', content: 'Explain.' }] },
      'supabase-access-token',
      fetchImpl,
    ),
    { message: 'The AI provider is temporarily unavailable.' },
  )
})

test('chat API surfaces the actionable provider rate-limit message', async () => {
  const message = 'The AI provider request limit or quota was reached. Wait before retrying.'
  const fetchImpl = async () => ({
    ok: false,
    status: 429,
    json: async () => ({ detail: { code: 'provider_rate_limited', message } }),
  })

  await assert.rejects(
    sendTutorChat(
      { topic: 'Math', reviewTopicId: null, messages: [{ role: 'user', content: 'Explain.' }] },
      'supabase-access-token',
      fetchImpl,
    ),
    { message },
  )
})

test('chat API explains missing provider setup when overview could not load', async () => {
  const fetchImpl = async () => ({
    ok: false,
    status: 503,
    json: async () => ({
      detail: {
        code: 'provider_setup_required',
        missing_settings: ['TUTOR_PROVIDER', 'GEMINI_API_KEY'],
      },
    }),
  })

  await assert.rejects(
    sendTutorChat(
      { topic: 'Algebra', reviewTopicId: null, messages: [{ role: 'user', content: 'Explain equations.' }] },
      'supabase-access-token',
      fetchImpl,
    ),
    { message: 'AI Tutor setup is incomplete. Configure these backend settings: TUTOR_PROVIDER, GEMINI_API_KEY.' },
  )
})

test('chat payload keeps the latest messages and stays within the backend limits', () => {
  const longTranscript = Array.from({ length: 11 }, (_, index) => ({
    role: index % 2 === 0 ? 'user' : 'assistant',
    content: `${index}`.repeat(1800),
  }))
  const bounded = prepareTutorChatMessages(longTranscript)

  assert.ok(bounded.length <= 11)
  assert.ok(bounded.reduce((total, message) => total + message.content.length, 0) <= 10_000)
  assert.equal(bounded.at(-1).content, longTranscript.at(-1).content.slice(0, 2000))
  assert.equal(bounded.at(-1).role, 'user')
})

test('review chat start carries the selected topic UUID and display label', () => {
  assert.deepEqual(createReviewChatStart({
    topic_id: 'topic-kinematics',
    exam: 'JEE',
    subject: 'Physics',
    topic: 'Kinematics',
  }), {
    topic: 'JEE · Physics · Kinematics',
    reviewTopicId: 'topic-kinematics',
    messages: [{
      role: 'user',
      content: 'Teach this topic from my practice mistakes. Explain the concept and solving method step by step, then ask me one check question.',
    }],
  })
})

test('review chat payload uses the server-authorized review topic ID and seed prompt', async () => {
  const start = createReviewChatStart({
    topic_id: 'topic-kinematics',
    exam: 'JEE',
    subject: 'Physics',
    topic: 'Kinematics',
  })
  let sentBody
  const fetchImpl = async (_url, options) => {
    sentBody = JSON.parse(options.body)
    return { ok: true, json: async () => ({ topic: start.topic, reply: 'A method for this topic.' }) }
  }

  await sendTutorChat(start, 'supabase-access-token', fetchImpl)

  assert.equal(sentBody.review_topic_id, 'topic-kinematics')
  assert.equal(sentBody.topic, 'JEE · Physics · Kinematics')
  assert.deepEqual(sentBody.messages, start.messages)
})

test('review seed is marked as a tutor request, not a student message', () => {
  const start = createReviewChatStart({
    topic_id: 'topic-kinematics',
    exam: 'JEE',
    subject: 'Physics',
    topic: 'Kinematics',
  })
  let state = tutorChatReducer(createTutorChatState(), {
    type: 'start',
    topic: start.topic,
    reviewTopicId: start.reviewTopicId,
    messages: [],
  })
  state = tutorChatReducer(state, {
    type: 'send',
    content: start.messages[0].content,
    source: 'tutor',
  })

  assert.equal(state.messages[0].source, 'tutor')
})

