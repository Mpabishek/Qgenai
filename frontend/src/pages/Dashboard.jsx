import { useEffect, useState } from 'react'
import { supabase } from '../lib/supabaseClient'
import '../App.css'

function Dashboard({ user, onLogout, onStartPractice }) {
  const [profile, setProfile] = useState(null)
  const [loading, setLoading] = useState(true)
  const [activeMenu, setActiveMenu] = useState('Overview')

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
        <div className="loading-spinner"></div>
        <p>Preparing your QGenAI workspace...</p>
      </div>
    )
  }

  const displayName = profile?.display_name || 'Student'

  return (
    <div className="qgenai-dashboard">

      {/* SIDEBAR */}

      <aside className="dashboard-sidebar">

        <div className="sidebar-brand">
          <div className="brand-mark">Q</div>

          <div>
            <div className="sidebar-logo">
              QGenAI
            </div>

            <div className="sidebar-subtitle">
              AI Exam Practice
            </div>
          </div>
        </div>

        <nav className="dashboard-nav">

          <p className="nav-heading">
            Workspace
          </p>

          {[
            'Overview',
            'Practice',
            'AI Tutor',
            'Mock Tests',
            'Analytics',
          ].map((item) => (
            <button
              key={item}
              className={`nav-item ${
                activeMenu === item ? 'active' : ''
              }`}
              onClick={() => setActiveMenu(item)}
            >
              <span>
                {item === 'Overview' && '⌂'}
                {item === 'Practice' && '✦'}
                {item === 'AI Tutor' && '✧'}
                {item === 'Mock Tests' && '▣'}
                {item === 'Analytics' && '◒'}
              </span>

              {item}
            </button>
          ))}

          <p className="nav-heading nav-heading-bottom">
            Account
          </p>

          <button className="nav-item">
            <span>⚙</span>
            Settings
          </button>

        </nav>

        <div className="sidebar-bottom">

          <div className="sidebar-user">

            <div className="user-avatar">
              {displayName.charAt(0).toUpperCase()}
            </div>

            <div className="sidebar-user-info">
              <strong>{displayName}</strong>

              <span>
                Student
              </span>
            </div>

          </div>

          <button
            className="sidebar-logout"
            onClick={handleLogout}
          >
            Logout
          </button>

        </div>

      </aside>


      {/* MAIN CONTENT */}

      <main className="dashboard-main">

        {/* TOP BAR */}

        <header className="dashboard-topbar">

          <div>
            <span className="topbar-label">
              QGenAI Workspace
            </span>
          </div>

          <div className="topbar-right">

            <button className="icon-button">
              ◌
            </button>

            <div className="topbar-user">
              <div className="topbar-avatar">
                {displayName.charAt(0).toUpperCase()}
              </div>

              <span>{displayName}</span>
            </div>

          </div>

        </header>


        {/* CONTENT */}

        <div className="dashboard-content">

          {/* HERO */}

          <section className="dashboard-welcome">

            <div>

              <span className="welcome-label">
                YOUR PERSONAL AI STUDY SPACE
              </span>

              <h1>
                Good evening, {displayName} <span>👋</span>
              </h1>

              <p>
                What would you like to practice today?
              </p>

            </div>

          </section>


          {/* AI PRACTICE CARD */}

          <section className="ai-practice-card">

            <div className="ai-card-glow"></div>

            <div className="ai-card-content">

              <div className="ai-badge">
                ✦ AI POWERED
              </div>

              <h2>
                Practice smarter,
                <br />
                not harder.
              </h2>

              <p>
                Let QGenAI generate questions based on your
                exam, topic, difficulty, and performance.
              </p>

             <button
             className="primary-action"
             onClick={onStartPractice}
             >
              Start AI Practice
              <span>→</span>
            </button>

            </div>

            <div className="ai-visual">
              <div className="ai-circle">
                ✦
              </div>

              <div className="floating-card floating-card-one">
                <span>Difficulty</span>
                <strong>Adaptive</strong>
              </div>

              <div className="floating-card floating-card-two">
                <span>Questions</span>
                <strong>AI Generated</strong>
              </div>
            </div>

          </section>


          {/* STATS */}

          <section className="dashboard-section">

            <div className="section-header">
              <div>
                <span className="section-kicker">
                  PERFORMANCE
                </span>

                <h2>
                  Your progress
                </h2>
              </div>

              <button className="text-button">
                View analytics →
              </button>
            </div>

            <div className="stats-grid">

              <div className="stat-card">
                <span className="stat-icon">✦</span>
                <span className="stat-label">
                  Questions solved
                </span>
                <strong>0</strong>
                <small>
                  Start your first practice
                </small>
              </div>

              <div className="stat-card">
                <span className="stat-icon">◒</span>
                <span className="stat-label">
                  Accuracy
                </span>
                <strong>0%</strong>
                <small>
                  No attempts yet
                </small>
              </div>

              <div className="stat-card">
                <span className="stat-icon">▣</span>
                <span className="stat-label">
                  Mock tests
                </span>
                <strong>0</strong>
                <small>
                  Your first test awaits
                </small>
              </div>

            </div>

          </section>


          {/* PRACTICE */}

          <section className="dashboard-section">

            <div className="section-header">

              <div>
                <span className="section-kicker">
                  PRACTICE LIBRARY
                </span>

                <h2>
                  Choose your focus
                </h2>
              </div>

            </div>


            <div className="subject-grid">

              <button className="subject-card aptitude">

                <div className="subject-icon">
                  ∑
                </div>

                <div className="subject-content">
                  <span>
                    QUANTITATIVE
                  </span>

                  <strong>
                    Aptitude
                  </strong>

                  <p>
                    Percentages, ratios, time & work,
                    probability and more.
                  </p>

                  <em>
                    Start practice →
                  </em>
                </div>

              </button>


              <button className="subject-card reasoning">

                <div className="subject-icon">
                  ◈
                </div>

                <div className="subject-content">
                  <span>
                    LOGICAL
                  </span>

                  <strong>
                    Reasoning
                  </strong>

                  <p>
                    Puzzles, sequences, coding-decoding
                    and analytical reasoning.
                  </p>

                  <em>
                    Start practice →
                  </em>
                </div>

              </button>


              <button className="subject-card verbal">

                <div className="subject-icon">
                  Aa
                </div>

                <div className="subject-content">
                  <span>
                    LANGUAGE
                  </span>

                  <strong>
                    Verbal Ability
                  </strong>

                  <p>
                    Grammar, vocabulary, comprehension
                    and verbal reasoning.
                  </p>

                  <em>
                    Start practice →
                  </em>
                </div>

              </button>


              <button className="subject-card awareness">

                <div className="subject-icon">
                  ◎
                </div>

                <div className="subject-content">
                  <span>
                    KNOWLEDGE
                  </span>

                  <strong>
                    General Awareness
                  </strong>

                  <p>
                    Current affairs, static GK and
                    general knowledge.
                  </p>

                  <em>
                    Start practice →
                  </em>
                </div>

              </button>

            </div>

          </section>

        </div>

      </main>

    </div>
  )
}

export default Dashboard