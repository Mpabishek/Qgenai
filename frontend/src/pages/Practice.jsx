import { useState } from 'react'
import '../App.css'

function Practice({ onBack }) {
  const [exam, setExam] = useState('Aptitude')
  const [subject, setSubject] = useState('Quantitative Aptitude')
  const [topic, setTopic] = useState('Percentages')
  const [difficulty, setDifficulty] = useState('Medium')
  const [questionCount, setQuestionCount] = useState(10)

  const handleGenerate = (e) => {
    e.preventDefault()

    console.log({
      exam,
      subject,
      topic,
      difficulty,
      questionCount,
    })

    alert('Practice configuration saved. AI generation comes next.')
  }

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

        <div className="practice-heading">

          <span className="practice-kicker">
            AI PRACTICE
          </span>

          <h1>
            Build your practice session.
          </h1>

          <p>
            Choose what you want to practice and QGenAI
            will prepare the session for you.
          </p>

        </div>


        <form
          className="practice-form"
          onSubmit={handleGenerate}
        >

          {/* EXAM */}

          <section className="setup-section">

            <div className="setup-number">
              01
            </div>

            <div className="setup-content">

              <label>
                What are you preparing for?
              </label>

              <p className="setup-description">
                Select the practice area you want to focus on.
              </p>

              <div className="exam-grid">

                {[
                  'Aptitude',
                  'Reasoning',
                  'Verbal Ability',
                  'General Awareness',
                ].map((item) => (

                  <button
                    type="button"
                    key={item}
                    className={`exam-option ${
                      exam === item ? 'selected' : ''
                    }`}
                    onClick={() => setExam(item)}
                  >
                    <strong>
                      {item}
                    </strong>

                    <span>
                      Practice →
                    </span>

                  </button>

                ))}

              </div>

            </div>

          </section>


          {/* SUBJECT */}

          <section className="setup-section">

            <div className="setup-number">
              02
            </div>

            <div className="setup-content">

              <label>
                Choose a subject
              </label>

              <p className="setup-description">
                Select the subject you want to practice.
              </p>

              <select
                value={subject}
                onChange={(e) => setSubject(e.target.value)}
                className="setup-select"
              >
                <option>
                  Quantitative Aptitude
                </option>

                <option>
                  Logical Reasoning
                </option>

                <option>
                  Verbal Ability
                </option>

                <option>
                  General Knowledge
                </option>
              </select>

            </div>

          </section>


          {/* TOPIC */}

          <section className="setup-section">

            <div className="setup-number">
              03
            </div>

            <div className="setup-content">

              <label>
                Select a topic
              </label>

              <p className="setup-description">
                Start with a specific topic to make your
                practice more focused.
              </p>

              <select
                value={topic}
                onChange={(e) => setTopic(e.target.value)}
                className="setup-select"
              >
                <option>
                  Percentages
                </option>

                <option>
                  Profit and Loss
                </option>

                <option>
                  Ratio and Proportion
                </option>

                <option>
                  Time and Work
                </option>

                <option>
                  Time, Speed and Distance
                </option>
              </select>

            </div>

          </section>


          {/* DIFFICULTY */}

          <section className="setup-section">

            <div className="setup-number">
              04
            </div>

            <div className="setup-content">

              <label>
                Choose difficulty
              </label>

              <p className="setup-description">
                This will control the expected difficulty
                of the questions.
              </p>

              <div className="difficulty-grid">

                {['Easy', 'Medium', 'Hard'].map((level) => (

                  <button
                    type="button"
                    key={level}
                    className={`difficulty-option ${
                      difficulty === level ? 'selected' : ''
                    }`}
                    onClick={() => setDifficulty(level)}
                  >
                    {level}
                  </button>

                ))}

              </div>

            </div>

          </section>


          {/* QUESTION COUNT */}

          <section className="setup-section">

            <div className="setup-number">
              05
            </div>

            <div className="setup-content">

              <label>
                Number of questions
              </label>

              <p className="setup-description">
                Choose how many questions you want to solve.
              </p>

              <div className="question-count-grid">

                {[5, 10, 15, 20].map((count) => (

                  <button
                    type="button"
                    key={count}
                    className={`count-option ${
                      questionCount === count ? 'selected' : ''
                    }`}
                    onClick={() => setQuestionCount(count)}
                  >
                    {count}
                  </button>

                ))}

              </div>

            </div>

          </section>


          {/* SUMMARY */}

          <section className="practice-summary">

            <div>

              <span>
                YOUR SESSION
              </span>

              <strong>
                {exam} · {topic}
              </strong>

              <p>
                {difficulty} difficulty · {questionCount} questions
              </p>

            </div>

            <button
              type="submit"
              className="generate-button"
            >
              Generate Practice
              <span>→</span>
            </button>

          </section>

        </form>

      </main>

    </div>
  )
}

export default Practice