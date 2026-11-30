import assert from 'node:assert/strict'
import test from 'node:test'

async function loadAnalyticsBuilder() {
  const module = await import('../src/lib/practiceAnalytics.js').catch(() => null)
  assert.ok(module, 'the practice analytics module should be available')
  assert.equal(typeof module.buildPracticeAnalytics, 'function')
  return module.buildPracticeAnalytics
}

test('buildPracticeAnalytics summarizes supported sessions and their attempts', async () => {
  const buildPracticeAnalytics = await loadAnalyticsBuilder()
  const sessions = [
    {
      id: 'jee-1',
      exam_code: 'JEE',
      question_type_code: 'MCQ',
      session_status: 'completed',
      question_count: 5,
      difficulty_name: 'Easy',
      started_at: '2026-10-08T10:00:00Z',
      completed_at: '2026-10-08T10:15:00Z',
    },
    {
      id: 'neet-1',
      exam_code: 'NEET',
      question_type_code: 'MCQ',
      session_status: 'completed',
      question_count: 5,
      difficulty_name: 'Hard',
      started_at: '2026-10-09T08:00:00Z',
      completed_at: '2026-10-09T08:12:00Z',
    },
    {
      id: 'upsc-1',
      exam_code: 'UPSC',
      question_type_code: 'MCQ',
      session_status: 'completed',
      question_count: 2,
      difficulty_name: 'Medium',
      started_at: '2026-10-09T09:00:00Z',
      completed_at: '2026-10-09T09:05:00Z',
    },
    {
      id: 'jee-written',
      exam_code: 'JEE',
      question_type_code: 'WRITTEN',
      session_status: 'completed',
      question_count: 1,
      difficulty_name: 'Easy',
      started_at: '2026-10-09T09:00:00Z',
      completed_at: '2026-10-09T09:05:00Z',
    },
    {
      id: 'gate-unsupported-difficulty',
      exam_code: 'GATE',
      question_type_code: 'MCQ',
      session_status: 'completed',
      question_count: 1,
      difficulty_name: 'Very Hard',
      started_at: '2026-10-09T09:00:00Z',
      completed_at: '2026-10-09T09:05:00Z',
    },
    {
      id: 'neet-in-progress',
      exam_code: 'NEET',
      question_type_code: 'MCQ',
      session_status: 'in_progress',
      question_count: 5,
      difficulty_name: 'Easy',
      started_at: '2026-10-09T10:00:00Z',
    },
  ]
  const attempts = [
    { practice_session_id: 'jee-1', is_correct: true, selected_answer_text: 'Option A', answered_at: '2026-10-08T10:02:00Z' },
    { practice_session_id: 'jee-1', is_correct: false, selected_answer_text: 'Option B', answered_at: '2026-10-08T10:04:00Z' },
    { practice_session_id: 'jee-1', is_correct: false, selected_answer_text: '', answered_at: '2026-10-09T07:02:00Z' },
    { practice_session_id: 'neet-1', is_correct: true, selected_answer_text: 'Option A', answered_at: '2026-10-09T08:02:00Z' },
    { practice_session_id: 'upsc-1', is_correct: false, selected_answer_text: 'Option B', answered_at: '2026-10-09T09:02:00Z' },
    { practice_session_id: 'jee-written', is_correct: true, selected_answer_text: 'Option A', answered_at: '2026-10-09T09:03:00Z' },
    { practice_session_id: 'gate-unsupported-difficulty', is_correct: false, selected_answer_text: 'Option B', answered_at: '2026-10-09T09:04:00Z' },
    { practice_session_id: 'neet-in-progress', is_correct: true, selected_answer_text: 'Option A', answered_at: '2026-10-09T10:02:00Z' },
  ]

  const summary = buildPracticeAnalytics(
    sessions,
    attempts,
    new Date('2026-10-09T12:00:00Z'),
  )

  assert.equal(summary.completedSessions, 2)
  assert.equal(summary.answeredQuestions, 3)
  assert.equal(summary.correctAnswers, 2)
  assert.equal(summary.accuracy, 66.7)
  assert.deepEqual(summary.difficultyBreakdown, [
    { difficulty: 'Easy', answered: 2, correct: 1, accuracy: 50 },
    { difficulty: 'Medium', answered: 0, correct: 0, accuracy: null },
    { difficulty: 'Hard', answered: 1, correct: 1, accuracy: 100 },
  ])
  assert.equal(summary.activity.find((day) => day.date === '2026-10-09').answered, 1)
  assert.deepEqual(summary.recentSessions.map((session) => session.id), ['neet-1', 'jee-1'])
  assert.equal(summary.recentSessions[1].answered, 2)
})

test('buildPracticeAnalytics reports empty activity without invented accuracy', async () => {
  const buildPracticeAnalytics = await loadAnalyticsBuilder()
  const summary = buildPracticeAnalytics([], [], new Date('2026-10-09T12:00:00Z'))

  assert.equal(summary.completedSessions, 0)
  assert.equal(summary.answeredQuestions, 0)
  assert.equal(summary.accuracy, null)
  assert.equal(summary.activity.length, 7)
  assert.equal(summary.activity.every((day) => day.answered === 0), true)
  assert.deepEqual(summary.recentSessions, [])
})

test('fetchAllPages preserves rows and stable page boundaries for all-time metrics', async () => {
  const module = await import('../src/lib/practiceAnalytics.js')
  assert.equal(typeof module.fetchAllPages, 'function')

  const rows = [
    { id: 'a', is_correct: true },
    { id: 'b', is_correct: false },
    { id: 'c', is_correct: true },
    { id: 'd', is_correct: true },
    { id: 'e', is_correct: false },
  ]
  const ranges = []
  const allRows = await module.fetchAllPages(async ({ after, limit }) => {
    ranges.push([after, limit])
    const start = after === null
      ? 0
      : rows.findIndex((row) => row.id === after) + 1
    return { data: rows.slice(start, start + limit), error: null }
  }, 2)

  assert.deepEqual(allRows, rows)
  assert.deepEqual(ranges, [[null, 2], ['b', 2], ['d', 2]])
  assert.equal(allRows.length, 5)
  assert.equal(allRows.filter((row) => row.is_correct).length, 3)
})

test('fetchAllPages propagates query failures instead of returning partial data', async () => {
  const module = await import('../src/lib/practiceAnalytics.js')
  assert.equal(typeof module.fetchAllPages, 'function')

  await assert.rejects(
    module.fetchAllPages(async () => ({ data: null, error: new Error('page failed') }), 2),
    /page failed/,
  )
})

test('fetchRowsForIds bounds lookup filters and preserves every returned row', async () => {
  const module = await import('../src/lib/practiceAnalytics.js')
  assert.equal(typeof module.fetchRowsForIds, 'function')

  const ids = ['one', 'two', 'three', 'four', 'five']
  const batches = []
  const rows = await module.fetchRowsForIds(ids, async (batch) => {
    batches.push(batch)
    return { data: batch.map((id) => ({ id })), error: null }
  }, 2)

  assert.deepEqual(batches, [['one', 'two'], ['three', 'four'], ['five']])
  assert.deepEqual(rows.map((row) => row.id), ids)
})

test('formatPercent keeps dashboard, tutor, and analytics accuracy precision aligned', async () => {
  const module = await import('../src/lib/practiceAnalytics.js')

  assert.equal(module.formatPercent(10 / 22), '45.5%')
  assert.equal(module.formatPercent(1), '100%')
  assert.equal(module.formatPercent(null), '—')
})
