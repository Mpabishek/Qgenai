import assert from 'node:assert/strict'
import test from 'node:test'

const formatting = await import('../src/lib/lessonFormatting.js').catch(() => null)
const formatTutorLesson = formatting?.formatTutorLesson

test('lesson text presents common LaTeX formulas, powers, and units readably', () => {
  const rawLesson = {
    likely_gap: 'The variables $I$ and $L$ count nodes.',
    concept_explanation: 'Use $I = \\frac{n - 1}{2}$ and $v = u + at$.',
    solving_steps: [
      'For $a = 2\\text{m/s}^2$, calculate $a \\times t$.',
      'Remember that $2^{2}$ is a power.',
    ],
    question_feedback: ['You dropped $\\Delta v$.'],
    check_for_understanding: 'If $n = 11$, what is $I$?',
  }

  assert.equal(typeof formatTutorLesson, 'function')
  assert.deepEqual(formatTutorLesson(rawLesson), {
    likely_gap: 'The variables I and L count nodes.',
    concept_explanation: 'Use I = (n - 1) / 2 and v = u + at.',
    solving_steps: [
      'For a = 2 m/s², calculate a × t.',
      'Remember that 2² is a power.',
    ],
    question_feedback: ['You dropped Δ v.'],
    check_for_understanding: 'If n = 11, what is I?',
  })
  assert.equal(rawLesson.concept_explanation, 'Use $I = \\frac{n - 1}{2}$ and $v = u + at$.')
})

test('lesson formatting preserves code identifiers outside math delimiters', () => {
  const formatted = formatTutorLesson({
    question_feedback: ['Keep time_complexity as written; use $n_i$ in the formula.'],
  })

  assert.equal(
    formatted.question_feedback[0],
    'Keep time_complexity as written; use nᵢ in the formula.',
  )
})
