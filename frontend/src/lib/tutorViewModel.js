const SUPPORTED_EXAMS = new Set(['JEE', 'NEET', 'GATE'])
const SUPPORTED_DIFFICULTIES = new Set(['Easy', 'Medium', 'Hard'])

const textValue = (value) => typeof value === 'string' ? value.trim() : ''

export function getTutorViewState({ loading, error, overview }) {
  if (loading) return 'loading'
  if (error) return 'error'
  if (!overview) return 'empty'
  if (overview.provider_status?.configured !== true) return 'setup'
  if (!overview.has_history) return 'empty'
  return 'ready'
}

export function getTutorChatAvailability(providerStatus) {
  return {
    ready: providerStatus?.configured !== false,
    providerName: providerStatus?.provider && providerStatus.provider !== 'disabled'
      ? textValue(providerStatus.provider)
      : 'the configured AI provider',
  }
}

export function createPracticePreset(topic) {
  const source = topic?.practice_preset
  if (!source) return null

  const preset = {
    exam: textValue(source.exam),
    subject: textValue(source.subject),
    topic: textValue(source.topic),
    difficulty: textValue(source.difficulty),
    questionType: source.question_type ?? source.questionType,
    questionCount: source.question_count ?? source.questionCount,
  }

  if (
    !SUPPORTED_EXAMS.has(preset.exam) ||
    !preset.subject ||
    !preset.topic ||
    !SUPPORTED_DIFFICULTIES.has(preset.difficulty) ||
    preset.questionType !== 'MCQ' ||
    preset.questionCount !== 5
  ) {
    return null
  }

  return preset
}

export function resolvePracticePreset(
  preset,
  exams,
  subjects,
  topics,
  difficulties,
) {
  if (
    !preset ||
    !SUPPORTED_EXAMS.has(preset.exam) ||
    !SUPPORTED_DIFFICULTIES.has(preset.difficulty) ||
    preset.questionType !== 'MCQ' ||
    preset.questionCount !== 5
  ) {
    return null
  }

  const exam = exams.find((item) => item.exam_code === preset.exam)
  if (!exam) return null

  const subject = subjects.find((item) =>
    item.exam_profile_id === exam.id && item.subject_name === preset.subject,
  )
  if (!subject) return null

  const topic = topics.find((item) =>
    item.exam_profile_id === exam.id &&
    item.exam_subject_id === subject.id &&
    item.topic_name === preset.topic,
  )
  if (!topic) return null

  const difficulty = difficulties.find((item) =>
    item.exam_profile_id === exam.id &&
    item.display_name === preset.difficulty,
  )
  if (!difficulty) return null

  return {
    exam: exam.exam_code,
    subject: subject.subject_name,
    topic: topic.topic_name,
    difficulty: difficulty.display_name,
    questionType: 'MCQ',
    questionCount: 5,
  }
}
