import { useEffect, useState } from 'react'
import { useParams, useNavigate } from 'react-router-dom'
import { LineChart, Line, XAxis, YAxis, Tooltip, ResponsiveContainer } from 'recharts'
import { api } from '../api'
import Navbar from '../components/Navbar'
import StatusBadge from '../components/StatusBadge'
import MetricBar from '../components/MetricBar'

function bytes(n) {
  if (!n) return '—'
  const units = ['B', 'KB', 'MB', 'GB', 'TB']
  let i = 0
  while (n >= 1024 && i < units.length - 1) { n /= 1024; i++ }
  return `${n.toFixed(1)} ${units[i]}`
}

function uptime(seconds) {
  if (!seconds) return '—'
  const d = Math.floor(seconds / 86400)
  const h = Math.floor((seconds % 86400) / 3600)
  const m = Math.floor((seconds % 3600) / 60)
  return [d && `${d}d`, h && `${h}h`, `${m}m`].filter(Boolean).join(' ')
}

function Section({ title, children }) {
  return (
    <div className="bg-gray-900 border border-gray-800 rounded-xl p-5">
      <h2 className="text-sm font-semibold text-gray-400 uppercase tracking-wider mb-4">{title}</h2>
      {children}
    </div>
  )
}

const SEVERITY_COLORS = {
  critical: { dot: 'bg-red-500',    text: 'text-red-400'    },
  warning:  { dot: 'bg-yellow-500', text: 'text-yellow-400' },
  info:     { dot: 'bg-blue-500',   text: 'text-blue-400'   },
}

const STATUS_ICON = {
  pass:    { icon: '✓', cls: 'text-green-400' },
  fail:    { icon: '✗', cls: 'text-red-400'   },
  warn:    { icon: '!', cls: 'text-yellow-400' },
  unknown: { icon: '?', cls: 'text-gray-500'  },
}

function SecurityAudit({ audit }) {
  if (!audit) return <p className="text-gray-600 text-sm">No audit data yet.</p>

  const { findings = [], summary = {} } = audit

  return (
    <div className="space-y-1">
      {/* Summary bar */}
      <div className="flex gap-4 text-sm mb-3">
        {summary.critical > 0 && (
          <span className="text-red-400">{summary.critical} critical</span>
        )}
        {summary.warnings > 0 && (
          <span className="text-yellow-400">{summary.warnings} warning(s)</span>
        )}
        {summary.critical === 0 && summary.warnings === 0 && (
          <span className="text-green-400">All checks passed</span>
        )}
        <span className="text-gray-600">{summary.total} checks total</span>
      </div>

      {/* Findings list */}
      <div className="divide-y divide-gray-800">
        {findings.map((f) => {
          const sc = SEVERITY_COLORS[f.severity] ?? SEVERITY_COLORS.info
          const si = STATUS_ICON[f.status] ?? STATUS_ICON.unknown
          return (
            <div key={f.id} className="flex items-start gap-3 py-2.5">
              {/* Status icon */}
              <span className={`font-mono font-bold mt-0.5 w-4 shrink-0 ${si.cls}`}>{si.icon}</span>
              {/* Severity dot */}
              <span className={`w-2 h-2 rounded-full shrink-0 mt-1.5 ${sc.dot}`} />
              <div className="min-w-0">
                <p className="text-sm text-white leading-snug">{f.title}</p>
                <p className="text-xs text-gray-500 mt-0.5">{f.detail}</p>
              </div>
              <span className={`ml-auto text-xs shrink-0 ${sc.text}`}>{f.severity}</span>
            </div>
          )
        })}
      </div>
    </div>
  )
}

export default function ServerDetail() {
  const { hostId } = useParams()
  const navigate   = useNavigate()

  async function handleDelete() {
    if (!confirm(`Remove this server and all its data?`)) return
    await api.deleteServer(hostId)
    navigate('/')
  }
  const [server, setServer]   = useState(null)
  const [history, setHistory] = useState([])
  const [loading, setLoading] = useState(true)

  async function load() {
    try {
      const [srv, hist] = await Promise.all([
        api.getServer(hostId),
        api.getHistory(hostId, 60),
      ])
      setServer(srv)
      setHistory(hist.map(h => ({
        time: new Date(h.timestamp * 1000).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }),
        cpu: h.cpu_percent,
        mem: h.memory_percent,
      })))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
    const interval = setInterval(load, 15000)
    return () => clearInterval(interval)
  }, [hostId])

  if (loading) return <div className="min-h-screen"><Navbar /><p className="p-8 text-gray-500">Loading…</p></div>
  if (!server)  return <div className="min-h-screen"><Navbar /><p className="p-8 text-gray-500">Server not found.</p></div>

  const m = server.metrics ?? {}
  const cpu = m.cpu ?? {}
  const mem = m.memory ?? {}

  return (
    <div className="min-h-screen">
      <Navbar />
      <main className="max-w-6xl mx-auto px-6 py-8 space-y-6">

        {/* Header */}
        <div className="flex items-center gap-4">
          <button onClick={() => navigate('/')} className="text-gray-500 hover:text-white transition-colors">
            ← Back
          </button>
          <button
            onClick={handleDelete}
            className="ml-auto text-xs text-gray-600 hover:text-red-400 transition-colors px-2 py-1 rounded border border-transparent hover:border-red-400/30"
          >
            Remove server
          </button>
          <div className="flex-1">
            <div className="flex items-center gap-3">
              <h1 className="text-xl font-semibold text-white">{server.hostname}</h1>
              <StatusBadge status={server.status} />
            </div>
            <p className="text-sm text-gray-500 mt-0.5">
              {server.os} {server.os_version} · {server.arch}
            </p>
          </div>
        </div>

        {/* Top metrics */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4">
          {[
            { label: 'CPU',    value: `${cpu.percent ?? '—'}%` },
            { label: 'Memory', value: `${mem.percent ?? '—'}%` },
            { label: 'Uptime', value: uptime(m.uptime?.uptime_seconds) },
            { label: 'Cores',  value: cpu.count_logical ?? '—' },
          ].map(({ label, value }) => (
            <div key={label} className="bg-gray-900 border border-gray-800 rounded-xl p-4">
              <p className="text-xs text-gray-500 mb-1">{label}</p>
              <p className="text-2xl font-bold text-white">{value}</p>
            </div>
          ))}
        </div>

        {/* Charts */}
        {history.length > 1 && (
          <Section title="Last 60 minutes">
            <ResponsiveContainer width="100%" height={160}>
              <LineChart data={history}>
                <XAxis dataKey="time" tick={{ fill: '#6b7280', fontSize: 11 }} interval="preserveStartEnd" />
                <YAxis domain={[0, 100]} tick={{ fill: '#6b7280', fontSize: 11 }} unit="%" width={36} />
                <Tooltip
                  contentStyle={{ background: '#111827', border: '1px solid #374151', borderRadius: 8 }}
                  labelStyle={{ color: '#9ca3af' }}
                />
                <Line type="monotone" dataKey="cpu" stroke="#0ea5e9" dot={false} strokeWidth={2} name="CPU" />
                <Line type="monotone" dataKey="mem" stroke="#8b5cf6" dot={false} strokeWidth={2} name="Memory" />
              </LineChart>
            </ResponsiveContainer>
          </Section>
        )}

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Memory detail */}
          <Section title="Memory">
            <div className="space-y-3">
              <MetricBar label="RAM used" value={mem.percent} />
              <MetricBar label="Swap used" value={mem.swap_percent} />
              <div className="grid grid-cols-2 gap-2 mt-3 text-sm">
                <div><span className="text-gray-500">Total</span> <span className="text-white ml-2">{bytes(mem.total)}</span></div>
                <div><span className="text-gray-500">Available</span> <span className="text-white ml-2">{bytes(mem.available)}</span></div>
              </div>
            </div>
          </Section>

          {/* Disks */}
          <Section title="Disks">
            {m.disks?.length ? (
              <div className="space-y-3">
                {m.disks.map((d, i) => (
                  <div key={i}>
                    <MetricBar label={d.mountpoint} value={d.percent} />
                    <p className="text-xs text-gray-600 mt-0.5">{bytes(d.used)} / {bytes(d.total)}</p>
                  </div>
                ))}
              </div>
            ) : <p className="text-gray-600 text-sm">No disk data</p>}
          </Section>

          {/* Open Ports */}
          <Section title="Open Ports">
            {m.ports?.length ? (
              <div className="divide-y divide-gray-800">
                {m.ports.map((p, i) => (
                  <div key={i} className="flex items-center justify-between py-2 text-sm">
                    <span className="text-brand-400 font-mono">{p.port}</span>
                    <span className="text-gray-400">{p.process}</span>
                    <span className="text-gray-600 text-xs">{p.address}</span>
                  </div>
                ))}
              </div>
            ) : <p className="text-gray-600 text-sm">No open ports detected</p>}
          </Section>

          {/* Docker */}
          <Section title="Docker">
            {m.docker?.available ? (
              <>
                <div className="flex gap-4 mb-3 text-sm">
                  <span className="text-green-400">{m.docker.running} running</span>
                  <span className="text-gray-500">{m.docker.stopped} stopped</span>
                </div>
                <div className="divide-y divide-gray-800">
                  {m.docker.containers?.map((c, i) => (
                    <div key={i} className="flex items-center justify-between py-2 text-sm">
                      <span className="text-white">{c.name}</span>
                      <span className={c.state === 'running' ? 'text-green-400' : 'text-gray-500'}>{c.state}</span>
                    </div>
                  ))}
                </div>
              </>
            ) : <p className="text-gray-600 text-sm">Docker not available</p>}
          </Section>
        </div>

        {/* Services */}
        {m.services?.length > 0 && (
          <Section title="Systemd Services">
            <div className="divide-y divide-gray-800 max-h-64 overflow-y-auto">
              {m.services.map((s, i) => (
                <div key={i} className="flex items-center justify-between py-2 text-sm">
                  <span className="text-white">{s.name}</span>
                  <span className={s.active === 'active' ? 'text-green-400' : 'text-gray-500'}>
                    {s.active} ({s.sub})
                  </span>
                </div>
              ))}
            </div>
          </Section>
        )}

        {/* Security Audit */}
        <Section title="Security Audit">
          <SecurityAudit audit={m.audit} />
        </Section>

      </main>
    </div>
  )
}
