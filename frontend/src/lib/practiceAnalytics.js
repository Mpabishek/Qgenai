const SUPPORTED_EXAMS = new Set(['JEE', 'NEET', 'GATE'])
const SUPPORTED_DIFFICULTIES = ['Easy', 'Medium', 'Hard']
const SUPPORTED_DIFFICULTY_SET = new Set(SUPPORTED_DIFFICULTIES)

const roundToOneDecimal = (value) => Math.round(value * 10) / 10
const hasRecordedAnswer = (attempt) =>
  attempt.selected_option_id != null ||
  (typeof attempt.selected_answer_text === 'string' &&
    attempt.selected_answer_text.trim() !== '')

export function formatPercent(value) {
  if (value == null) return '—'
  return `${Number((value * 100).toFixed(1))}%`
}

export async function fetchAllPages(loadPage, pageSize = 500) {
  if (typeof loadPage !== 'function') {
    throw new TypeError('A page loader function is required.')
  }
  if (!Number.isInteger(pageSize) || pageSize < 1) {
    throw new RangeError('Page size must be a positive integer.')
  }

  const rows = []
  let after = null

  while (true) {
    const { data, error } = await loadPage({ after, limit: pageSize })
    if (error) throw error

    const page = Array.isArray(data) ? data : []
    rows.push(...page)

    if (page.length < pageSize) return rows

    const nextCursor = page[page.length - 1]?.id
    if (nextCursor == null || nextCursor === after) {
      throw new Error('The analytics page did not provide a new row cursor.')
    }
    after = nextCursor
  }
}

export async function fetchRowsForIds(ids, loadBatch, batchSize = 100) {
  if (typeof loadBatch !== 'function') {
    throw new TypeError('A batch loader function is required.')
  }
  if (!Number.isInteger(batchSize) || batchSize < 1) {
    throw new RangeError('Batch size must be a positive integer.')
  }

  const uniqueIds = [...new Set(ids.filter(Boolean))]
  const batches = []
  for (let index = 0; index < uniqueIds.length; index += batchSize) {
    batches.push(uniqueIds.slice(index, index + batchSize))
  }

  const rows = []
  for (let index = 0; index < batches.length; index += 4) {
    const loaded = await Promise.all(batches.slice(index, index + 4).map(async (batch) => {
      const { data, error } = await loadBatch(batch)
      if (error) throw error
      return Array.isArray(data) ? data : []
    }))
    rows.push(...loaded.flat())
  }
  return rows
}

export function buildPracticeAnalytics(sessions, attempts, now = new Date()) {
  const scopedSessions = sessions.filter((session) =>
    SUPPORTED_EXAMS.has(session.exam_code) &&
    session.question_type_code === 'MCQ' &&
    session.session_status === 'completed' &&
    SUPPORTED_DIFFICULTY_SET.has(session.difficulty_name),
  )
  const sessionsById = new Map(
    scopedSessions.map((session) => [session.id, session]),
  )
  const scopedAttempts = attempts.filter((attempt) =>
    sessionsById.has(attempt.practice_session_id) &&
    hasRecordedAnswer(attempt),
  )
  const attemptsBySession = new Map(
    scopedSessions.map((session) => [session.id, []]),
  )

  for (const attempt of scopedAttempts) {
    attemptsBySession.get(attempt.practice_session_id).push(attempt)
  }

  const completedSessions = scopedSessions.filter(
    (session) => session.session_status === 'completed',
  )
  const correctAnswers = scopedAttempts.filter(
    (attempt) => attempt.is_correct === true,
  ).length
  const activityByDate = new Map()
  const today = new Date(
    Date.UTC(now.getUTCFullYear(), now.getUTCMonth(), now.getUTCDate()),
  )
  const activityDates = Array.from({ length: 7 }, (_, index) => {
    const date = new Date(today)
    date.setUTCDate(date.getUTCDate() - (6 - index))
    return date.toISOString().slice(0, 10)
  })

  for (const attempt of scopedAttempts) {
    const timestamp = Date.parse(attempt.answered_at)
    if (!Number.isFinite(timestamp)) continue

    const date = new Date(timestamp).toISOString().slice(0, 10)
    if (activityDates.includes(date)) {
      activityByDate.set(date, (activityByDate.get(date) || 0) + 1)
    }
  }

  const difficultyBreakdown = SUPPORTED_DIFFICULTIES.map((difficulty) => {
    const sessionIds = new Set(
      scopedSessions
        .filter((session) => session.difficulty_name === difficulty)
        .map((session) => session.id),
    )
    const difficultyAttempts = scopedAttempts.filter((attempt) =>
      sessionIds.has(attempt.practice_session_id),
    )
    const correct = difficultyAttempts.filter(
      (attempt) => attempt.is_correct === true,
    ).length

    return {
      difficulty,
      answered: difficultyAttempts.length,
      correct,
      accuracy: difficultyAttempts.length
        ? roundToOneDecimal((correct / difficultyAttempts.length) * 100)
        : null,
    }
  })

  const recentSessions = completedSessions
    .slice()
    .sort((left, right) => {
      const leftDate = Date.parse(
        left.completed_at || left.updated_at || left.started_at,
      )
      const rightDate = Date.parse(
        right.completed_at || right.updated_at || right.started_at,
      )
      return (Number.isFinite(rightDate) ? rightDate : 0) -
        (Number.isFinite(leftDate) ? leftDate : 0)
    })
    .slice(0, 6)
    .map((session) => {
      const sessionAttempts = attemptsBySession.get(session.id) || []
      const correct = sessionAttempts.filter(
        (attempt) => attempt.is_correct === true,
      ).length

      return {
        ...session,
        answered: sessionAttempts.length,
        correct,
        scorePercentage: session.question_count > 0
          ? roundToOneDecimal((correct / session.question_count) * 100)
          : null,
      }
    })

  return {
    completedSessions: completedSessions.length,
    answeredQuestions: scopedAttempts.length,
    correctAnswers,
    accuracy: scopedAttempts.length
      ? roundToOneDecimal((correctAnswers / scopedAttempts.length) * 100)
      : null,
    difficultyBreakdown,
    activity: activityDates.map((date) => ({
      date,
      label: new Intl.DateTimeFormat('en', {
        timeZone: 'UTC',
        weekday: 'short',
      }).format(new Date(`${date}T12:00:00Z`)),
      answered: activityByDate.get(date) || 0,
    })),
    recentSessions,
  }
}
