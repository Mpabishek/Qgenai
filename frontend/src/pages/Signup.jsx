import { useState } from 'react'
import { supabase } from '../lib/supabaseClient'
import '../App.css'

function SignUp() {
  const [displayName, setDisplayName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState('')
  const [error, setError] = useState('')

  const handleSignup = async (e) => {
    e.preventDefault()

    setLoading(true)
    setMessage('')
    setError('')

    const { error } = await supabase.auth.signUp({
      email,
      password,
      options: {
        data: {
          display_name: displayName,
        },
      },
    })

    if (error) {
      setError(error.message)
    } else {
      setMessage(
        'Account created successfully. Check your email if confirmation is enabled.'
      )
    }

    setLoading(false)
  }

  return (
    <div className="auth-page">

      <div className="auth-background"></div>

      <div className="auth-container">

        {/* BRAND */}

        <div className="auth-brand">
          <div className="auth-brand-mark">
            Q
          </div>

          <span>
            QGenAI
          </span>
        </div>


        {/* CARD */}

        <div className="auth-card">

          <div className="auth-header">

            <div className="auth-eyebrow">
              GET STARTED
            </div>

            <h1>
              Your preparation,
              <br />
              made intelligent.
            </h1>

            <p>
              Create your account and start personalized
              competitive exam practice with QGenAI.
            </p>

          </div>


          <form onSubmit={handleSignup}>

            <div className="auth-field">

              <label>
                Display name
              </label>

              <input
                type="text"
                value={displayName}
                onChange={(e) => setDisplayName(e.target.value)}
                placeholder="Your name"
                required
              />

            </div>


            <div className="auth-field">

              <label>
                Email
              </label>

              <input
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="you@example.com"
                required
              />

            </div>


            <div className="auth-field">

              <label>
                Password
              </label>

              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Create a password"
                minLength={6}
                required
              />

            </div>


            {error && (
              <div className="auth-error">
                {error}
              </div>
            )}


            {message && (
              <div className="auth-success">
                {message}
              </div>
            )}


            <button
              className="auth-submit"
              type="submit"
              disabled={loading}
            >
              {loading ? (
                'Creating account...'
              ) : (
                <>
                  Create account
                  <span>→</span>
                </>
              )}
            </button>

          </form>


          <div className="auth-divider">
            <span></span>
            <small>SECURE AUTHENTICATION</small>
            <span></span>
          </div>


          <p className="auth-switch">
            Already have an account?

            <button
              type="button"
              onClick={() => {
                window.dispatchEvent(
                  new CustomEvent('qgenai-login')
                )
              }}
            >
              Sign in
            </button>
          </p>

        </div>


        <p className="auth-footer">
          QGenAI · Intelligent Competitive Exam Practice
        </p>

      </div>

    </div>
  )
}

export default SignUp