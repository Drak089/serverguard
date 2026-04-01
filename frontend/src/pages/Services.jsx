import { useEffect, useState } from 'react'
import { api } from '../api'
import Navbar from '../components/Navbar'

// ── Icon rendering ────────────────────────────────────────────────────────────

const EMOJI_ICONS = {
  nextcloud:      '☁️',
  gitea:          '🐙',
  pihole:         '🛡️',
  paperless:      '📄',
  frigate:        '📷',
  jellyfin:       '🎬',
  plex:           '🎬',
  grafana:        '📊',
  portainer:      '🐳',
  docker:         '🐳',
  vaultwarden:    '🔐',
  homeassistant:  '🏠',
  homepage:       '🏠',
  trilium:        '📝',
  immich:         '🖼️',
  prowlarr:       '🔍',
  sonarr:         '📺',
  radarr:         '🎥',
  overseerr:      '🎞️',
  'uptime-kuma':  '💓',
  pangolin:       '🔒',
  default:        '🔲',
}

function ServiceIcon({ icon, color, size = 'lg' }) {
  const emoji = EMOJI_ICONS[icon] ?? EMOJI_ICONS.default
  const dim = size === 'lg' ? 'w-14 h-14 text-2xl' : 'w-9 h-9 text-base'
  return (
    <div
      className={`${dim} rounded-xl flex items-center justify-center shrink-0`}
      style={{ backgroundColor: color + '22', border: `1px solid ${color}44` }}
    >
      <span>{emoji}</span>
    </div>
  )
}

// ── Service card ──────────────────────────────────────────────────────────────

function ServiceCard({ service, onEdit, onDelete }) {
  return (
    <div className="bg-gray-900 border border-gray-800 hover:border-gray-700 rounded-xl p-4 flex flex-col gap-3 group">
      <div className="flex items-start gap-3">
        <ServiceIcon icon={service.icon} color={service.color} />
        <div className="flex-1 min-w-0">
          <h3 className="text-white font-medium truncate">{service.name}</h3>
          <p className="text-xs text-gray-500 truncate mt-0.5">{service.url}</p>
          {service.description && (
            <p className="text-xs text-gray-600 mt-1 line-clamp-2">{service.description}</p>
          )}
        </div>
      </div>
      <div className="flex items-center gap-2 mt-auto pt-1 border-t border-gray-800">
        <a
          href={service.url}
          target="_blank"
          rel="noopener noreferrer"
          className="flex-1 text-center text-xs text-brand-400 hover:text-brand-300 py-1 rounded transition-colors"
        >
          Open →
        </a>
        <button
          onClick={() => onEdit(service)}
          className="text-xs text-gray-500 hover:text-white px-2 py-1 rounded transition-colors"
        >
          Edit
        </button>
        <button
          onClick={() => onDelete(service.id)}
          className="text-xs text-gray-600 hover:text-red-400 px-2 py-1 rounded transition-colors"
        >
          ✕
        </button>
      </div>
    </div>
  )
}

// ── Discover modal ────────────────────────────────────────────────────────────

function DiscoverModal({ suggestions, onAdd, onClose }) {
  const [selected, setSelected] = useState(() => new Set(suggestions.map((_, i) => i)))
  const [urls, setUrls] = useState(() => Object.fromEntries(suggestions.map((s, i) => [i, s.url])))

  function toggle(i) {
    setSelected(prev => {
      const next = new Set(prev)
      next.has(i) ? next.delete(i) : next.add(i)
      return next
    })
  }

  function submit() {
    const toAdd = suggestions
      .filter((_, i) => selected.has(i))
      .map((s, i) => ({ ...s, url: urls[i] }))
    onAdd(toAdd)
  }

  return (
    <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4">
      <div className="bg-gray-900 border border-gray-700 rounded-2xl w-full max-w-lg max-h-[80vh] flex flex-col">
        <div className="p-5 border-b border-gray-800">
          <h2 className="text-white font-semibold">Discovered Services</h2>
          <p className="text-sm text-gray-500 mt-1">
            {suggestions.length} service(s) found from running Docker containers.
            Edit URLs if needed, then select which to add.
          </p>
        </div>

        <div className="overflow-y-auto flex-1 p-3 space-y-2">
          {suggestions.map((s, i) => (
            <div
              key={i}
              className={`flex items-center gap-3 p-3 rounded-xl border cursor-pointer transition-colors
                ${selected.has(i) ? 'border-brand-500/50 bg-brand-500/5' : 'border-gray-800 bg-gray-800/50'}`}
              onClick={() => toggle(i)}
            >
              <input
                type="checkbox"
                checked={selected.has(i)}
                onChange={() => toggle(i)}
                onClick={e => e.stopPropagation()}
                className="accent-brand-500"
              />
              <ServiceIcon icon={s.icon} color={s.color} size="sm" />
              <div className="flex-1 min-w-0" onClick={e => e.stopPropagation()}>
                <p className="text-sm text-white font-medium">{s.name}</p>
                <input
                  value={urls[i]}
                  onChange={e => setUrls(prev => ({ ...prev, [i]: e.target.value }))}
                  className="mt-1 w-full bg-gray-700 border border-gray-600 rounded px-2 py-1
                             text-xs text-gray-300 focus:outline-none focus:border-brand-500"
                  onClick={e => e.stopPropagation()}
                />
                <p className="text-xs text-gray-600 mt-0.5">{s.hostname} · port {s.port}</p>
              </div>
            </div>
          ))}
        </div>

        <div className="p-4 border-t border-gray-800 flex justify-end gap-3">
          <button onClick={onClose} className="text-sm text-gray-400 hover:text-white px-4 py-2 rounded-lg">
            Cancel
          </button>
          <button
            onClick={submit}
            disabled={selected.size === 0}
            className="bg-brand-500 hover:bg-brand-600 text-white text-sm px-4 py-2 rounded-lg
                       transition-colors disabled:opacity-40"
          >
            Add {selected.size} service{selected.size !== 1 ? 's' : ''}
          </button>
        </div>
      </div>
    </div>
  )
}

// ── Edit / Add modal ──────────────────────────────────────────────────────────

const ICON_OPTIONS = Object.keys(EMOJI_ICONS).map(k => ({ value: k, label: `${EMOJI_ICONS[k]} ${k}` }))

function EditModal({ service, onSave, onClose }) {
  const [form, setForm] = useState({
    name:        service?.name        ?? '',
    url:         service?.url         ?? '',
    description: service?.description ?? '',
    icon:        service?.icon        ?? 'default',
    color:       service?.color       ?? '#0ea5e9',
  })

  function set(key, val) { setForm(prev => ({ ...prev, [key]: val })) }

  return (
    <div className="fixed inset-0 bg-black/70 flex items-center justify-center z-50 p-4">
      <div className="bg-gray-900 border border-gray-700 rounded-2xl w-full max-w-md">
        <div className="p-5 border-b border-gray-800">
          <h2 className="text-white font-semibold">{service ? 'Edit Service' : 'Add Service'}</h2>
        </div>
        <div className="p-5 space-y-4">
          {[
            { label: 'Name',        key: 'name',        type: 'text',  placeholder: 'Nextcloud' },
            { label: 'URL',         key: 'url',         type: 'url',   placeholder: 'http://192.168.1.10:9000' },
            { label: 'Description', key: 'description', type: 'text',  placeholder: 'Optional' },
          ].map(({ label, key, type, placeholder }) => (
            <div key={key}>
              <label className="text-xs text-gray-400 mb-1 block">{label}</label>
              <input
                type={type}
                value={form[key]}
                onChange={e => set(key, e.target.value)}
                placeholder={placeholder}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm
                           text-white focus:outline-none focus:border-brand-500"
              />
            </div>
          ))}
          <div className="grid grid-cols-2 gap-4">
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Icon</label>
              <select
                value={form.icon}
                onChange={e => set('icon', e.target.value)}
                className="w-full bg-gray-800 border border-gray-700 rounded-lg px-3 py-2 text-sm
                           text-white focus:outline-none focus:border-brand-500"
              >
                {ICON_OPTIONS.map(o => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="text-xs text-gray-400 mb-1 block">Color</label>
              <div className="flex items-center gap-2">
                <input
                  type="color"
                  value={form.color}
                  onChange={e => set('color', e.target.value)}
                  className="w-10 h-10 rounded bg-gray-800 border border-gray-700 cursor-pointer"
                />
                <span className="text-xs text-gray-500">{form.color}</span>
              </div>
            </div>
          </div>
        </div>
        <div className="p-4 border-t border-gray-800 flex justify-end gap-3">
          <button onClick={onClose} className="text-sm text-gray-400 hover:text-white px-4 py-2 rounded-lg">
            Cancel
          </button>
          <button
            onClick={() => onSave(form)}
            disabled={!form.name || !form.url}
            className="bg-brand-500 hover:bg-brand-600 text-white text-sm px-4 py-2 rounded-lg
                       transition-colors disabled:opacity-40"
          >
            Save
          </button>
        </div>
      </div>
    </div>
  )
}

// ── Main page ─────────────────────────────────────────────────────────────────

export default function Services() {
  const [services,    setServices]    = useState([])
  const [loading,     setLoading]     = useState(true)
  const [discovering, setDiscovering] = useState(false)
  const [suggestions, setSuggestions] = useState(null)
  const [editTarget,  setEditTarget]  = useState(undefined) // undefined=closed, null=new, obj=edit

  async function load() {
    try {
      setServices(await api.getServices())
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [])

  async function discover() {
    setDiscovering(true)
    try {
      const found = await api.discoverServices()
      if (found.length === 0) {
        alert('No new services found. All running containers with exposed ports are already added, or no ports are exposed.')
        return
      }
      setSuggestions(found)
    } finally {
      setDiscovering(false)
    }
  }

  async function handleDiscoverAdd(items) {
    for (const item of items) {
      await api.createService({
        name:      item.name,
        url:       item.url,
        icon:      item.icon,
        color:     item.color,
        host_id:   item.host_id,
        container: item.container,
      })
    }
    setSuggestions(null)
    load()
  }

  async function handleEditSave(form) {
    if (editTarget?.id) {
      await api.updateService(editTarget.id, form)
    } else {
      await api.createService(form)
    }
    setEditTarget(undefined)
    load()
  }

  async function handleDelete(id) {
    if (!confirm('Remove this service?')) return
    await api.deleteService(id)
    load()
  }

  return (
    <div className="min-h-screen">
      <Navbar />
      <main className="max-w-6xl mx-auto px-6 py-8">

        <div className="flex items-center justify-between mb-6">
          <h1 className="text-xl font-semibold text-white">Services</h1>
          <div className="flex gap-3">
            <button
              onClick={discover}
              disabled={discovering}
              className="flex items-center gap-2 bg-gray-800 hover:bg-gray-700 border border-gray-700
                         text-white text-sm px-4 py-2 rounded-lg transition-colors disabled:opacity-50"
            >
              {discovering ? '⟳ Scanning…' : '⟳ Discover'}
            </button>
            <button
              onClick={() => setEditTarget(null)}
              className="bg-brand-500 hover:bg-brand-600 text-white text-sm px-4 py-2 rounded-lg transition-colors"
            >
              + Add
            </button>
          </div>
        </div>

        {loading ? (
          <p className="text-gray-500 text-sm">Loading…</p>
        ) : services.length === 0 ? (
          <div className="border border-dashed border-gray-800 rounded-xl p-12 text-center">
            <p className="text-gray-400 mb-2">No services yet.</p>
            <p className="text-gray-600 text-sm mb-6">
              Click <strong className="text-gray-400">⟳ Discover</strong> to auto-detect services from your Docker containers,
              or <strong className="text-gray-400">+ Add</strong> to add one manually.
            </p>
          </div>
        ) : (
          <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-4 xl:grid-cols-5 gap-4">
            {services.map(s => (
              <ServiceCard
                key={s.id}
                service={s}
                onEdit={setEditTarget}
                onDelete={handleDelete}
              />
            ))}
          </div>
        )}
      </main>

      {suggestions && (
        <DiscoverModal
          suggestions={suggestions}
          onAdd={handleDiscoverAdd}
          onClose={() => setSuggestions(null)}
        />
      )}

      {editTarget !== undefined && (
        <EditModal
          service={editTarget}
          onSave={handleEditSave}
          onClose={() => setEditTarget(undefined)}
        />
      )}
    </div>
  )
}
