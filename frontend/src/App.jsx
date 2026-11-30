import { lazy, Suspense, useEffect, useState } from 'react'
import './App.css'
import { supabase } from './lib/supabaseClient'
import { resolveAuthenticatedPage } from './lib/authNavigation'

const SignUp = lazy(() => import('./pages/Signup.jsx'))
const Login = lazy(() => import('./pages/Login.jsx'))
const Dashboard = lazy(() => import('./pages/Dashboard.jsx'))
const Practice = lazy(() => import('./pages/Practice.jsx'))
const PasswordReset = lazy(() => import('./pages/PasswordReset.jsx'))

function PageLoading({ message = 'Loading QGenAI...' }) {
  return (
    <div className="dashboard-loading" role="status" aria-live="polite">
      <div className="loading-spinner" aria-hidden="true" />
      <p>{message}</p>
    </div>
  )
}

function App() {
  const [page, setPage] = useState('signup')
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)
  const [practicePreset, setPracticePreset] = useState(null)

  useEffect(() => {
    const getSession = async () => {
      const {
        data: { session },
      } = await supabase.auth.getSession()

      if (session?.user) {
        setUser(session.user)
        setPage(resolveAuthenticatedPage('INITIAL_SESSION', window.location.pathname))
      } else if (window.location.pathname === '/reset-password') {
        setPage('login')
      }

      setLoading(false)
    }

    getSession()

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((event, session) => {
      if (session?.user) {
        setUser(session.user)
        setPage(resolveAuthenticatedPage(event, window.location.pathname))
      } else {
        setUser(null)
        setPage('login')
      }
    })

    return () => {
      subscription.unsubscribe()
    }
  }, [])

  useEffect(() => {
    const goToLogin = () => setPage('login')
    const goToSignup = () => setPage('signup')

    window.addEventListener('qgenai-login', goToLogin)
    window.addEventListener('qgenai-signup', goToSignup)

    return () => {
      window.removeEventListener('qgenai-login', goToLogin)
      window.removeEventListener('qgenai-signup', goToSignup)
    }
  }, [])

  const handleLogin = (loggedInUser) => {
    setUser(loggedInUser)
    setPage('dashboard')
  }

  const handleLogout = () => {
    setUser(null)
    setPage('login')
  }

  const handlePasswordResetComplete = () => {
    window.history.replaceState({}, '', '/')
    setPage('dashboard')
  }

  const startPractice = (preset = null) => {
    setPracticePreset(preset)
    setPage('practice')
  }

  if (loading) {
    return <PageLoading />
  }

  return (
    <Suspense fallback={<PageLoading message="Loading your page..." />}>
      {page === 'dashboard' && user ? (
        <Dashboard
          user={user}
          onLogout={handleLogout}
          onStartPractice={startPractice}
        />
      ) : page === 'reset-password' && user ? (
        <PasswordReset onComplete={handlePasswordResetComplete} />
      ) : page === 'practice' && user ? (
        <Practice
          initialPreset={practicePreset}
          onBack={() => {
            setPracticePreset(null)
            setPage('dashboard')
          }}
        />
      ) : page === 'login' ? (
        <Login onLogin={handleLogin} />
      ) : (
        <SignUp />
      )}
    </Suspense>
  )
}

export default App
