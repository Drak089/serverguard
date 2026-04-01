import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'

export default function Navbar() {
  const navigate = useNavigate()
  const [recentAlerts, setRecentAlerts] = useState(0)

  useEffect(() => {
    async function loadAlerts() {
      try {
        const alerts = await api.getAlerts(50)
        const since = Date.now() / 1000 - 86400 // last 24h
        setRecentAlerts(alerts.filter(a => a.timestamp > since && a.alert_type !== 'test').length)
      } catch {}
    }
    loadAlerts()
    const id = setInterval(loadAlerts, 60000)
    return () => clearInterval(id)
  }, [])

  function logout() {
    localStorage.removeItem('sg_token')
    navigate('/login')
  }

  return (
    <nav className="border-b border-gray-800 bg-gray-900 px-6 py-3 flex items-center justify-between">
      <button onClick={() => navigate('/')} className="flex items-center gap-2 text-brand-500 hover:text-brand-400">
        <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
            d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955
               11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824
               10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
        </svg>
        <span className="font-semibold text-white">ServerGuard</span>
      </button>

      <div className="flex items-center gap-4">
        <button
          onClick={() => navigate('/services')}
          className="text-sm text-gray-400 hover:text-white transition-colors"
        >
          Services
        </button>

        <button
          onClick={() => navigate('/alerts')}
          className="relative text-gray-400 hover:text-white transition-colors"
          title="Alerts"
        >
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
              d="M15 17h5l-1.405-1.405A2.032 2.032 0 0118 14.158V11a6.002
                 6.002 0 00-4-5.659V5a2 2 0 10-4 0v.341C7.67 6.165 6 8.388
                 6 11v3.159c0 .538-.214 1.055-.595 1.436L4 17h5m6 0v1a3 3
                 0 11-6 0v-1m6 0H9" />
          </svg>
          {recentAlerts > 0 && (
            <span className="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full w-4 h-4 flex items-center justify-center leading-none">
              {recentAlerts > 9 ? '9+' : recentAlerts}
            </span>
          )}
        </button>

        <button onClick={logout} className="text-sm text-gray-400 hover:text-white transition-colors">
          Sign out
        </button>
      </div>
    </nav>
  )
}
