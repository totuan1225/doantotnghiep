import React, { useEffect, useState } from 'react'
import App from './App.jsx'
import StudioApp from './studio/StudioApp.jsx'
import AuthScreen from './AuthScreen.jsx'
import AdminApp from './admin/AdminApp.jsx'
import { api, authToken } from './api.js'

// Lets the same session flip between the PickleIQ consumer flow and the
// internal dev/testing tool (App.jsx — Home + Workspace, unchanged) without
// a page reload. /testing still deep-links straight into the dev tool.
const routeMode = () => ({ '/testing': 'testing', '/admin': 'admin' })[window.location.pathname.replace(/\/$/, '')] || 'consumer'

const barStyle = {
  position: 'fixed', top: 8, right: 8, zIndex: 1000,
  background: '#fff', border: '1px solid #ccc', borderRadius: 6,
  padding: '4px 6px', display: 'flex', gap: 6, boxShadow: '0 1px 4px rgba(0,0,0,0.15)',
}
const btnStyle = (active) => ({
  fontWeight: active ? 'bold' : 'normal', textDecoration: active ? 'underline' : 'none',
})

// The consumer redesign folds its own "Testing" tab into PickleIQApp's
// header (see Header.jsx) instead of the floating corner bar below — this
// is that same button's exact style, exported so both call sites render an
// identical, unstyled-by-the-redesign tab.
export const TESTING_TAB_STYLE = btnStyle(false)

export default function AppRoot() {
  const [mode, setMode] = useState(routeMode)
  const [workspaceVisited, setWorkspaceVisited] = useState(() => routeMode() !== 'admin')
  const [user, setUser] = useState(null)
  const [checkingSession, setCheckingSession] = useState(true)

  const navigate = (next) => {
    if (next !== 'admin') setWorkspaceVisited(true)
    window.history.pushState({}, '', next === 'consumer' ? '/' : `/${next}`)
    setMode(next)
  }
  useEffect(() => {
    const pop = () => { const next = routeMode(); if (next !== 'admin') setWorkspaceVisited(true); setMode(next) }
    window.addEventListener('popstate', pop)
    return () => window.removeEventListener('popstate', pop)
  }, [])
  const logout = () => api.logout().catch(() => {}).finally(() => setUser(null))
  const acceptSession = (nextUser) => {
    if (nextUser.role === 'ADMIN' && window.location.pathname.replace(/\/$/, '') === '') {
      window.history.replaceState({}, '', '/admin')
      setMode('admin')
      setWorkspaceVisited(false)
    }
    setUser(nextUser)
  }

  useEffect(() => {
    const onUnauthorized = () => setUser(null)
    window.addEventListener('pickleiq:unauthorized', onUnauthorized)
    if (!authToken.get()) {
      setCheckingSession(false)
      return () => window.removeEventListener('pickleiq:unauthorized', onUnauthorized)
    }
    api.me().then(acceptSession).catch(() => authToken.clear()).finally(() => setCheckingSession(false))
    return () => window.removeEventListener('pickleiq:unauthorized', onUnauthorized)
  }, [])

  if (checkingSession) {
    return <div style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', background: '#0f131c', color: '#ccff80' }}>Đang kiểm tra phiên đăng nhập…</div>
  }
  if (!user) return <AuthScreen onAuthenticated={acceptSession} />

  const canUseTesting = user.role === 'ADMIN'
  const showTestingDenied = mode === 'testing' && !canUseTesting

  const adminView = canUseTesting
    ? <AdminApp user={user} onLogout={logout} onHome={() => navigate('consumer')} />
    : <div style={{ minHeight: '100vh', display: 'grid', placeContent: 'center', gap: 16, background: '#0f131b', color: '#edf2f7' }}>
      <h1>Không có quyền quản trị</h1><p>Trang này dành cho tài khoản có vai trò ADMIN.</p><button onClick={() => navigate('consumer')}>Về PickleIQ</button><button onClick={logout}>Đăng xuất</button>
    </div>

  // Both stay mounted at all times — switching modes only toggles which is
  // visible (display:none), so in-progress state (which video, which stage,
  // upload/poll timers) survives flipping back and forth instead of being
  // torn down and reset on every switch.
  return (
    <>
      {mode === 'admin' && adminView}
      {/* Only needed as a way back to PickleIQ while inside Testing — the
          consumer flow's own header carries the Testing tab now. */}
      {mode === 'testing' && (
        <div style={{ ...barStyle, top: 'auto', bottom: 12, alignItems: 'center', background: '#171d19', borderColor: '#303a32', color: '#edf2e8' }}>
          <span style={{ fontSize: 12, padding: '0 8px' }}>{user.name} · {user.role}</span>
          <button style={{ background: '#ccff80', color: '#213600', borderColor: '#a3e635', fontWeight: 700 }}
            onClick={logout}>
            Đăng xuất
          </button>
        </div>
      )}
      {mode === 'testing' && canUseTesting && (
        <div style={barStyle}>
          <button style={btnStyle(false)} onClick={() => navigate('consumer')}>PickleIQ</button>
          <button style={btnStyle(false)} onClick={() => navigate('admin')}>Quản trị</button>
          <button style={btnStyle(true)} onClick={() => setMode('testing')}>Testing</button>
        </div>
      )}
      <div className="studio-consumer-shell" data-active={mode === 'consumer'} style={{ display: mode === 'consumer' ? 'block' : 'none' }}>
        {workspaceVisited && <StudioApp user={user}
          onLogout={logout}
          onOpenAdmin={canUseTesting ? () => navigate('admin') : null}
          canManageSettings={canUseTesting}
          onSwitchToTesting={canUseTesting ? () => navigate('testing') : null} />}
      </div>
      {showTestingDenied && <div style={{ minHeight: '100vh', display: 'grid', placeItems: 'center', color: '#edf2e8' }}>Bạn không có quyền truy cập công cụ nội bộ. <button onClick={() => { setMode('consumer'); window.history.replaceState({}, '', '/') }}>Về PickleIQ</button></div>}
      {canUseTesting && workspaceVisited && (
        <div style={{ display: mode === 'testing' ? 'block' : 'none' }}>
          <App />
        </div>
      )}
    </>
  )
}
