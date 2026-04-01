import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api'
import Navbar from '../components/Navbar'
import StatusBadge from '../components/StatusBadge'
import MetricBar from '../components/MetricBar'

function ServerCard({ server, onClick, onDelete }) {
  return (
    <div
      onClick={onClick}
      className="bg-gray-900 border border-gray-800 hover:border-brand-500/50
                 rounded-xl p-5 cursor-pointer transition-colors group relative">
      <div className="flex items-start justify-between mb-4">
        <div>
          <h3 className="font-semibold text-white group-hover:text-brand-400 transition-colors">
            {server.hostname}
          </h3>
          <p className="text-xs text-gray-500 mt-0.5">{server.os} · {server.arch}</p>
        </div>
        <div className="flex items-center gap-2">
          <StatusBadge status={server.status} />
          <button
            onClick={e => { e.stopPropagation(); onDelete(server) }}
            className="opacity-0 group-hover:opacity-100 text-gray-600 hover:text-red-400
                       transition-all text-xs p-1 rounded"
            title="Remove server"
          >
            ✕
          </button>
        </div>
      </div>
      <div className="space-y-3">
        <MetricBar label="CPU" value={server.cpu_percent} />
        <MetricBar label="Memory" value={server.memory_percent} />
      </div>
      <p className="text-xs text-gray-600 mt-4">
        Last seen {server.last_seen ? new Date(server.last_seen * 1000).toLocaleTimeString() : '—'}
      </p>
    </div>
  )
}

export default function Dashboard() {
  const [servers, setServers] = useState([])
  const [loading, setLoading] = useState(true)
  const navigate = useNavigate()

  async function load() {
    try {
      const data = await api.getServers()
      setServers(data)
    } finally {
      setLoading(false)
    }
  }

  async function handleDelete(server) {
    if (!confirm(`Remove "${server.hostname}" and all its data?`)) return
    await api.deleteServer(server.host_id)
    load()
  }

  useEffect(() => {
    load()
    const interval = setInterval(load, 15000)
    return () => clearInterval(interval)
  }, [])

  const online  = servers.filter(s => s.status === 'online').length
  const warning = servers.filter(s => s.status === 'warning').length
  const offline = servers.filter(s => s.status === 'offline').length

  return (
    <div className="min-h-screen">
      <Navbar />

      <main className="max-w-6xl mx-auto px-6 py-8">
        {/* Header */}
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-xl font-semibold text-white">Servers</h1>
          <div className="flex items-center gap-4 text-sm">
            <span className="text-green-400">{online} online</span>
            {warning > 0 && <span className="text-yellow-400">{warning} warning</span>}
            {offline > 0 && <span className="text-red-400">{offline} offline</span>}
          </div>
        </div>

        {/* Content */}
        {loading ? (
          <div className="text-gray-500 text-sm">Loading…</div>
        ) : servers.length === 0 ? (
          <EmptyState />
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {servers.map(s => (
              <ServerCard
                key={s.host_id}
                server={s}
                onClick={() => navigate(`/servers/${s.host_id}`)}
                onDelete={handleDelete}
              />
            ))}
          </div>
        )}
      </main>
    </div>
  )
}

function EmptyState() {
  const [token, setToken]   = useState('')
  const [label, setLabel]   = useState('')
  const [loading, setLoading] = useState(false)

  async function generate() {
    setLoading(true)
    try {
      const data = await api.createToken(label)
      setToken(data.token)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="border border-dashed border-gray-800 rounded-xl p-12 text-center">
      <p className="text-gray-400 mb-2">No servers connected yet.</p>
      <p className="text-gray-600 text-sm mb-6">Generate a token and install the agent on your server.</p>

      <div className="flex items-center gap-2 justify-center mb-4">
        <input
          value={label}
          onChange={e => setLabel(e.target.value)}
          placeholder="Label (e.g. homelab-01)"
          className="bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm text-white
                     focus:outline-none focus:border-brand-500 w-48"
        />
        <button
          onClick={generate}
          disabled={loading}
          className="bg-brand-500 hover:bg-brand-600 text-white text-sm px-4 py-2 rounded-lg
                     transition-colors disabled:opacity-50">
          {loading ? '…' : 'Generate token'}
        </button>
      </div>

      {token && (
        <div className="mt-4 text-left max-w-xl mx-auto">
          <p className="text-xs text-gray-400 mb-2">Install command:</p>
          <pre className="bg-gray-800 rounded-lg p-4 text-xs text-green-400 overflow-x-auto whitespace-pre-wrap break-all">
{`sudo bash install.sh \\
  --backend http://YOUR_SERVER_IP:8000 \\
  --token ${token}`}
          </pre>
        </div>
      )}
    </div>
  )
}
