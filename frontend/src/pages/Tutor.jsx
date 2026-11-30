import { useEffect, useReducer, useRef, useState } from 'react'

import { sendTutorChat } from '../api/tutor'
import { supabase } from '../lib/supabaseClient'
import {
  createReviewChatStart,
  createTutorChatState,
  tutorChatReducer,
} from '../lib/tutorChatState'
import {
  createPracticePreset,
  getTutorChatAvailability,
  getTutorViewState,
} from '../lib/tutorViewModel'
import { formatPercent } from '../lib/practiceAnalytics'
import { renderTutorMarkdown } from '../lib/tutorMarkdown'

import '../App.css'


const formatMissRate = (value) =>
  value == null ? '—' : Math.round(value * 100) + '%'

function Tutor({ overview, loading, error, onStartPractice }) {
  const [chat, dispatch] = useReducer(tutorChatReducer, undefined, createTutorChatState)
  const [topicDraft, setTopicDraft] = useState('')
  const [composer, setComposer] = useState('')
  const [formError, setFormError] = useState('')
  const requestSequence = useRef(0)

  const state = getTutorViewState({ loading, error, overview })
  const providerStatus = overview?.provider_status
  const { ready: providerReady, providerName } = getTutorChatAvailability(providerStatus)
  const providerConfigured = providerStatus?.configured === true
  const totals = overview?.totals

  useEffect(() => () => {
    requestSequence.current += 1
  }, [])

  const runChatRequest = async (payload) => {
    const requestId = requestSequence.current + 1
    requestSequence.current = requestId

    try {
      const { data, error: sessionError } = await supabase.auth.getSession()
      const accessToken = data?.session?.access_token
      if (sessionError || !accessToken) {
        throw new Error('Your sign-in session has expired. Please sign in again.')
      }

      const response = await sendTutorChat(payload, accessToken)
      if (requestId === requestSequence.current) {
        dispatch({ type: 'reply', content: response.reply })
      }
    } catch (requestError) {
      if (requestId === requestSequence.current) {
        dispatch({
          type: 'fail',
          message: requestError?.message || 'The tutor could not respond. Please try again.',
        })
      }
    }
  }

  const handleSend = async (event) => {
    event.preventDefault()
    if (!providerReady || chat.pending) return

    const content = composer.trim()
    if (!content) return

    let topic = chat.topic
    let reviewTopicId = chat.reviewTopicId
    if (!topic) {
      topic = topicDraft.trim()
      if (!topic) {
        setFormError('Enter a topic before asking your first question.')
        return
      }
      setTopicDraft(topic)
      reviewTopicId = null
      dispatch({ type: 'start', topic, reviewTopicId: null, messages: [] })
    }

    setFormError('')
    setComposer('')
    dispatch({ type: 'send', content })
    const messages = [...chat.messages, { role: 'user', content }]
    await runChatRequest({ topic, reviewTopicId, messages })
  }

  const handleReviewChat = async (topic) => {
    if (!providerReady || chat.pending) return
    const start = createReviewChatStart(topic)
    if (!start.reviewTopicId) return

    setTopicDraft('')
    setComposer('')
    setFormError('')
    dispatch({
      type: 'start',
      topic: start.topic,
      reviewTopicId: start.reviewTopicId,
      messages: [],
    })
    dispatch({ type: 'send', content: start.messages[0].content, source: 'tutor' })
    await runChatRequest(start)
  }

  const handleRetry = async () => {
    if (!providerReady || chat.pending || !chat.messages.length) return
    dispatch({ type: 'retry' })
    await runChatRequest({
      topic: chat.topic,
      reviewTopicId: chat.reviewTopicId,
      messages: chat.messages,
    })
  }

  const handleNewTopic = () => {
    requestSequence.current += 1
    dispatch({ type: 'new-topic' })
    setTopicDraft('')
    setComposer('')
    setFormError('')
  }

  const handleTargetedPractice = (topic) => {
    const preset = createPracticePreset(topic)
    if (preset) onStartPractice?.(preset)
  }

  return (
    <section className="tutor-page">
      <header className="tutor-page-heading">
        <span className="section-kicker">LEARN FROM YOUR PRACTICE</span>
        <h1>AI Tutor</h1>
        <p>
          Ask about any academic topic, continue with follow-up questions, or learn a step-by-step method from your completed MCQ mistakes.
        </p>
      </header>

      {state === 'loading' && (
        <div className="tutor-page-message" role="status">
          Loading your completed practice history…
        </div>
      )}

      {state === 'error' && (
        <div className="tutor-page-message tutor-page-message-error" role="alert">
          {error}
        </div>
      )}

      {overview && (
        <>
          {state === 'setup' && (
            <aside className="tutor-setup" role="status">
              <strong>AI Tutor is not configured yet.</strong>
              <p>
                Your practice statistics remain available. An administrator must configure a provider and backend credentials before the tutor can answer.
              </p>
              {providerStatus?.missing_settings?.length > 0 && (
                <small>Backend settings needed: {providerStatus.missing_settings.join(', ')}</small>
              )}
            </aside>
          )}

          <section className="tutor-stat-grid" aria-label="Your practice review statistics">
            <article className="tutor-stat-card">
              <span>Incorrect</span>
              <strong>{totals?.incorrect ?? 0}</strong>
              <small>Answered MCQs marked incorrect</small>
            </article>
            <article className="tutor-stat-card">
              <span>Unanswered</span>
              <strong>{totals?.unanswered ?? 0}</strong>
              <small>Skipped MCQs in completed sessions</small>
            </article>
            <article className="tutor-stat-card">
              <span>Answer accuracy</span>
              <strong>{formatPercent(totals?.accuracy)}</strong>
              <small>{totals?.correct ?? 0} correct of {totals?.answered ?? 0} answered</small>
            </article>
            <article className="tutor-stat-card">
              <span>MCQ attempts</span>
              <strong>{totals?.attempts ?? 0}</strong>
              <small>From your completed JEE, NEET, and GATE sessions</small>
            </article>
          </section>
        </>
      )}

      <section className="tutor-chat-workspace" aria-labelledby="tutor-chat-title">
            <div className="tutor-chat-heading">
              <div>
                <span className="section-kicker">YOUR STUDY SPACE</span>
                <h2 id="tutor-chat-title">{chat.topic ? 'Chat with your tutor' : 'Ask the Tutor'}</h2>
                <p>
                  Explain a concept, ask how to solve a problem, or continue asking questions about the same topic.
                </p>
              </div>
              {chat.topic && (
                <button type="button" className="tutor-chat-new-topic" onClick={handleNewTopic}>
                  New topic
                </button>
              )}
            </div>

            {chat.topic && (
              <div className="tutor-chat-active-topic">
                <span>Active topic</span>
                <strong>{chat.topic}</strong>
              </div>
            )}

        <p className="tutor-chat-privacy">
          {!providerReady
            ? 'Chat is unavailable until an AI provider is configured. Your topic and messages will not be sent.'
            : chat.reviewTopicId
              ? 'Each review request sends this conversation and up to five recent completed mistake records for this topic to ' + providerName + '. Your name and email are not included.'
              : providerConfigured
                ? 'Your topic and chat messages are sent to ' + providerName + '. No practice history is included in a general-topic chat.'
                : 'Your topic and messages go to the backend. If an AI provider is configured, it receives your chat; a general-topic chat never includes practice history.'}
        </p>

            <div className="tutor-chat-transcript" aria-live="polite" aria-relevant="additions text">
              {chat.messages.map((message, index) => (
                <article
                  className={'tutor-chat-message tutor-chat-message-' + message.role}
                  key={index + '-' + message.role + '-' + message.content.slice(0, 24)}
                >
                  <span className="tutor-chat-message-label">
                    {message.source === 'tutor'
                      ? 'Tutor request based on your practice'
                      : message.role === 'assistant' ? 'AI Tutor' : 'You'}
                  </span>
                  {message.role === 'assistant'
                    ? <div className="tutor-chat-markdown">{renderTutorMarkdown(message.content)}</div>
                    : <p>{message.content}</p>}
                </article>
              ))}
              {chat.pending && (
                <div className="tutor-chat-pending" role="status">
                  The tutor is working through your question…
                </div>
              )}
            </div>

            {chat.error && (
              <div className="tutor-chat-error" role="alert">
                <span>{chat.error}</span>
                <button type="button" onClick={handleRetry} disabled={!providerReady || chat.pending}>
                  Retry
                </button>
              </div>
            )}

            <form className="tutor-chat-form" onSubmit={handleSend}>
              {!chat.topic && (
                <label className="tutor-chat-field">
                  <span>Topic</span>
                  <input
                    type="text"
                    value={topicDraft}
                    onChange={(event) => {
                      setTopicDraft(event.target.value)
                      setFormError('')
                    }}
                    maxLength={160}
                    placeholder="For example: calculus, cell biology, or data structures"
                    required
                  />
                </label>
              )}

              <label className="tutor-chat-field">
                <span>{chat.topic ? 'Your question' : 'What would you like to know?'}</span>
                <textarea
                  value={composer}
                  onChange={(event) => {
                    setComposer(event.target.value)
                    setFormError('')
                  }}
                  maxLength={2000}
                  rows={3}
                  placeholder={chat.topic ? 'Ask a follow-up about this topic…' : 'Ask for an explanation, example, or step-by-step method…'}
                  required
                />
              </label>

              {formError && (
                <div className="tutor-chat-inline-error" role="alert">{formError}</div>
              )}

              <div className="tutor-chat-form-footer">
                <small>{composer.length}/2,000 characters</small>
                <button type="submit" className="ai-tutor-primary" disabled={!providerReady || chat.pending || !composer.trim()}>
                  {chat.pending ? 'Thinking…' : chat.topic ? 'Send question' : 'Start tutoring'}
                </button>
              </div>
            </form>
      </section>

      {overview && (
        <>
          {!overview.has_history ? (
            <section className="tutor-empty">
              <div className="tutor-empty-mark">✦</div>
              <h2>Your tutor can help you start learning.</h2>
              <p>
                Ask about any academic topic above. Complete an MCQ practice session to also get personalized review topics and statistics here.
              </p>
              <button type="button" className="generate-button" onClick={() => onStartPractice?.()}>
                Start MCQ Practice <span>→</span>
              </button>
            </section>
          ) : overview.topics?.length === 0 ? (
            <section className="tutor-empty">
              <h2>No missed topics to review.</h2>
              <p>Your completed MCQ history has no incorrect or skipped answers.</p>
            </section>
          ) : (
            <section className="tutor-topic-section">
              <div className="tutor-section-heading">
                <div>
                  <span className="section-kicker">YOUR REVIEW QUEUE</span>
                  <h2>Topics to work on</h2>
                </div>
                <span>{overview.topics.length} topics</span>
              </div>

              <p className="tutor-disclosure">
                {providerReady
                  ? 'Starting a review chat sends up to five of your most recent completed mistake records for that topic to ' + providerName + ', including question content, your selected answer, the correct answer, and stored explanations. Your name and email are not included.'
                  : 'Review chat is unavailable until an AI provider is configured. Your practice answers and explanations will not be sent.'}
              </p>

              <div className="tutor-topic-list">
                {overview.topics.map((topic) => {
                  const practicePreset = createPracticePreset(topic)
                  return (
                    <article className="tutor-topic-card" key={topic.exam + '-' + topic.subject + '-' + topic.topic_id}>
                      <div className="tutor-topic-heading">
                        <div>
                          <span className="tutor-topic-context">{topic.exam} · {topic.subject}</span>
                          <h3>{topic.topic}</h3>
                        </div>
                        {topic.early_signal && (
                          <span className="tutor-early-signal">Early signal</span>
                        )}
                      </div>

                      <div className="tutor-topic-stats">
                        <span><strong>{topic.attempts}</strong> attempts</span>
                        <span><strong>{topic.incorrect}</strong> incorrect</span>
                        <span><strong>{topic.unanswered}</strong> skipped</span>
                        <span><strong>{formatMissRate(topic.miss_rate)}</strong> missed</span>
                      </div>

                      {topic.early_signal && (
                        <small className="tutor-sample-note">
                          Early signal · based on {topic.attempts} {topic.attempts === 1 ? 'attempt' : 'attempts'}
                        </small>
                      )}

                      <div className="tutor-topic-actions">
                        <button
                          type="button"
                          className="ai-tutor-primary"
                          disabled={!providerReady || chat.pending}
                          onClick={() => handleReviewChat(topic)}
                        >
                          {chat.pending && chat.reviewTopicId === topic.topic_id ? 'Starting tutor chat…' : 'Teach me this topic'}
                        </button>
                        <button
                          type="button"
                          className="ai-tutor-secondary"
                          disabled={!practicePreset}
                          onClick={() => handleTargetedPractice(topic)}
                        >
                          Practice 5 MCQs
                        </button>
                      </div>
                    </article>
                  )
                })}
              </div>
            </section>
          )}
        </>
      )}
    </section>
  )
}

export default Tutor
