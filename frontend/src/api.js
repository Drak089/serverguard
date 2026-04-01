const BASE = '/api/v1'

function getToken() {
  return localStorage.getItem('sg_token')
}

async function request(path, options = {}) {
  const token = getToken()
  const res = await fetch(`${BASE}${path}`, {
    ...options,
    headers: {
      'Content-Type': 'application/json',
      ...(token ? { Authorization: `Bearer ${token}` } : {}),
      ...options.headers,
    },
  })
  if (res.status === 401) {
    localStorage.removeItem('sg_token')
    window.location.href = '/login'
    return
  }
  if (!res.ok) throw new Error(`HTTP ${res.status}`)
  if (res.status === 204) return null
  return res.json()
}

export const api = {
  login: (username, password) =>
    request('/auth/login', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),

  getServers: () => request('/servers'),

  getServer:    (hostId) => request(`/servers/${hostId}`),
  deleteServer: (hostId) => request(`/servers/${hostId}`, { method: 'DELETE' }),

  getHistory: (hostId, minutes = 60) =>
    request(`/servers/${hostId}/history?minutes=${minutes}`),

  createToken: (label) =>
    request('/servers/tokens', {
      method: 'POST',
      body: JSON.stringify({ label }),
    }),

  getAlerts:      (limit = 100) => request(`/alerts?limit=${limit}`),
  getAlertConfig: ()            => request('/alerts/config'),
  sendTestAlert:  ()            => request('/alerts/test', { method: 'POST' }),

  getServices:     ()       => request('/services'),
  discoverServices:()       => request('/services/discover'),
  createService:   (data)   => request('/services', { method: 'POST', body: JSON.stringify(data) }),
  updateService:   (id, data) => request(`/services/${id}`, { method: 'PUT', body: JSON.stringify(data) }),
  deleteService:   (id)     => request(`/services/${id}`, { method: 'DELETE' }),
}
