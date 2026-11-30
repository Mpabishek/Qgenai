import { useEffect, useMemo, useState } from 'react'
import '../App.css'
import { supabase } from '../lib/supabaseClient'
import { resolvePracticePreset } from '../lib/tutorViewModel'

const API_BASE_URL = 'http://127.0.0.1:8000/api/v1'


// Display-only cleanup for the source question bank.
// Important: this function must NEVER alter ordinary prose character-by-character.
const formatDisplayText = (value) => {
  let text = String(value ?? '')

  // Plain text contains no LaTeX delimiters/commands; return it untouched.
  // This prevents formatting logic from ever altering ordinary prose.
  if (!/[\\$]/.test(text)) return text

  // Remove common LaTeX wrappers/commands without changing normal text.
  text = text.replace(/\\text(?:sf|rm|bf|it)?\{([^{}]*)\}/g, '$1')
  text = text.replace(/\\mathrm\{([^{}]*)\}/g, '$1')
  text = text.replace(/\\operatorname\{([^{}]*)\}/g, '$1')

  // Convert simple fractions: \\frac{a}{b} -> (a) / (b)
  for (let i = 0; i < 5; i += 1) {
    const next = text.replace(/\\frac\{([^{}]*)\}\{([^{}]*)\}/g, '($1) / ($2)')
    if (next === text) break
    text = next
  }

  // Common math symbols/commands.
  text = text
    .replace(/\\sqrt\{([^{}]*)\}/g, '√($1)')
    .replace(/\\sqrt\s+([A-Za-z0-9]+)/g, '√$1')
    .replace(/\\leq(?![A-Za-z])/g, '≤')
    .replace(/\\le(?![A-Za-z])/g, '≤')
    .replace(/\\geq(?![A-Za-z])/g, '≥')
    .replace(/\\ge(?![A-Za-z])/g, '≥')
    .replace(/\\neq/g, '≠')
    .replace(/\\times/g, '×')
    .replace(/\\cdot/g, '·')
    .replace(/\\pm/g, '±')
    .replace(/\\infty/g, '∞')
    .replace(/\\Omega/g, 'Ω')
    .replace(/\\Delta/g, 'Δ')
    .replace(/\\Sigma/g, 'Σ')
    .replace(/\\pi/g, 'π')
    // Explicitly handle LaTeX vertical bars only. These patterns cannot match
    // an empty string, so they cannot insert | between ordinary characters.
    .replace(/\\left\|/g, '|')
    .replace(/\\right\|/g, '|')
    .replace(/\\mid/g, '|')
    .replace(/\\left/g, '')
    .replace(/\\right/g, '')
    .replace(/\\,/g, ' ')
    .replace(/\\!/g, '')
    .replace(/\\quad/g, ' ')
    .replace(/\\qquad/g, '  ')

  // Simple superscripts/subscripts.
  text = text.replace(/\^\{([^{}]+)\}/g, '^$1')
  text = text.replace(/_\{([^{}]+)\}/g, '_$1')

  // Remove math delimiters only; preserve the actual content.
  text = text
    .replace(/\$+/g, '')
    .replace(/\\\(/g, '')
    .replace(/\\\)/g, '')
    .replace(/\\\[/g, '')
    .replace(/\\\]/g, '')
    .replace(/\\\\/g, ' ')
    .replace(/\{([^{}]*)\}/g, '$1')
    .replace(/\s{2,}/g, ' ')
    .trim()

  return text
}

function Practice({ onBack, initialPreset = null }) {
  const [exam, setExam] = useState('')
  const [subject, setSubject] = useState('')
  const [topic, setTopic] = useState('')
  const [difficulty, setDifficulty] = useState('')
  const [questionCount, setQuestionCount] = useState(10)

  const [exams, setExams] = useState([])
  const [allSubjects, setAllSubjects] = useState([])
  const [allTopics, setAllTopics] = useState([])
  const [difficultyLevels, setDifficultyLevels] = useState([])

  const [questions, setQuestions] = useState([])
  const [loading, setLoading] = useState(false)
  const [masterDataLoading, setMasterDataLoading] = useState(true)
  const [error, setError] = useState('')

  const [sessionId, setSessionId] = useState(null)

  const [currentQuestion, setCurrentQuestion] = useState(0)
  const [answers, setAnswers] = useState({})
  const [reviewByQuestionId, setReviewByQuestionId] = useState({})
  const [submitted, setSubmitted] = useState(false)
  const [score, setScore] = useState(0)
  const [scorePercentage, setScorePercentage] = useState(0)
  const [submitLoading, setSubmitLoading] = useState(false)

  // ============================================================
  // LOAD MASTER DATA
  // ============================================================

  useEffect(() => {
    let cancelled = false

    const loadMasterData = async () => {
      setMasterDataLoading(true)
      setError('')

      try {
        const [
          profilesResult,
          subjectsResult,
          topicsResult,
          difficultiesResult,
        ] = await Promise.all([
          supabase
            .from('exam_profiles')
            .select('id, exam_code, exam_name')
            .eq('active', true)
            .in('exam_code', ['JEE', 'NEET', 'GATE'])
            .order('exam_code'),

          supabase
            .from('exam_subjects')
            .select(
              'id, exam_profile_id, subject_code, subject_name, sort_order'
            )
            .eq('active', true)
            .order('sort_order'),

          supabase
            .from('topics')
            .select(
              'id, exam_profile_id, exam_subject_id, topic_code, topic_name, sort_order'
            )
            .eq('active', true)
            .order('sort_order'),

          supabase
            .from('exam_difficulty_levels')
            .select(
              'id, exam_profile_id, difficulty_code, display_name, rank'
            )
            .eq('active', true)
            .in('display_name', ['Easy', 'Medium', 'Hard'])
            .order('rank'),
        ])

        if (profilesResult.error) throw profilesResult.error
        if (subjectsResult.error) throw subjectsResult.error
        if (topicsResult.error) throw topicsResult.error
        if (difficultiesResult.error) throw difficultiesResult.error

        if (cancelled) return

        const loadedExams = profilesResult.data || []
        const loadedSubjects = subjectsResult.data || []
        const loadedTopics = topicsResult.data || []
        const loadedDifficulties = difficultiesResult.data || []

        if (loadedExams.length === 0) {
          throw new Error(
            'No JEE, NEET, or GATE exam profiles were found in Supabase.'
          )
        }

        setExams(loadedExams)
        setAllSubjects(loadedSubjects)
        setAllTopics(loadedTopics)
        setDifficultyLevels(loadedDifficulties)

        const firstExam = loadedExams[0]

        const firstSubject =
          loadedSubjects
            .filter(
              (item) => item.exam_profile_id === firstExam.id
            )
            .sort((a, b) => a.sort_order - b.sort_order)[0]

        const firstTopic = firstSubject
          ? loadedTopics
              .filter(
                (item) =>
                  item.exam_profile_id === firstExam.id &&
                  item.exam_subject_id === firstSubject.id
              )
              .sort((a, b) => a.sort_order - b.sort_order)[0]
          : null

        const firstDifficulty =
          loadedDifficulties
            .filter(
              (item) => item.exam_profile_id === firstExam.id
            )
            .sort((a, b) => a.rank - b.rank)[0]

        const resolvedPreset = initialPreset
          ? resolvePracticePreset(
              initialPreset,
              loadedExams,
              loadedSubjects,
              loadedTopics,
              loadedDifficulties,
            )
          : null

        if (resolvedPreset) {
          setExam(resolvedPreset.exam)
          setSubject(resolvedPreset.subject)
          setTopic(resolvedPreset.topic)
          setDifficulty(resolvedPreset.difficulty)
          setQuestionCount(resolvedPreset.questionCount)
        } else {
          setExam(firstExam.exam_code)
          setSubject(firstSubject?.subject_name || '')
          setTopic(firstTopic?.topic_name || '')
          setDifficulty(firstDifficulty?.display_name || '')

          if (initialPreset) {
            setError(
              'That recommended MCQ set is no longer available. Choose from the current options below.',
            )
          }
        }
      } catch (err) {
        if (!cancelled) {
          console.error('Master data loading error:', err)
          setError(
            err.message ||
              'Unable to load practice configuration from Supabase.'
          )
        }
      } finally {
        if (!cancelled) {
          setMasterDataLoading(false)
        }
      }
    }

    loadMasterData()

    return () => {
      cancelled = true
    }
  }, [initialPreset])

  // ============================================================
  // DERIVED MASTER DATA
  // ============================================================

  const selectedExam = useMemo(
    () => exams.find((item) => item.exam_code === exam),
    [exams, exam]
  )

  const subjects = useMemo(
    () =>
      selectedExam
        ? allSubjects
            .filter(
              (item) => item.exam_profile_id === selectedExam.id
            )
            .sort((a, b) => a.sort_order - b.sort_order)
        : [],
    [allSubjects, selectedExam]
  )

  const selectedSubject = useMemo(
    () =>
      subjects.find((item) => item.subject_name === subject),
    [subjects, subject]
  )

  const topics = useMemo(
    () =>
      selectedSubject
        ? allTopics
            .filter(
              (item) =>
                item.exam_profile_id === selectedExam?.id &&
                item.exam_subject_id === selectedSubject.id
            )
            .sort((a, b) => a.sort_order - b.sort_order)
        : [],
    [allTopics, selectedExam, selectedSubject]
  )

  const availableDifficulties = useMemo(
    () =>
      selectedExam
        ? difficultyLevels
            .filter(
              (item) => item.exam_profile_id === selectedExam.id
            )
            .sort((a, b) => a.rank - b.rank)
        : [],
    [difficultyLevels, selectedExam]
  )

  // ============================================================
  // EXAM CHANGE
  // ============================================================

  const handleExamChange = (selectedExamCode) => {
    const selectedProfile = exams.find(
      (item) => item.exam_code === selectedExamCode
    )

    if (!selectedProfile) return

    const firstSubject =
      allSubjects
        .filter(
          (item) =>
            item.exam_profile_id === selectedProfile.id
        )
        .sort((a, b) => a.sort_order - b.sort_order)[0]

    const firstTopic = firstSubject
      ? allTopics
          .filter(
            (item) =>
              item.exam_profile_id === selectedProfile.id &&
              item.exam_subject_id === firstSubject.id
          )
          .sort((a, b) => a.sort_order - b.sort_order)[0]
      : null

    const firstDifficulty =
      difficultyLevels
        .filter(
          (item) =>
            item.exam_profile_id === selectedProfile.id
        )
        .sort((a, b) => a.rank - b.rank)[0]

    setExam(selectedExamCode)
    setSubject(firstSubject?.subject_name || '')
    setTopic(firstTopic?.topic_name || '')
    setDifficulty(firstDifficulty?.display_name || '')
  }

  // ============================================================
  // SUBJECT CHANGE
  // ============================================================

  const handleSubjectChange = (selectedSubjectName) => {
    const selectedSubjectItem = subjects.find(
      (item) => item.subject_name === selectedSubjectName
    )

    const firstTopic = selectedSubjectItem
      ? allTopics
          .filter(
            (item) =>
              item.exam_profile_id === selectedExam?.id &&
              item.exam_subject_id === selectedSubjectItem.id
          )
          .sort((a, b) => a.sort_order - b.sort_order)[0]
      : null

    setSubject(selectedSubjectName)
    setTopic(firstTopic?.topic_name || '')
  }

  // ============================================================
  // START PRACTICE
  // ============================================================

  const handleGenerate = async (e) => {
    e.preventDefault()

    if (
      !exam ||
      !subject ||
      !topic ||
      !difficulty ||
      !questionCount
    ) {
      setError('Please complete all practice selections.')
      return
    }

    setLoading(true)
    setError('')
    setQuestions([])
    setSessionId(null)
    setCurrentQuestion(0)
    setAnswers({})
    setReviewByQuestionId({})
    setSubmitted(false)
    setScore(0)
    setScorePercentage(0)

    const configuration = {
      exam,
      subject,
      topic,
      difficulty,
      question_type: 'MCQ',
      question_count: questionCount,
    }

    try {
      const {
        data: { session },
      } = await supabase.auth.getSession()

      if (!session) {
        throw new Error(
          'No active Supabase session. Please log in again.'
        )
      }

      if (!session.access_token) {
        throw new Error(
          'Supabase session exists, but access token is missing.'
        )
      }

      // Fetch matching MCQ questions from the backend.
      const response = await fetch(
        `${API_BASE_URL}/practice/generate`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${session.access_token}`,
          },
          body: JSON.stringify(configuration),
        }
      )

      if (!response.ok) {
        const errorData = await response
          .json()
          .catch(() => null)

        throw new Error(
          errorData?.detail ||
            `Practice request failed with status ${response.status}`
        )
      }

      const data = await response.json()
      const generatedQuestions = data.questions || []

      if (generatedQuestions.length === 0) {
        throw new Error(
          'No questions are available for this configuration.'
        )
      }

      // Create the authenticated practice session.
      const sessionResponse = await fetch(
        `${API_BASE_URL}/practice/sessions`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${session.access_token}`,
          },
          body: JSON.stringify(configuration),
        }
      )

      if (!sessionResponse.ok) {
        const sessionErrorData = await sessionResponse
          .json()
          .catch(() => null)

        throw new Error(
          sessionErrorData?.detail ||
            `Practice session creation failed with status ${sessionResponse.status}`
        )
      }

      const sessionData = await sessionResponse.json()

      if (!sessionData.session_id) {
        throw new Error(
          'Practice session was created but no session ID was returned.'
        )
      }

      setSessionId(sessionData.session_id)
      setQuestions(generatedQuestions)
    } catch (err) {
      console.error('Practice generation/session error:', err)

      setError(
        err.message ||
          'Unable to create the practice session.'
      )

      setSessionId(null)
    } finally {
      setLoading(false)
    }
  }

  // ============================================================
  // ANSWER SELECTION
  // ============================================================

  const handleAnswerSelect = (option) => {
    if (submitted) return

    setAnswers((previousAnswers) => ({
      ...previousAnswers,
      [currentQuestion]: option,
    }))
  }

  // ============================================================
  // NAVIGATION
  // ============================================================

  const handleNext = () => {
    if (currentQuestion < questions.length - 1) {
      setCurrentQuestion((previous) => previous + 1)
    }
  }

  const handlePrevious = () => {
    if (currentQuestion > 0) {
      setCurrentQuestion((previous) => previous - 1)
    }
  }

  // ============================================================
  // SUBMIT
  // ============================================================

  const handleSubmit = async () => {
    if (submitLoading || submitted) return

    if (!sessionId) {
      setError(
        'Practice session ID is missing. Please start a new practice session.'
      )
      return
    }

    if (questions.length === 0) {
      setError('There are no questions to submit.')
      return
    }

    setSubmitLoading(true)
    setError('')

    try {
      const {
        data: { session },
      } = await supabase.auth.getSession()

      if (!session) {
        throw new Error(
          'No active Supabase session. Please log in again.'
        )
      }

      if (!session.access_token) {
        throw new Error(
          'Supabase session exists, but access token is missing.'
        )
      }

      const submissionAnswers = questions.map(
        (question, index) => ({
          question_id: question.id,
          selected_answer_text:
            answers[index] || null,
          time_taken_seconds: null,
        })
      )

      const response = await fetch(
        `${API_BASE_URL}/practice/sessions/${sessionId}/submit`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            Authorization: `Bearer ${session.access_token}`,
          },
          body: JSON.stringify({
            answers: submissionAnswers,
          }),
        }
      )

      if (!response.ok) {
        const errorData = await response
          .json()
          .catch(() => null)

        throw new Error(
          errorData?.detail ||
            `Practice submission failed with status ${response.status}`
        )
      }

      const result = await response.json()

      setScore(result.correct_count ?? 0)
      setScorePercentage(result.percentage ?? 0)
      setReviewByQuestionId(
        Object.fromEntries(
          (result.reviews || []).map((review) => [
            review.question_id,
            review,
          ])
        )
      )
      setSubmitted(true)
    } catch (err) {
      console.error('Practice submission error:', err)

      setError(
        err.message ||
          'Unable to submit the practice session.'
      )
    } finally {
      setSubmitLoading(false)
    }
  }

  // ============================================================
  // RESET
  // ============================================================

  const resetPractice = () => {
    setQuestions([])
    setSessionId(null)
    setCurrentQuestion(0)
    setAnswers({})
    setReviewByQuestionId({})
    setSubmitted(false)
    setScore(0)
    setScorePercentage(0)
    setError('')
  }

  const answeredCount = Object.keys(answers).length

  const progressPercentage =
    questions.length > 0
      ? ((currentQuestion + 1) / questions.length) * 100
      : 0

  // ============================================================
  // UI
  // ============================================================

  return (
    <div className="practice-page">
      <header className="practice-topbar">
        <button
          className="back-button"
          onClick={onBack}
        >
          ← Dashboard
        </button>

        <div className="practice-brand">
          <div className="practice-brand-mark">
            Q
          </div>
          <span>QGenAI</span>
        </div>
      </header>

      <main className="practice-content">
        {masterDataLoading ? (
          <div className="dashboard-loading">
            <div className="loading-spinner"></div>
            <p>Loading practice configuration...</p>
          </div>
        ) : (
          <>
            {questions.length === 0 ? (
              <section>
                <div className="practice-heading">
                  <span className="practice-kicker">
                    PRACTICE
                  </span>

                  <h1>
                    Build your practice session.
                  </h1>

                  <p>
                    Choose your competitive exam,
                    focus area, difficulty, and
                    number of MCQ questions.
                  </p>
                </div>

                <form
                  className="practice-form"
                  onSubmit={handleGenerate}
                >
                  <section className="setup-section">
                    <div className="setup-number">01</div>

                    <div className="setup-content">
                      <label>
                        What are you preparing for?
                      </label>

                      <p className="setup-description">
                        Select the competitive examination
                        you are preparing for.
                      </p>

                      <div className="exam-grid" role="group" aria-label="Choose an exam">
                        {exams.map((item) => (
                          <button
                            type="button"
                            key={item.id}
                            className={`exam-option ${
                              exam === item.exam_code
                                ? 'selected'
                                : ''
                            }`}
                            aria-pressed={exam === item.exam_code}
                            onClick={() =>
                              handleExamChange(
                                item.exam_code
                              )
                            }
                          >
                            <strong>
                              {item.exam_code}
                            </strong>
                          </button>
                        ))}
                      </div>
                    </div>
                  </section>

                  <section className="setup-section">
                    <div className="setup-number">02</div>

                    <div className="setup-content">
                      <label htmlFor="practice-subject">Choose a subject</label>

                      <p className="setup-description">
                        Select the subject you want
                        to practice.
                      </p>

                      <select
                        id="practice-subject"
                        value={subject}
                        onChange={(e) =>
                          handleSubjectChange(
                            e.target.value
                          )
                        }
                        className="setup-select"
                      >
                        {subjects.map((item) => (
                          <option
                            key={item.id}
                            value={item.subject_name}
                          >
                            {item.subject_name}
                          </option>
                        ))}
                      </select>
                    </div>
                  </section>

                  <section className="setup-section">
                    <div className="setup-number">03</div>

                    <div className="setup-content">
                      <label htmlFor="practice-topic">Select a topic</label>

                      <p className="setup-description">
                        Start with a specific topic to
                        keep your practice focused.
                      </p>

                      <select
                        id="practice-topic"
                        value={topic}
                        onChange={(e) =>
                          setTopic(e.target.value)
                        }
                        className="setup-select"
                      >
                        {topics.map((item) => (
                          <option
                            key={item.id}
                            value={item.topic_name}
                          >
                            {item.topic_name}
                          </option>
                        ))}
                      </select>
                    </div>
                  </section>

                  <section className="setup-section">
                    <div className="setup-number">04</div>

                    <div className="setup-content">
                      <label>Choose difficulty</label>

                      <p className="setup-description">
                        Set the difficulty level for
                        your practice questions.
                      </p>

                      <div className="difficulty-grid" role="group" aria-label="Choose a difficulty">
                        {availableDifficulties.map(
                          (level) => (
                            <button
                              type="button"
                              key={level.id}
                              className={`difficulty-option ${
                                difficulty ===
                                level.display_name
                                  ? 'selected'
                                  : ''
                              }`}
                              aria-pressed={difficulty === level.display_name}
                              onClick={() =>
                                setDifficulty(
                                  level.display_name
                                )
                              }
                            >
                              {level.display_name}
                            </button>
                          )
                        )}
                      </div>
                    </div>
                  </section>

                  <section className="setup-section">
                    <div className="setup-number">05</div>

                    <div className="setup-content">
                      <label>Question type</label>

                      <p className="setup-description">
                        QGenAI currently supports MCQ
                        practice.
                      </p>

                      <div className="difficulty-grid" role="group" aria-label="Question type">
                        <button
                          type="button"
                          className="difficulty-option selected"
                          aria-pressed="true"
                          disabled
                        >
                          MCQ
                        </button>
                      </div>
                    </div>
                  </section>

                  <section className="setup-section">
                    <div className="setup-number">06</div>

                    <div className="setup-content">
                      <label>Number of questions</label>

                      <p className="setup-description">
                        Choose how many questions you
                        want to solve.
                      </p>

                      <div className="question-count-grid" role="group" aria-label="Choose a question count">
                        {[1, 5, 10, 15, 20].map(
                          (count) => (
                            <button
                              type="button"
                              key={count}
                              className={`count-option ${
                                questionCount === count
                                  ? 'selected'
                                  : ''
                              }`}
                              aria-pressed={questionCount === count}
                              onClick={() =>
                                setQuestionCount(count)
                              }
                            >
                              {count}
                            </button>
                          )
                        )}
                      </div>
                    </div>
                  </section>

                  {error && (
                    <div className="practice-error" role="alert">
                      {error}
                    </div>
                  )}

                  <section className="practice-summary">
                    <div>
                      <span>YOUR SESSION</span>

                      <strong>
                        {exam} · {subject}
                      </strong>

                      <p>
                        {topic} · {difficulty} · MCQ ·{' '}
                        {questionCount} questions
                      </p>
                    </div>

                    <button
                      type="submit"
                      className="generate-button"
                      disabled={
                        loading ||
                        !exam ||
                        !subject ||
                        !topic ||
                        !difficulty
                      }
                    >
                      {loading
                        ? 'Loading...'
                        : 'Start Practice'}

                      <span>
                        {loading ? '...' : '→'}
                      </span>
                    </button>
                  </section>
                </form>
              </section>
            ) : submitted ? (
              <section className="result-section">
                <div className="practice-heading">
                  <span className="practice-kicker">
                    PRACTICE COMPLETE
                  </span>

                  <h1>Your results are ready.</h1>

                  <p>
                    Here is your performance for this
                    practice session.
                  </p>
                </div>

                <div className="result-card">
                  <div className="result-label">
                    YOUR SCORE
                  </div>

                  <div className="result-score">
                    {score} / {questions.length}
                  </div>

                  <div className="result-percentage">
                    {Math.round(scorePercentage)}%
                  </div>

                  <div className="result-stats">
                    <div>
                      <span>Correct</span>
                      <strong>{score}</strong>
                    </div>

                    <div>
                      <span>Incorrect</span>
                      <strong>
                        {Math.max(0, answeredCount - score)}
                      </strong>
                    </div>

                    <div>
                      <span>Unanswered</span>
                      <strong>{questions.length - answeredCount}</strong>
                    </div>
                  </div>
                </div>

                <div className="review-section">
                  <div className="review-header">
                    <span className="practice-kicker">
                      ANSWER REVIEW
                    </span>

                    <h2>
                      Review your responses.
                    </h2>
                  </div>

                  <div className="review-list">
                    {questions.map(
                      (question, index) => {
                        const userAnswer =
                          answers[index]
                        const review =
                          reviewByQuestionId[question.id]
                        const isAnswered =
                          typeof userAnswer === 'string' && userAnswer.trim() !== ''
                        const isCorrect =
                          review?.is_correct === true

                        return (
                          <article
                            className="review-card"
                            key={question.id}
                          >
                            <div className="review-question-number">
                              Question {index + 1}
                            </div>

                            <h3>
                              {formatDisplayText(question.question)}
                            </h3>

                            <div
                              className={`review-result ${
                                isCorrect
                                  ? 'correct'
                                  : isAnswered
                                    ? 'incorrect'
                                    : 'unanswered'
                              }`}
                            >
                              {isCorrect
                                ? '✓ Correct'
                                : isAnswered
                                  ? '✕ Incorrect'
                                  : 'Not answered'}
                            </div>

                            <div className="review-answer">
                              <p>
                                <strong>
                                  Your answer:
                                </strong>{' '}
                                {formatDisplayText(
                                  userAnswer || 'Not answered'
                                )}
                              </p>

                              <p>
                                <strong>
                                  Correct answer:
                                </strong>{' '}
                                {formatDisplayText(
                                  review?.correct_answer ||
                                    'Correct answer unavailable.'
                                )}
                              </p>
                            </div>

                            <div className="review-explanation">
                              <strong>
                                Explanation
                              </strong>

                              <p>
                                {formatDisplayText(
                                  review?.explanation ||
                                    'No explanation is available for this question.'
                                )}
                              </p>
                            </div>
                          </article>
                        )
                      }
                    )}
                  </div>
                </div>

                <div className="result-actions">
                  <button
                    type="button"
                    className="back-button"
                    onClick={resetPractice}
                  >
                    ← New Practice
                  </button>

                  <button
                    type="button"
                    className="generate-button"
                    onClick={resetPractice}
                  >
                    Try Again
                    <span>→</span>
                  </button>
                </div>
              </section>
            ) : (
              <section className="questions-section">
                <div className="practice-heading">
                  <span className="practice-kicker">
                    PRACTICE SESSION
                  </span>

                  <h1>
                    {exam} · {subject}
                  </h1>

                  <p>
                    {topic} · {difficulty} · MCQ
                  </p>
                </div>

                <div className="practice-progress">
                  <div className="progress-info">
                    <span>
                      QUESTION {currentQuestion + 1}{' '}
                      OF {questions.length}
                    </span>

                    <span>
                      {Math.round(progressPercentage)}%
                    </span>
                  </div>

                  <div
                    className="progress-track"
                    role="progressbar"
                    aria-label="Practice question progress"
                    aria-valuemin={0}
                    aria-valuemax={100}
                    aria-valuenow={Math.round(progressPercentage)}
                  >
                    <div
                      className="progress-fill"
                      style={{
                        width: `${progressPercentage}%`,
                      }}
                    />
                  </div>
                </div>

                <article className="question-card">
                  <div className="question-number">
                    Question {currentQuestion + 1}
                  </div>

                  <h2>
                    {formatDisplayText(
                      questions[currentQuestion].question
                    )}
                  </h2>

                  <div
                    className="question-options"
                    role="group"
                    aria-label={`Answer choices for question ${currentQuestion + 1}`}
                  >
                    {questions[
                      currentQuestion
                    ].options.map(
                      (option, optionIndex) => (
                        <button
                          type="button"
                          key={option}
                          className={`question-option ${
                            answers[currentQuestion] ===
                            option
                              ? 'selected'
                              : ''
                          }`}
                          aria-pressed={answers[currentQuestion] === option}
                          onClick={() =>
                            handleAnswerSelect(option)
                          }
                        >
                          <span className="option-marker">
                            {String.fromCharCode(
                              65 + optionIndex
                            )}
                          </span>

                          {formatDisplayText(option)}
                        </button>
                      )
                    )}
                  </div>
                </article>

                <div className="question-navigation">
                  <button
                    type="button"
                    className="back-button"
                    onClick={handlePrevious}
                    disabled={currentQuestion === 0}
                  >
                    ← Previous
                  </button>

                  <div className="answered-status">
                    {answeredCount} / {questions.length}{' '}
                    answered
                  </div>

                  {currentQuestion ===
                  questions.length - 1 ? (
                    <button
                      type="button"
                      className="generate-button"
                      onClick={handleSubmit}
                      disabled={submitLoading}
                    >
                      {submitLoading
                        ? 'Submitting...'
                        : 'Submit Practice'}

                      <span>
                        {submitLoading ? '...' : '✓'}
                      </span>
                    </button>
                  ) : (
                    <button
                      type="button"
                      className="generate-button"
                      onClick={handleNext}
                    >
                      Next
                      <span>→</span>
                    </button>
                  )}
                </div>

                {error && (
                  <div className="practice-error" role="alert">
                    {error}
                  </div>
                )}

                <button
                  type="button"
                  className="back-button"
                  onClick={resetPractice}
                >
                  ← Back to configuration
                </button>
              </section>
            )}
          </>
        )}
      </main>
    </div>
  )
}

export default Practice
