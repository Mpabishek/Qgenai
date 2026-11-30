const MAX_TRANSCRIPT_MESSAGES = 12
const MAX_REQUEST_MESSAGES = 11
const MAX_MESSAGE_CHARACTERS = 2000
const MAX_REQUEST_CHARACTERS = 10_000
const REVIEW_CHAT_START_PROMPT =
  'Teach this topic from my practice mistakes. Explain the concept and solving method step by step, then ask me one check question.'

function trimTranscript(messages) {
  const transcript = [...messages]
  while (transcript.length > MAX_TRANSCRIPT_MESSAGES) {
    if (transcript[0]?.role === 'user' && transcript[1]?.role === 'assistant') {
      transcript.splice(0, 2)
    } else {
      transcript.shift()
    }
  }
  return transcript
}

export function prepareTutorChatMessages(messages = []) {
  let requestMessages = messages.map((message) => ({
    role: message.role,
    content: Array.from(String(message.content ?? '')).slice(0, MAX_MESSAGE_CHARACTERS).join(''),
  }))

  const totalCharacters = () =>
    requestMessages.reduce((total, message) => total + message.content.length, 0)

  while (
    requestMessages.length > MAX_REQUEST_MESSAGES ||
    totalCharacters() > MAX_REQUEST_CHARACTERS
  ) {
    if (requestMessages[0]?.role === 'user' && requestMessages[1]?.role === 'assistant') {
      requestMessages = requestMessages.slice(2)
    } else {
      break
    }
  }

  return requestMessages
}

export function createTutorChatState() {
  return {
    topic: '',
    reviewTopicId: null,
    messages: [],
    pending: false,
    error: '',
  }
}

export function createReviewChatStart(topic) {
  const topicLabel = [topic?.exam, topic?.subject, topic?.topic]
    .map((value) => String(value ?? '').trim())
    .filter(Boolean)
    .join(' · ')

  return {
    topic: topicLabel,
    reviewTopicId: topic?.topic_id ?? null,
    messages: [{ role: 'user', content: REVIEW_CHAT_START_PROMPT }],
  }
}

export function tutorChatReducer(state, action) {
  switch (action.type) {
    case 'start':
      return {
        topic: String(action.topic ?? '').trim(),
        reviewTopicId: action.reviewTopicId || null,
        messages: trimTranscript(action.messages || []),
        pending: false,
        error: '',
      }
    case 'send': {
      const content = String(action.content ?? '').trim()
      if (!content) return state
      const userMessage = { role: 'user', content }
      if (action.source === 'tutor') userMessage.source = 'tutor'
      return {
        ...state,
        messages: trimTranscript([...state.messages, userMessage]),
        pending: true,
        error: '',
      }
    }
    case 'reply':
      return {
        ...state,
        messages: trimTranscript([...state.messages, { role: 'assistant', content: action.content }]),
        pending: false,
        error: '',
      }
    case 'fail':
      return {
        ...state,
        pending: false,
        error: action.message || 'The tutor could not respond. Please try again.',
      }
    case 'retry':
      return { ...state, pending: true, error: '' }
    case 'new-topic':
      return createTutorChatState()
    default:
      return state
  }
}
