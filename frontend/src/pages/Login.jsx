import { useState } from 'react'
import { supabase } from '../lib/supabaseClient'
import '../App.css'

function Login({ onLogin }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const [showForgotPassword, setShowForgotPassword] = useState(false)
  const [resetEmail, setResetEmail] = useState('')
  const [resetLoading, setResetLoading] = useState(false)
  const [resetMessage, setResetMessage] = useState('')

  const handleLogin = async (e) => {
    e.preventDefault()

    setLoading(true)
    setError('')

    try {
      const { data, error } = await supabase.auth.signInWithPassword({
        email,
        password,
      })
      if (error) throw error
      onLogin(data.user)
    } catch (loginError) {
      setError(loginError.message || 'Unable to sign in. Please try again.')
    } finally {
      setLoading(false)
    }
  }

  const handleForgotPassword = async (e) => {
    e.preventDefault()

    setResetLoading(true)
    setError('')
    setResetMessage('')

    try {
      const { error } = await supabase.auth.resetPasswordForEmail(
        resetEmail,
        {
          redirectTo: window.location.origin + '/reset-password',
        }
      )
      if (error) throw error
      setResetMessage(
        'Password reset email sent. Check your inbox and follow the link to create a new password.'
      )
    } catch (resetError) {
      setError(resetError.message || 'Unable to send the password reset email.')
    } finally {
      setResetLoading(false)
    }
  }

  return (
    <div className="auth-page">

      <div className="auth-background" aria-hidden="true" />

      <div className="auth-container">

        <div className="auth-brand">
          <div className="auth-brand-mark">
            Q
          </div>

          <span>
            QGenAI
          </span>
        </div>

        <div className="auth-card">

          {!showForgotPassword ? (

            <>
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

                  <label htmlFor="login-email">
                    Email
                  </label>

                  <input
                    id="login-email"
                    type="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    placeholder="you@example.com"
                    autoComplete="email"
                    required
                  />

                </div>

                <div className="auth-field">

                  <div className="password-label">

                    <label htmlFor="login-password">
                      Password
                    </label>

                    <button
                      type="button"
                      className="forgot-password"
                      onClick={() => {
                        setShowForgotPassword(true)
                        setResetEmail(email)
                        setError('')
                        setResetMessage('')
                      }}
                    >
                      Forgot password?
                    </button>

                  </div>

                  <input
                    id="login-password"
                    type="password"
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    autoComplete="current-password"
                    required
                  />

                </div>

                {error && (
                  <div className="auth-error" role="alert">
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
            </>

          ) : (

            <>
              <div className="auth-header">

                <div className="auth-eyebrow">
                  PASSWORD RESET
                </div>

                <h1>
                  Reset your
                  <br />
                  password.
                </h1>

                <p>
                  Enter your email address and we'll send
                  you a secure link to create a new password.
                </p>

              </div>

              <form onSubmit={handleForgotPassword}>

                <div className="auth-field">

                  <label htmlFor="reset-email">
                    Email
                  </label>

                  <input
                    id="reset-email"
                    type="email"
                    value={resetEmail}
                    onChange={(e) => setResetEmail(e.target.value)}
                    placeholder="you@example.com"
                    autoComplete="email"
                    required
                  />

                </div>

                {error && (
                  <div className="auth-error" role="alert">
                    {error}
                  </div>
                )}

                {resetMessage && (
                  <div className="auth-success" role="status" aria-live="polite">
                    {resetMessage}
                  </div>
                )}

                <button
                  className="auth-submit"
                  type="submit"
                  disabled={resetLoading}
                >
                  {resetLoading ? (
                    'Sending...'
                  ) : (
                    <>
                      Send reset link
                      <span>→</span>
                    </>
                  )}
                </button>

              </form>

              <p className="auth-switch">

                <button
                  type="button"
                  onClick={() => {
                    setShowForgotPassword(false)
                    setError('')
                    setResetMessage('')
                  }}
                >
                  ← Back to sign in
                </button>

              </p>
            </>

          )}

        </div>

        <p className="auth-footer">
          QGenAI · Intelligent Competitive Exam Practice
        </p>

      </div>

    </div>
  )
}

export default Login
