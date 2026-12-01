import { requestJson } from '../api.js'

export const adminApi = {
  get: (path, params = {}, signal) => requestJson(`/api/admin/${path}?${new URLSearchParams(params)}`, { signal }),
  changeUser: (id, body) => requestJson(`/api/admin/users/${encodeURIComponent(id)}`, {
    method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body),
  }),
  jobAction: (id, action, reason) => requestJson(`/api/admin/jobs/${encodeURIComponent(id)}/${action}`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ reason }),
  }),
}
