import { lazy, Suspense, useEffect, useMemo, useState } from 'react'

import { supabase } from '../lib/supabaseClient'
import {
  buildPracticeAnalytics,
  fetchAllPages,
  formatPercent,
  fetchRowsForIds,
} from '../lib/practiceAnalytics'
import { fetchTutorOverview } from '../api/tutor'
import AppIcon from '../components/AppIcon.jsx'
import '../App.css'

const Analytics = lazy(() => import('./Analytics.jsx'))
const Tutor = lazy(() => import('./Tutor.jsx'))

function ViewLoading({ message }) {
  return (
    <div className="dashboard-view-loading" role="status" aria-live="polite">
      <span className="loading-spinner" aria-hidden="true" />
      <p>{message}</p>
    </div>
  )
}

function Dashboard({ user, onLogout, onStartPractice }) {

  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(true)
  const [activeView, setActiveView] = useState('overview')
  const [hasVisitedAnalytics, setHasVisitedAnalytics] = useState(false)
  const [hasVisitedTutor, setHasVisitedTutor] = useState(false)
  const [practiceActivity, setPracticeActivity] = useState(null)
  const [analyticsLoading, setAnalyticsLoading] = useState(true)
  const [analyticsError, setAnalyticsError] = useState('')
  const [tutorOverview, setTutorOverview] = useState(null)
  const [tutorLoading, setTutorLoading] = useState(true)
  const [tutorError, setTutorError] = useState('')


  useEffect(() => {

    const fetchProfile = async () => {

      if (!user?.id) {
        setLoading(false)
        return
      }


      const { data, error } = await supabase
        .from('profiles')
        .select('display_name')
        .eq('id', user.id)
        .single()


      if (error) {
        console.error('Profile error:', error)
      } else {
        setProfile(data)
      }


      setLoading(false)
    }


    fetchProfile()

  }, [user])


  useEffect(() => {

    let isActive = true

    const fetchPracticeActivity = async () => {
      if (!user?.id) {
        setPracticeActivity({ sessions: [], attempts: [] })
        setAnalyticsLoading(false)
        return
      }

      setAnalyticsLoading(true)
      setAnalyticsError('')

      try {
        const loadUserRows = (table, columns) => fetchAllPages(
          ({ after, limit }) => {
            let query = supabase
              .from(table)
              .select(columns)
              .eq('user_id', user.id)
              .order('id', { ascending: true })
              .limit(limit)
            if (after !== null) query = query.gt('id', after)
            return query
          },
        )

        const [rawSessions, rawAttempts] = await Promise.all([
          loadUserRows(
            'practice_sessions',
            'id, exam_profile_id, exam_subject_id, topic_id, requested_question_type_id, requested_difficulty_level_id, question_count, session_status, started_at, completed_at, updated_at',
          ),
          loadUserRows(
            'practice_attempts',
            'id, practice_session_id, is_correct, answered_at, selected_option_id, selected_answer_text',
          ),
        ])

        if (rawSessions.length === 0) {
          if (isActive) {
            setPracticeActivity({ sessions: [], attempts: [] })
          }
          return
        }

        const subjectIds = [...new Set(
          rawSessions.map((session) => session.exam_subject_id).filter(Boolean)
        )]
        const topicIds = [...new Set(
          rawSessions.map((session) => session.topic_id).filter(Boolean)
        )]
        const difficultyIds = [...new Set(
          rawSessions
            .map((session) => session.requested_difficulty_level_id)
            .filter(Boolean)
        )]
        const questionTypeIds = [...new Set(
          rawSessions
            .map((session) => session.requested_question_type_id)
            .filter(Boolean)
        )]

        const fetchLookupRows = (table, columns, ids) => fetchRowsForIds(
          ids,
          (batch) => supabase.from(table).select(columns).in('id', batch),
        )

        const [profilesResult, subjectRows, topicRows, difficultyRows, questionTypeRows] =
          await Promise.all([
            supabase
              .from('exam_profiles')
              .select('id, exam_code, exam_name')
              .in('exam_code', ['JEE', 'NEET', 'GATE']),
            fetchLookupRows('exam_subjects', 'id, subject_name', subjectIds),
            fetchLookupRows('topics', 'id, topic_name', topicIds),
            fetchLookupRows('exam_difficulty_levels', 'id, display_name', difficultyIds),
            fetchLookupRows('exam_question_types', 'id, type_code', questionTypeIds),
          ])

        if (profilesResult.error) throw profilesResult.error

        const profileById = new Map(
          (profilesResult.data || []).map((item) => [item.id, item])
        )
        const subjectById = new Map(
          subjectRows.map((item) => [item.id, item.subject_name])
        )
        const topicById = new Map(
          topicRows.map((item) => [item.id, item.topic_name])
        )
        const difficultyById = new Map(
          difficultyRows.map((item) => [item.id, item.display_name])
        )
        const questionTypeById = new Map(
          questionTypeRows.map((item) => [item.id, item.type_code])
        )
        const supportedSessions = rawSessions
          .filter((session) => profileById.has(session.exam_profile_id))
          .map((session) => ({
            ...session,
            exam_code: profileById.get(session.exam_profile_id).exam_code,
            exam_name: profileById.get(session.exam_profile_id).exam_name,
            subject_name: subjectById.get(session.exam_subject_id),
            topic_name: topicById.get(session.topic_id),
            difficulty_name: difficultyById.get(
              session.requested_difficulty_level_id
            ),
            question_type_code: questionTypeById.get(
              session.requested_question_type_id
            ),
          }))
        const supportedSessionIds = new Set(
          supportedSessions.map((session) => session.id)
        )
        const supportedAttempts = rawAttempts.filter((attempt) =>
          supportedSessionIds.has(attempt.practice_session_id)
        )

        if (isActive) {
          setPracticeActivity({
            sessions: supportedSessions,
            attempts: supportedAttempts,
          })
        }
      } catch (error) {
        console.error('Practice analytics error:', error)
        if (isActive) {
          setPracticeActivity(null)
          setAnalyticsError('Unable to load your practice data. Please refresh to try again.')
        }
      } finally {
        if (isActive) setAnalyticsLoading(false)
      }
    }

    fetchPracticeActivity()

    return () => {
      isActive = false
    }
  }, [user?.id])


  useEffect(() => {
    let isActive = true

    const loadTutorOverview = async () => {
      if (!user?.id) {
        setTutorOverview(null)
        setTutorLoading(false)
        return
      }

      setTutorLoading(true)
      setTutorError('')

      try {
        const { data: { session } } = await supabase.auth.getSession()
        if (!session?.access_token) {
          throw new Error('Your sign-in session has expired. Please sign in again.')
        }

        const overview = await fetchTutorOverview(session.access_token)
        if (isActive) setTutorOverview(overview)
      } catch (error) {
        if (isActive) {
          setTutorOverview(null)
          setTutorError(error.message || 'Unable to load your tutor statistics.')
        }
      } finally {
        if (isActive) setTutorLoading(false)
      }
    }

    loadTutorOverview()

    return () => {
      isActive = false
    }
  }, [user?.id])


  const analytics = useMemo(
    () => practiceActivity
      ? buildPracticeAnalytics(practiceActivity.sessions, practiceActivity.attempts)
      : null,
    [practiceActivity]
  )

  const showView = (view) => {
    setActiveView(view)
    if (view === 'analytics') setHasVisitedAnalytics(true)
    if (view === 'tutor') setHasVisitedTutor(true)
  }


  const handleLogout = async () => {

    const { error } = await supabase.auth.signOut()


    if (error) {
      console.error(error)
      return
    }


    onLogout()
  }


  if (loading) {

    return (
      <div className="dashboard-loading">

        <div className="loading-spinner" />

        <p>
          Preparing your QGenAI workspace...
        </p>

      </div>
    )
  }


  const displayName = profile?.display_name || 'Student'
  const initial = displayName.charAt(0).toUpperCase()


  return (

    <div className="qgenai-dashboard">


      {/* =====================================================
          SIDEBAR
          ===================================================== */}

      <aside className="dashboard-sidebar">

        <div>

          {/* BRAND */}

          <div className="sidebar-brand">

            <div className="brand-mark">
              Q
            </div>


            <div>

              <div className="sidebar-logo">
                QGenAI
              </div>

              <div className="sidebar-subtitle">
                JEE · NEET · GATE Prep
              </div>

            </div>

          </div>


          {/* NAVIGATION */}

          <nav className="dashboard-nav" aria-label="Main navigation">

            <div className="nav-heading">
              WORKSPACE
            </div>


            {/* OVERVIEW */}

            <button
              className={`nav-item ${activeView === 'overview' ? 'active' : ''}`}
              type="button"
              aria-current={activeView === 'overview' ? 'page' : undefined}
              onClick={() => showView('overview')}
            >

              <span className="nav-icon">
                <AppIcon name="overview" />
              </span>

              Overview

            </button>


            {/* PRACTICE */}

            <button
              className="nav-item"
              type="button"
              onClick={() => onStartPractice()}
            >

              <span className="nav-icon">
                <AppIcon name="practice" />
              </span>

              Practice

            </button>


            <button
              className={`nav-item ${activeView === 'tutor' ? 'active' : ''}`}
              type="button"
              aria-current={activeView === 'tutor' ? 'page' : undefined}
              onClick={() => showView('tutor')}
            >

              <span className="nav-icon">
                <AppIcon name="tutor" />
              </span>

              AI Tutor

            </button>


            {/* ANALYTICS */}

            <button
              className={`nav-item ${activeView === 'analytics' ? 'active' : ''}`}
              type="button"
              aria-current={activeView === 'analytics' ? 'page' : undefined}
              onClick={() => showView('analytics')}
            >

              <span className="nav-icon">
                <AppIcon name="analytics" />
              </span>

              Analytics

            </button>

          </nav>

        </div>


        {/* SIDEBAR USER */}

        <div className="sidebar-bottom">

          <div className="sidebar-user">

            <div className="user-avatar">
              {initial}
            </div>


            <div className="sidebar-user-info">

              <strong>
                {displayName}
              </strong>

              <span>
                Student
              </span>

            </div>

          </div>


          <button
            className="sidebar-logout"
            type="button"
            onClick={handleLogout}
          >
            Logout
          </button>

        </div>

      </aside>



      {/* =====================================================
          MAIN
          ===================================================== */}

      <main className="dashboard-main">


        {/* =================================================
            TOP BAR
            ================================================= */}

        <header className="dashboard-topbar">

          <div>

            <span className="topbar-label">
              QGenAI / {activeView === 'analytics'
                ? 'Analytics'
                : activeView === 'tutor'
                  ? 'AI Tutor'
                  : 'Overview'}
            </span>

          </div>


          <div className="topbar-right">

            <div className="topbar-status">

              <span className="status-dot" />

              Signed in

            </div>


            <div className="topbar-user">

              <div className="topbar-avatar">
                {initial}
              </div>

              <span>
                {displayName}
              </span>

            </div>

          </div>

        </header>



        {/* =================================================
            DASHBOARD CONTENT
            ================================================= */}

        <div className="dashboard-content">

          {activeView === 'overview' && (
            <>


          {/* =================================================
              WELCOME
              ================================================= */}

          <section className="dashboard-welcome">

            <div>

              <span className="welcome-label">
                PERSONAL LEARNING SPACE
              </span>


              <h1>

                Welcome, {displayName}

                <span className="welcome-wave">
                  👋
                </span>

              </h1>


              <p>
                Build consistency, practice smarter, and improve
                your exam readiness one session at a time.
              </p>

            </div>


            <div className="welcome-date">

              <span>
                YOUR WORKSPACE
              </span>

              <strong>
                QGenAI
              </strong>

            </div>

          </section>



          {/* =================================================
              PRACTICE INTRO
              ================================================= */}

          <section
            className="ai-tutor-section"
          >

            <div className="ai-tutor-card">


              {/* LEFT CONTENT */}

              <div className="ai-tutor-content">


                <div className="ai-tutor-badge">

                  <span className="ai-pulse" />

                  JEE · NEET · GATE PRACTICE

                </div>


                <h2>

                  Practice by exam.

                  <br />

                  <span>
                    Review every answer.
                  </span>

                </h2>


                <p>
                  Build MCQ sessions from the available question bank,
                  review your answers, and track progress across your
                  selected exam. AI tutoring uses your submitted mistakes when a provider is configured.
                </p>


                <div className="ai-tutor-actions">

                  <button
                    className="ai-tutor-primary"
                    type="button"
                    onClick={() => onStartPractice()}
                  >

                    Start Practice

                    <span>
                      →
                    </span>

                  </button>


                  <button
                    className="ai-tutor-secondary"
                    type="button"
                    onClick={() => showView('analytics')}
                  >

                    View Analytics

                  </button>

                </div>

              </div>



            </div>

          </section>



          {/* =================================================
              QUICK STATS
              ================================================= */}

          <section className="dashboard-section">

            <div className="section-header">

              <div>

                <span className="section-kicker">
                  WORKSPACE
                </span>

                <h2>
                  Keep improving
                </h2>

              </div>

            </div>


            <div className="stats-grid dashboard-metrics">


              {/* PRACTICE */}

              <div className="stat-card">

                <div className="stat-top">

                  <span className="stat-icon">
                    ✦
                  </span>

                  <span className="stat-mini">COMPLETED SESSIONS</span>

                </div>


                <strong>
                  {analyticsLoading || !analytics
                    ? '—'
                    : analytics.completedSessions}
                </strong>


                <small>
                  {analyticsError
                    ? 'Practice data is temporarily unavailable'
                    : 'Completed sessions from your practice history'}
                </small>

              </div>



              {/* PERFORMANCE */}

              <div className="stat-card">

                <div className="stat-top">

                  <span className="stat-icon">
                    ◒
                  </span>

                  <span className="stat-mini">MCQ ATTEMPTS</span>

                </div>


                <strong>
                  {tutorLoading || !tutorOverview
                    ? '—'
                    : tutorOverview.totals.attempts}
                </strong>


                <small>
                  {tutorError
                    ? 'Tutor statistics are temporarily unavailable'
                    : 'Completed MCQ attempts, including skipped questions'}
                </small>

              </div>



              {/* LEARNING */}

              <div className="stat-card">

                <div className="stat-top">

                  <span className="stat-icon">
                    ◇
                  </span>

                  <span className="stat-mini">ANSWER ACCURACY</span>

                </div>


                <strong>
                  {tutorLoading || !tutorOverview || tutorOverview.totals.accuracy === null
                    ? '—'
                    : formatPercent(tutorOverview.totals.accuracy)}
                </strong>


                <small>
                  {tutorError
                    ? 'Practice metrics are temporarily unavailable'
                    : tutorOverview?.totals?.answered
                      ? `${tutorOverview.totals.correct} correct of ${tutorOverview.totals.answered} answered`
                      : 'Accuracy appears after you submit answers'}
                </small>

              </div>


              <div className="stat-card">

                <div className="stat-top">
                  <span className="stat-icon">!</span>
                  <span className="stat-mini">INCORRECT</span>
                </div>

                <strong>
                  {tutorLoading || !tutorOverview ? '—' : tutorOverview.totals.incorrect}
                </strong>

                <small>Answered questions to review</small>

              </div>


              <div className="stat-card">

                <div className="stat-top">
                  <span className="stat-icon">○</span>
                  <span className="stat-mini">UNANSWERED</span>
                </div>

                <strong>
                  {tutorLoading || !tutorOverview ? '—' : tutorOverview.totals.unanswered}
                </strong>

                <small>Skipped questions in submitted sessions</small>

              </div>

            </div>

          </section>



          {/* =================================================
              PRACTICE FLOW
              ================================================= */}

          <section className="dashboard-section">

            <div className="section-header">

              <div>

                <span className="section-kicker">
                  PRACTICE FLOW
                </span>

                <h2>
                  Choose how you want to prepare
                </h2>

              </div>

            </div>


            <div className="focus-grid">


              {/* FOCUSED PRACTICE */}

              <button
                className="focus-card focus-card-primary"
                type="button"
                onClick={() => onStartPractice()}
              >

                <div className="focus-number">
                  01
                </div>


                <div className="focus-icon">
                  ✦
                </div>


                <div className="focus-content">

                  <span>
                    FOCUSED PRACTICE
                  </span>


                  <h3>
                    Practice by topic
                  </h3>


                  <p>
                    Choose an exam, subject, topic, difficulty,
                    and question count for MCQ practice.
                  </p>


                  <strong>

                    Start practicing

                    <span>
                      →
                    </span>

                  </strong>

                </div>

              </button>


              <button
                type="button"
                className="focus-card focus-card-secondary"
                onClick={() => showView('tutor')}
              >
                <div className="focus-number">02</div>
                <div className="focus-icon">✧</div>
                <div className="focus-content">
                  <span>AI TUTOR</span>
                  <h3>Learn from missed questions</h3>
                  <p>See your real weak-topic counts and get a step-by-step lesson from completed attempts.</p>
                  <strong>Review topics <span>→</span></strong>
                </div>
              </button>



              {/* PERFORMANCE */}

              <button
                type="button"
                className="focus-card focus-card-secondary"
                onClick={() => showView('analytics')}
              >

                <div className="focus-number">
                  03
                </div>


                <div className="focus-icon">
                  ◒
                </div>


                <div className="focus-content">

                  <span>
                    PERFORMANCE
                  </span>


                  <h3>
                    Review your progress
                  </h3>


                  <p>
                    Review accuracy by difficulty and recent completed
                    practice sessions.
                  </p>


                  <strong>
                    View analytics <span>→</span>
                  </strong>

                </div>

              </button>

            </div>

          </section>



          {/* =================================================
              BOTTOM INFORMATION
              ================================================= */}

          <section className="dashboard-bottom-grid">


            {/* NEXT STEP */}

            <div className="info-card">

              <div className="info-card-icon">
                ✓
              </div>


              <div>

                <span>
                  YOUR NEXT STEP
                </span>


                <h3>
                  {analytics?.completedSessions
                    ? 'Review your recent practice results'
                    : 'Start a practice session'}
                </h3>


                <p>
                  {analytics?.completedSessions
                    ? 'Check your answer accuracy and session scores.'
                    : 'Pick an exam, topic, and difficulty to begin.'}
                </p>

              </div>


              <button
                type="button"
                onClick={analytics?.completedSessions
                  ? () => showView('analytics')
                  : onStartPractice}
              >
                {analytics?.completedSessions ? 'Review →' : 'Begin →'}
              </button>

            </div>



            {/* QGENAI */}

            <div className="info-card info-card-muted">

              <div className="info-card-icon">
                Q
              </div>


              <div>

                <span>
                  QGENAI
                </span>


                <h3>
                  Built for competitive exam preparation
                </h3>


                <p>
                  Practice across your configured exam profiles
                  and review every submitted answer.
                </p>

              </div>

            </div>


          </section>


            </>
          )}

          {hasVisitedAnalytics && (
            <div hidden={activeView !== 'analytics'}>
              <Suspense fallback={<ViewLoading message="Loading analytics..." />}>
                <Analytics
                  analytics={analytics}
                  loading={analyticsLoading}
                  error={analyticsError}
                />
              </Suspense>
            </div>
          )}

          {hasVisitedTutor && (
            <div hidden={activeView !== 'tutor'}>
              <Suspense fallback={<ViewLoading message="Loading AI Tutor..." />}>
                <Tutor
                  overview={tutorOverview}
                  loading={tutorLoading}
                  error={tutorError}
                  onStartPractice={onStartPractice}
                />
              </Suspense>
            </div>
          )}

        </div>

      </main>

    </div>
  )
}


export default Dashboard
