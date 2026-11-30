import assert from 'node:assert/strict'
import test from 'node:test'

import {
  createPracticePreset,
  getTutorChatAvailability,
  getTutorViewState,
  resolvePracticePreset,
} from '../src/lib/tutorViewModel.js'

const readyOverview = {
  has_history: true,
  provider_status: { provider: 'openai', configured: true, missing_settings: [] },
  totals: { incorrect: 2, unanswered: 1 },
  topics: [],
}

const presetTopic = {
  practice_preset: {
    exam: 'JEE',
    subject: 'Physics',
    topic: 'Motion',
    difficulty: 'Hard',
    question_type: 'MCQ',
    question_count: 5,
  },
}

const masterData = {
  exams: [{ id: 'profile-jee', exam_code: 'JEE' }],
  subjects: [{ id: 'subject-physics', exam_profile_id: 'profile-jee', subject_name: 'Physics' }],
  topics: [{ id: 'topic-motion', exam_profile_id: 'profile-jee', exam_subject_id: 'subject-physics', topic_name: 'Motion' }],
  difficulties: [{ id: 'difficulty-hard', exam_profile_id: 'profile-jee', display_name: 'Hard' }],
}

test('tutor view state distinguishes loading and error', () => {
  assert.equal(getTutorViewState({ loading: true, error: '', overview: null }), 'loading')
  assert.equal(getTutorViewState({ loading: false, error: 'offline', overview: null }), 'error')
})

test('general-topic chat remains available when practice overview is unavailable', () => {
  assert.deepEqual(getTutorChatAvailability(undefined), {
    ready: true,
    providerName: 'the configured AI provider',
  })
  assert.deepEqual(getTutorChatAvailability({ configured: false }), {
    ready: false,
    providerName: 'the configured AI provider',
  })
})

test('tutor setup state is explicit when no provider is configured', () => {
  const overview = {
    ...readyOverview,
    provider_status: { provider: 'disabled', configured: false, missing_settings: ['TUTOR_PROVIDER'] },
  }
  assert.equal(getTutorViewState({ loading: false, error: '', overview }), 'setup')
})

test('tutor empty and ready states reflect saved practice history', () => {
  assert.equal(
    getTutorViewState({
      loading: false,
      error: '',
      overview: { ...readyOverview, has_history: false },
    }),
    'empty',
  )
  assert.equal(getTutorViewState({ loading: false, error: '', overview: readyOverview }), 'ready')
})

test('a backend topic creates a five-question MCQ practice preset', () => {
  assert.deepEqual(createPracticePreset(presetTopic), {
    exam: 'JEE',
    subject: 'Physics',
    topic: 'Motion',
    difficulty: 'Hard',
    questionType: 'MCQ',
    questionCount: 5,
  })
  assert.equal(createPracticePreset({ practice_preset: null }), null)
})

test('a practice preset resolves only against matching loaded master data', () => {
  const preset = createPracticePreset(presetTopic)
  assert.deepEqual(
    resolvePracticePreset(
      preset,
      masterData.exams,
      masterData.subjects,
      masterData.topics,
      masterData.difficulties,
    ),
    {
      exam: 'JEE',
      subject: 'Physics',
      topic: 'Motion',
      difficulty: 'Hard',
      questionType: 'MCQ',
      questionCount: 5,
    },
  )
  assert.equal(
    resolvePracticePreset(
      { ...preset, topic: 'Removed topic' },
      masterData.exams,
      masterData.subjects,
      masterData.topics,
      masterData.difficulties,
    ),
    null,
  )
})
