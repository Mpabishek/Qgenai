import { useEffect, useState } from 'react'
import SignUp from './pages/SignUp'
import Login from './pages/Login'
import Dashboard from './pages/Dashboard'
import Practice from './pages/Practice'
import { supabase } from './lib/supabaseClient'

function App() {
  const [page, setPage] = useState('signup')
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    const getSession = async () => {
      const {
        data: { session },
      } = await supabase.auth.getSession()

      if (session?.user) {
        setUser(session.user)
        setPage('dashboard')
      }

      setLoading(false)
    }

    getSession()

    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      if (session?.user) {
        setUser(session.user)
        setPage('dashboard')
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

  if (loading) {
    return (
      <div className="dashboard-loading">
        <div className="loading-spinner"></div>
        <p>Loading QGenAI...</p>
      </div>
    )
  }

 if (page === 'dashboard' && user) {
  return (
    <Dashboard
      user={user}
      onLogout={handleLogout}
      onStartPractice={() => setPage('practice')}
    />
  )
}

if (page === 'practice' && user) {
  return (
    <Practice
      onBack={() => setPage('dashboard')}
    />
  )
}

  if (page === 'login') {
    return <Login onLogin={handleLogin} />
  }

  return <SignUp />
}

export default App