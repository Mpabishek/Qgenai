import { useState } from 'react'
import { supabase } from '../lib/supabaseClient'
import '../App.css'

function PasswordReset({ onComplete }) {
  const [password, setPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (event) => {
    event.preventDefault()
    setError('')

    if (password !== confirmPassword) {
      setError('The passwords do not match.')
      return
    }

    setLoading(true)

    try {
      const { error: updateError } = await supabase.auth.updateUser({ password })
      if (updateError) throw updateError
      onComplete()
    } catch (updateError) {
      setError(updateError.message || 'Unable to update your password.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="auth-page">
      <div className="auth-background" />
      <div className="auth-container">
        <div className="auth-brand">
          <div className="auth-brand-mark">Q</div>
          <span>QGenAI</span>
        </div>

        <div className="auth-card">
          <div className="auth-header">
            <div className="auth-eyebrow">PASSWORD RESET</div>
            <h1>Choose a new password.</h1>
            <p>Set a new password for your QGenAI account.</p>
          </div>

          <form onSubmit={handleSubmit}>
            <div className="auth-field">
              <label htmlFor="new-password">New password</label>
              <input
                id="new-password"
                type="password"
                value={password}
                onChange={(event) => setPassword(event.target.value)}
                minLength={6}
                autoComplete="new-password"
                required
              />
            </div>

            <div className="auth-field">
              <label htmlFor="confirm-password">Confirm new password</label>
              <input
                id="confirm-password"
                type="password"
                value={confirmPassword}
                onChange={(event) => setConfirmPassword(event.target.value)}
                minLength={6}
                autoComplete="new-password"
                required
              />
            </div>

            {error && <div className="auth-error" role="alert">{error}</div>}

            <button className="auth-submit" type="submit" disabled={loading}>
              {loading ? 'Updating password...' : 'Update password'}
            </button>
          </form>
        </div>

        <p className="auth-footer">QGenAI · Exam Practice</p>
      </div>
    </div>
  )
}

export default PasswordReset
