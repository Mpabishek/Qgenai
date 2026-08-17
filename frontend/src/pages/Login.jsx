import { useState } from 'react'
import { supabase } from '../lib/supabaseClient'
import '../App.css'

function Login({ onLogin }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleLogin = async (e) => {
    e.preventDefault()

    setLoading(true)
    setError('')

    const { data, error } = await supabase.auth.signInWithPassword({
      email,
      password,
    })

    if (error) {
      setError(error.message)
    } else {
      onLogin(data.user)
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
              WELCOME BACK
            </div>

            <h1>
              Continue your
              <br />
              preparation.
            </h1>

            <p>
              Sign in to continue your personalized
              competitive exam practice.
            </p>

          </div>


          <form onSubmit={handleLogin}>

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

              <div className="password-label">
                <label>
                  Password
                </label>

                <button
                  type="button"
                  className="forgot-password"
                  onClick={() => {}}
                >
                  Forgot password?
                </button>
              </div>

              <input
                type="password"
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="Enter your password"
                required
              />

            </div>


            {error && (
              <div className="auth-error">
                {error}
              </div>
            )}


            <button
              className="auth-submit"
              type="submit"
              disabled={loading}
            >
              {loading ? (
                'Signing in...'
              ) : (
                <>
                  Sign in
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
            Don't have an account?

            <button
              type="button"
              onClick={() => {
                window.dispatchEvent(
                  new CustomEvent('qgenai-signup')
                )
              }}
            >
              Create account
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

export default Login