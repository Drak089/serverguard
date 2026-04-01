import { useEffect, useState } from 'react'
import { api } from '../api'
import Navbar from '../components/Navbar'

const TYPE_META = {
  offline:   { icon: '🔴', label: 'Offline',    color: 'text-red-400'    },
  recovered: { icon: '✅', label: 'Recovered',  color: 'text-green-400'  },
  cpu_high:  { icon: '⚠️', label: 'CPU High',   color: 'text-yellow-400' },
  mem_high:  { icon: '⚠️', label: 'Memory High',color: 'text-yellow-400' },
  test:      { icon: '🔔', label: 'Test',        color: 'text-blue-400'   },
}

function typeMeta(alertType) {
  if (alertType.startsWith('disk_high')) return { icon: '💾', label: 'Disk High', color: 'text-orange-400' }
  return TYPE_META[alertType] ?? { icon: '❓', label: alertType, color: 'text-gray-400' }
}

export default function Alerts() {
  const [alerts, setAlerts]   = useState([])
  const [config, setConfig]   = useState(null)
  const [loading, setLoading] = useState(true)
  const [testing, setTesting] = useState(false)
  const [testResult, setTestResult] = useState(null)

  async function load() {
    try {
      const [a, c] = await Promise.all([api.getAlerts(), api.getAlertConfig()])
      setAlerts(a)
      setConfig(c)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  async function runTest() {
    setTesting(true)
    setTestResult(null)
    try {
      const res = await api.sendTestAlert()
      setTestResult(res.sent ? 'success' : 'fail')
      load()
    } finally {
      setTesting(false)
    }
  }

  return (
    <div className="min-h-screen">
      <Navbar />
      <main className="max-w-4xl mx-auto px-6 py-8 space-y-6">

        <h1 className="text-xl font-semibold text-white">Alerts</h1>

        {/* Config status */}
        {config && (
          <div className="bg-gray-900 border border-gray-800 rounded-xl p-5 space-y-4">
            <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider">Telegram</h2>

            <div className="flex items-center gap-3">
              <span className={`w-2.5 h-2.5 rounded-full ${config.telegram_configured ? 'bg-green-400' : 'bg-gray-600'}`} />
              <span className="text-sm text-white">
                {config.telegram_configured ? 'Telegram configured' : 'Telegram not configured — add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to .env'}
              </span>
            </div>

            {config.telegram_configured && (
              <div className="flex items-center gap-3">
                <button
                  onClick={runTest}
                  disabled={testing}
                  className="bg-brand-500 hover:bg-brand-600 text-white text-sm px-4 py-2 rounded-lg transition-colors disabled:opacity-50"
                >
                  {testing ? 'Sending…' : 'Send test message'}
                </button>
                {testResult === 'success' && <span className="text-green-400 text-sm">✓ Sent!</span>}
                {testResult === 'fail'    && <span className="text-red-400 text-sm">✗ Failed — check bot token and chat ID</span>}
              </div>
            )}

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 pt-1 text-sm">
              {[
                { label: 'CPU threshold',  value: `${config.cpu_threshold}%`  },
                { label: 'RAM threshold',  value: `${config.mem_threshold}%`  },
                { label: 'Disk threshold', value: `${config.disk_threshold}%` },
                { label: 'Cooldown',       value: `${config.cooldown_minutes} min` },
              ].map(({ label, value }) => (
                <div key={label} className="bg-gray-800 rounded-lg p-3">
                  <p className="text-xs text-gray-500 mb-0.5">{label}</p>
                  <p className="text-white font-medium">{value}</p>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* Alert history */}
        <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
          <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">
            History {alerts.length > 0 && <span className="text-gray-600 normal-case font-normal">({alerts.length})</span>}
          </h2>

          {loading ? (
            <p className="text-gray-500 text-sm">Loading…</p>
          ) : alerts.length === 0 ? (
            <p className="text-gray-600 text-sm">No alerts yet.</p>
          ) : (
            <div className="divide-y divide-gray-800">
              {alerts.map(a => {
                const meta = typeMeta(a.alert_type)
                return (
                  <div key={a.id} className="flex items-start gap-3 py-3">
                    <span className="text-lg leading-none mt-0.5">{meta.icon}</span>
                    <div className="flex-1 min-w-0">
                      <div className="flex items-center gap-2 flex-wrap">
                        <span className={`text-xs font-medium ${meta.color}`}>{meta.label}</span>
                        <span className="text-xs text-gray-500">{a.hostname}</span>
                        {!a.sent && (
                          <span className="text-xs text-gray-600 bg-gray-800 px-1.5 py-0.5 rounded">not sent</span>
                        )}
                      </div>
                      <p className="text-sm text-gray-400 mt-0.5 truncate">{a.message.replace(/<[^>]+>/g, '')}</p>
                    </div>
                    <span className="text-xs text-gray-600 shrink-0 mt-0.5">
                      {new Date(a.timestamp * 1000).toLocaleString([], {
                        month: '2-digit', day: '2-digit',
                        hour: '2-digit', minute: '2-digit'
                      })}
                    </span>
                  </div>
                )
              })}
            </div>
          )}
        </div>

      </main>
    </div>
  )
}
