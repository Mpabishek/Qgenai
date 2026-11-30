const LATEX_SYMBOLS = [
  [/\\times\b/g, '×'],
  [/\\cdot\b/g, '·'],
  [/\\div\b/g, '÷'],
  [/\\pm\b/g, '±'],
  [/\\leq\b|\\le\b/g, '≤'],
  [/\\geq\b|\\ge\b/g, '≥'],
  [/\\neq\b|\\ne\b/g, '≠'],
  [/\\approx\b/g, '≈'],
  [/\\rightarrow\b|\\to\b/g, '→'],
  [/\\pi\b/g, 'π'],
  [/\\theta\b/g, 'θ'],
  [/\\alpha\b/g, 'α'],
  [/\\beta\b/g, 'β'],
  [/\\Delta\b/g, 'Δ'],
  [/\\Sigma\b/g, 'Σ'],
]

const SUPERSCRIPT = {
  '0': '⁰', '1': '¹', '2': '²', '3': '³', '4': '⁴',
  '5': '⁵', '6': '⁶', '7': '⁷', '8': '⁸', '9': '⁹',
  '+': '⁺', '-': '⁻', '=': '⁼', '(': '⁽', ')': '⁾',
  i: 'ⁱ', n: 'ⁿ',
}

const SUBSCRIPT = {
  '0': '₀', '1': '₁', '2': '₂', '3': '₃', '4': '₄',
  '5': '₅', '6': '₆', '7': '₇', '8': '₈', '9': '₉',
  '+': '₊', '-': '₋', '=': '₌', '(': '₍', ')': '₎',
  a: 'ₐ', e: 'ₑ', h: 'ₕ', i: 'ᵢ', j: 'ⱼ', k: 'ₖ', l: 'ₗ',
  m: 'ₘ', n: 'ₙ', o: 'ₒ', p: 'ₚ', r: 'ᵣ', s: 'ₛ', t: 'ₜ',
  u: 'ᵤ', v: 'ᵥ', x: 'ₓ',
}

const toUnicodeScript = (value, characters) =>
  [...value].map((character) => characters[character] || character).join('')

function formatMathExpression(expression) {
  let formatted = expression
    .replace(/\\(?:text|mathrm|mathit|mathbf|operatorname)\{([^{}]*)\}/g, '$1')
    .replace(/\\sqrt\{([^{}]*)\}/g, '√($1)')
    .replace(/\\frac\{([^{}]+)\}\{([^{}]+)\}/g, (_, numerator, denominator) => {
      const trimmedNumerator = numerator.trim()
      const visibleNumerator = /^\(.*\)$/.test(trimmedNumerator)
        ? trimmedNumerator
        : `(${trimmedNumerator})`
      return `${visibleNumerator} / ${denominator.trim()}`
    })
    .replace(/\\left\b|\\right\b/g, '')
    .replace(/\\[,;:!]/g, ' ')

  for (const [pattern, replacement] of LATEX_SYMBOLS) {
    formatted = formatted.replace(pattern, replacement)
  }

  return formatted
    .replace(/\^\{([^{}]+)\}/g, (_, power) => toUnicodeScript(power, SUPERSCRIPT))
    .replace(/\^([0-9+\-=()]+)/g, (_, power) => toUnicodeScript(power, SUPERSCRIPT))
    .replace(/_\{([^{}]+)\}/g, (_, index) => toUnicodeScript(index, SUBSCRIPT))
    .replace(/_([a-z0-9]+)/gi, (_, index) => toUnicodeScript(index, SUBSCRIPT))
    .replace(/(\d)(?=(?:m|cm|km|s|kg|N|J|W|Pa)(?:\/|²|³|\b))/g, '$1 ')
    .replace(/[ \t]{2,}/g, ' ')
}

const MATH_EXPRESSION = /\$\$([\s\S]*?)\$\$|\$([^$\n]+)\$|\\\(([\s\S]*?)\\\)|\\\[([\s\S]*?)\\\]/g

export function formatTutorText(text) {
  if (typeof text !== 'string') return text

  return text.replace(MATH_EXPRESSION, (_, displayDollar, inlineDollar, inlineParen, displayBracket) => {
    const expression = displayDollar ?? inlineDollar ?? inlineParen ?? displayBracket
    return formatMathExpression(expression)
  })
}

export function formatTutorLesson(lesson) {
  if (!lesson || typeof lesson !== 'object' || Array.isArray(lesson)) return lesson

  return {
    ...lesson,
    likely_gap: formatTutorText(lesson.likely_gap),
    concept_explanation: formatTutorText(lesson.concept_explanation),
    solving_steps: Array.isArray(lesson.solving_steps)
      ? lesson.solving_steps.map(formatTutorText)
      : lesson.solving_steps,
    question_feedback: Array.isArray(lesson.question_feedback)
      ? lesson.question_feedback.map(formatTutorText)
      : lesson.question_feedback,
    check_for_understanding: formatTutorText(lesson.check_for_understanding),
  }
}
