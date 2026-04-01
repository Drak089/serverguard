import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { api } from '../api'

// ── Persistent settings helpers ───────────────────────────────────────────────
function getSetting(key, fallback) {
  return localStorage.getItem(key) ?? fallback
}
function setSetting(key, value) {
  localStorage.setItem(key, value)
}

// Apply saved theme on mount (called from Navbar + on app init)
export function applyTheme() {
  const theme = getSetting('sg_theme', 'dark')
  document.body.classList.toggle('sg-light', theme === 'light')
}

// ── Settings dropdown ─────────────────────────────────────────────────────────
function SettingsDropdown({ onClose }) {
  const navigate     = useNavigate()
  const [theme,     setThemeState]   = useState(() => getSetting('sg_theme',        'dark'))
  const [startPage, setStartPage]    = useState(() => getSetting('sg_default_page', '/'))

  function setTheme(val) {
    setThemeState(val)
    setSetting('sg_theme', val)
    document.body.classList.toggle('sg-light', val === 'light')
  }

  function setDefault(val) {
    setStartPage(val)
    setSetting('sg_default_page', val)
  }

  return (
    <div className="absolute right-0 top-full mt-2 w-64 bg-gray-900 border border-gray-700
                    rounded-xl shadow-2xl z-50 p-4 space-y-5">

      {/* Theme */}
      <div>
        <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">Theme</p>
        <div className="flex gap-2">
          {[['dark','🌙 Dark'],['light','☀️ Light']].map(([val, label]) => (
            <button
              key={val}
              onClick={() => setTheme(val)}
              className={`flex-1 text-sm py-1.5 rounded-lg border transition-colors
                ${theme === val
                  ? 'bg-brand-500/20 border-brand-500/60 text-brand-400'
                  : 'bg-gray-800 border-gray-700 text-gray-400 hover:text-white'}`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {/* Default page */}
      <div>
        <p className="text-xs font-semibold text-gray-400 uppercase tracking-wider mb-2">Start page</p>
        <div className="space-y-1.5">
          {[['/', '📊 Dashboard'], ['/services', '🔲 Services']].map(([val, label]) => (
            <button
              key={val}
              onClick={() => setDefault(val)}
              className={`w-full text-left text-sm px-3 py-2 rounded-lg border transition-colors
                ${startPage === val
                  ? 'bg-brand-500/20 border-brand-500/60 text-brand-400'
                  : 'bg-gray-800 border-gray-700 text-gray-400 hover:text-white'}`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>
    </div>
  )
}

// ── Navbar ─────────────────────────────────────────────────────────────────────
export default function Navbar() {
  const navigate  = useNavigate()
  const location  = useLocation()
  const [recentAlerts, setRecentAlerts] = useState(0)
  const [showSettings, setShowSettings] = useState(false)
  const settingsRef = useRef(null)

  // Apply saved theme on mount
  useEffect(() => { applyTheme() }, [])

  // Close settings on outside click
  useEffect(() => {
    function handle(e) {
      if (settingsRef.current && !settingsRef.current.contains(e.target)) {
        setShowSettings(false)
      }
    }
    document.addEventListener('mousedown', handle)
    return () => document.removeEventListener('mousedown', handle)
  }, [])

  // Alert badge
  useEffect(() => {
    async function loadAlerts() {
      try {
        const alerts = await api.getAlerts(50)
        const since = Date.now() / 1000 - 86400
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

  function navClass(path) {
    const active = location.pathname === path
    return `text-sm transition-colors px-1 py-0.5 rounded
      ${active ? 'text-white font-medium' : 'text-gray-400 hover:text-white'}`
  }

  return (
    <nav className="border-b border-gray-800 bg-gray-900 px-6 py-3 flex items-center gap-6">

      {/* Logo */}
      <button onClick={() => navigate('/')} className="flex items-center gap-2 shrink-0">
        <svg className="w-5 h-5 text-brand-500" fill="none" viewBox="0 0 24 24" stroke="currentColor">
          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
            d="M9 12l2 2 4-4m5.618-4.016A11.955 11.955 0 0112 2.944a11.955
               11.955 0 01-8.618 3.04A12.02 12.02 0 003 9c0 5.591 3.824
               10.29 9 11.622 5.176-1.332 9-6.03 9-11.622 0-1.042-.133-2.052-.382-3.016z" />
        </svg>
        <span className="font-semibold text-white">ServerGuard</span>
      </button>

      {/* Nav links */}
      <div className="flex items-center gap-4">
        <button onClick={() => navigate('/')} className={navClass('/')}>
          Dashboard
        </button>
        <button onClick={() => navigate('/services')} className={navClass('/services')}>
          Services
        </button>
      </div>

      {/* Right side */}
      <div className="ml-auto flex items-center gap-3">

        {/* Alert bell */}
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
            <span className="absolute -top-1 -right-1 bg-red-500 text-white text-xs rounded-full
                             w-4 h-4 flex items-center justify-center leading-none">
              {recentAlerts > 9 ? '9+' : recentAlerts}
            </span>
          )}
        </button>

        {/* Settings gear */}
        <div ref={settingsRef} className="relative">
          <button
            onClick={() => setShowSettings(v => !v)}
            className={`transition-colors ${showSettings ? 'text-white' : 'text-gray-400 hover:text-white'}`}
            title="Settings"
          >
            <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M10.325 4.317c.426-1.756 2.924-1.756 3.35 0a1.724 1.724 0
                   002.573 1.066c1.543-.94 3.31.826 2.37 2.37a1.724 1.724 0
                   001.065 2.572c1.756.426 1.756 2.924 0 3.35a1.724 1.724 0
                   00-1.066 2.573c.94 1.543-.826 3.31-2.37 2.37a1.724 1.724 0
                   00-2.572 1.065c-.426 1.756-2.924 1.756-3.35 0a1.724 1.724 0
                   00-2.573-1.066c-1.543.94-3.31-.826-2.37-2.37a1.724 1.724 0
                   00-1.065-2.572c-1.756-.426-1.756-2.924 0-3.35a1.724 1.724 0
                   001.066-2.573c-.94-1.543.826-3.31 2.37-2.37.996.608 2.296.07
                   2.572-1.065z" />
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
            </svg>
          </button>
          {showSettings && <SettingsDropdown onClose={() => setShowSettings(false)} />}
        </div>

        {/* Sign out */}
        <button onClick={logout} className="text-sm text-gray-400 hover:text-white transition-colors">
          Sign out
        </button>
      </div>
    </nav>
  )
}
