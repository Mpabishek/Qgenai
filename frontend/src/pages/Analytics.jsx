function Analytics({ analytics, loading, error }) {
  const highestDailyCount = Math.max(
    1,
    ...(analytics?.activity.map((day) => day.answered) || [0]),
  )
  const hasRecentActivity = analytics?.activity.some((day) => day.answered > 0)

  return (
    <section className="analytics-page" aria-labelledby="analytics-title">
      <div className="analytics-page-heading">
        <span className="section-kicker">YOUR PRACTICE DATA</span>
        <h1 id="analytics-title">Performance analytics</h1>
        <p>
          Results from your JEE, NEET, and GATE MCQ practice sessions.
        </p>
      </div>

      {loading && (
        <div className="analytics-message" role="status">
          Loading your practice data...
        </div>
      )}

      {!loading && error && (
        <div className="analytics-message analytics-error" role="alert">
          {error}
        </div>
      )}

      {!loading && !error && analytics && (
        <>
          <div className="stats-grid analytics-stats">
            <article className="stat-card">
              <div className="stat-top">
                <span className="stat-icon">✓</span>
                <span className="stat-mini">COMPLETED SESSIONS</span>
              </div>
              <strong>{analytics.completedSessions}</strong>
              <small>Practice sessions completed</small>
            </article>

            <article className="stat-card">
              <div className="stat-top">
                <span className="stat-icon">✦</span>
                <span className="stat-mini">QUESTIONS ANSWERED</span>
              </div>
              <strong>{analytics.answeredQuestions}</strong>
              <small>Submitted answers in completed sessions</small>
            </article>

            <article className="stat-card">
              <div className="stat-top">
                <span className="stat-icon">◒</span>
                <span className="stat-mini">ANSWER ACCURACY</span>
              </div>
              <strong>
                {analytics.accuracy === null ? '—' : `${analytics.accuracy}%`}
              </strong>
              <small>
                {analytics.answeredQuestions
                  ? `${analytics.correctAnswers} correct answers`
                  : 'No submitted answers yet'}
              </small>
            </article>
          </div>

          {analytics.completedSessions === 0 &&
            analytics.answeredQuestions === 0 && (
              <div className="analytics-empty" role="status">
                <strong>No practice history yet</strong>
                <p>Complete a JEE, NEET, or GATE MCQ session to see your progress here.</p>
              </div>
            )}

          <div className="analytics-grid">
            <section className="analytics-panel" aria-labelledby="activity-title">
              <div className="analytics-panel-heading">
                <div>
                  <span className="section-kicker">LAST 7 DAYS</span>
                  <h3 id="activity-title">Questions answered</h3>
                </div>
              </div>

              {!hasRecentActivity && (
                <p className="activity-chart-empty" role="status">
                  No submitted answers in the last seven days.
                </p>
              )}
              <div
                className="activity-chart"
                role="img"
                aria-label="Questions answered each day in the last seven days"
              >
                {analytics.activity.map((day) => (
                  <div className="activity-day" key={day.date}>
                    <span className="activity-count">{day.answered}</span>
                    <div className="activity-bar-shell">
                      <div
                        className="activity-bar"
                        style={{
                          height: day.answered
                            ? `${Math.max((day.answered / highestDailyCount) * 100, 6)}%`
                            : '0%',
                        }}
                        title={`${day.answered} answers on ${day.date}`}
                      />
                    </div>
                    <span className="activity-label">{day.label}</span>
                  </div>
                ))}
              </div>
            </section>

            <section className="analytics-panel" aria-labelledby="difficulty-title">
              <div className="analytics-panel-heading">
                <div>
                  <span className="section-kicker">BY DIFFICULTY</span>
                  <h3 id="difficulty-title">Answer accuracy</h3>
                </div>
              </div>

              <div className="difficulty-list">
                {analytics.difficultyBreakdown.map((item) => (
                  <div className="difficulty-row" key={item.difficulty}>
                    <div className="difficulty-row-top">
                      <strong>{item.difficulty}</strong>
                      <span>
                        {item.accuracy === null ? '—' : `${item.accuracy}%`}
                      </span>
                    </div>
                    <div className="difficulty-track">
                      <div
                        className="difficulty-fill"
                        style={{ width: `${item.accuracy ?? 0}%` }}
                      />
                    </div>
                    <small>{item.correct} correct of {item.answered} answered</small>
                  </div>
                ))}
              </div>
            </section>
          </div>

          <section className="analytics-panel analytics-history" aria-labelledby="history-title">
            <div className="analytics-panel-heading">
              <div>
                <span className="section-kicker">SESSION HISTORY</span>
                <h3 id="history-title">Recent completed sessions</h3>
              </div>
            </div>

            {analytics.recentSessions.length === 0 ? (
              <p className="analytics-subtle">Completed sessions will appear here.</p>
            ) : (
              <div className="analytics-table-wrap">
                <table className="analytics-table">
                  <thead>
                    <tr>
                      <th scope="col">Exam</th>
                      <th scope="col">Subject</th>
                      <th scope="col">Topic</th>
                      <th scope="col">Difficulty</th>
                      <th scope="col">Score</th>
                      <th scope="col">Completed</th>
                    </tr>
                  </thead>
                  <tbody>
                    {analytics.recentSessions.map((session) => {
                      const timestamp = session.completed_at || session.updated_at || session.started_at
                      const completedDate = new Date(timestamp)
                      const dateLabel = Number.isNaN(completedDate.getTime())
                        ? 'Date unavailable'
                        : completedDate.toLocaleDateString(undefined, {
                            month: 'short',
                            day: 'numeric',
                            year: 'numeric',
                            timeZone: 'UTC',
                          })

                      return (
                        <tr key={session.id}>
                          <td><strong>{session.exam_code}</strong></td>
                          <td>{session.subject_name || '—'}</td>
                          <td>{session.topic_name || '—'}</td>
                          <td>{session.difficulty_name || '—'}</td>
                          <td>
                            {session.correct}/{session.question_count}
                            {session.scorePercentage === null
                              ? ''
                              : ` · ${session.scorePercentage}%`}
                          </td>
                          <td>{dateLabel}</td>
                        </tr>
                      )
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </section>
  )
}

export default Analytics
