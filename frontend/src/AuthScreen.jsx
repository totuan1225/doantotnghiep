import React, { useState } from 'react'
import { api } from './api.js'

export default function AuthScreen({ onAuthenticated }) {
  const [mode, setMode] = useState('login')
  const [name, setName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function submit(event) {
    event.preventDefault()
    setBusy(true)
    setError('')
    try {
      const user = mode === 'login'
        ? await api.login({ email, password })
        : await api.register({ name, email, password })
      onAuthenticated(user)
    } catch (err) {
      setError(err?.message || 'Không thể xác thực tài khoản.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <main style={styles.page}>
      <form onSubmit={submit} style={styles.card}>
        <div style={styles.mark}>PI</div>
        <p style={styles.eyebrow}>PICKLEIQ · VIDEO ANALYSIS</p>
        <h1 style={styles.title}>{mode === 'login' ? 'Chào mừng trở lại' : 'Tạo tài khoản'}</h1>
        <p style={styles.subtitle}>Đăng nhập để xem và phân tích video của bạn.</p>
        {mode === 'register' && (
          <label style={styles.label}>
            Họ tên
            <input autoComplete="name" required maxLength={120} value={name}
              onChange={(event) => setName(event.target.value)} style={styles.input} />
          </label>
        )}
        <label style={styles.label}>
          Email
          <input type="email" autoComplete="email" required maxLength={255} value={email}
            onChange={(event) => setEmail(event.target.value)} style={styles.input} />
        </label>
        <label style={styles.label}>
          Mật khẩu
          <input type="password" autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
            required minLength={mode === 'login' ? 1 : 10} maxLength={128} value={password}
            onChange={(event) => setPassword(event.target.value)} style={styles.input} />
          {mode === 'register' && <small style={styles.hint}>Ít nhất 10 ký tự.</small>}
        </label>
        {error && <div role="alert" style={styles.error}>{error}</div>}
        <button disabled={busy} type="submit" style={styles.submit}>
          {busy ? 'Đang xử lý…' : mode === 'login' ? 'Đăng nhập' : 'Tạo tài khoản'}
        </button>
        <p style={styles.switch}>
          {mode === 'login' ? 'Chưa có tài khoản?' : 'Đã có tài khoản?'}{' '}
          <button type="button" style={styles.link} onClick={() => { setError(''); setMode(mode === 'login' ? 'register' : 'login') }}>
            {mode === 'login' ? 'Đăng ký' : 'Đăng nhập'}
          </button>
        </p>
      </form>
    </main>
  )
}

const styles = {
  page: { minHeight: '100vh', display: 'grid', placeItems: 'center', padding: 24, background: '#0f131c', color: '#edf2e8', fontFamily: 'Inter, system-ui, sans-serif' },
  card: { width: 'min(100%, 430px)', padding: 36, border: '1px solid #303a32', borderRadius: 20, background: '#171d19', boxShadow: '0 24px 70px #0007' },
  mark: { width: 42, height: 42, display: 'grid', placeItems: 'center', borderRadius: 12, background: '#ccff80', color: '#233512', fontWeight: 900 },
  eyebrow: { margin: '24px 0 8px', color: '#a7c17c', fontSize: 11, letterSpacing: '0.14em', fontWeight: 700 },
  title: { margin: 0, fontSize: 28, letterSpacing: '-0.03em' },
  subtitle: { margin: '8px 0 24px', color: '#a8b1a5', fontSize: 14 },
  label: { display: 'grid', gap: 7, marginTop: 16, color: '#d8e0d3', fontSize: 13, fontWeight: 600 },
  input: { width: '100%', boxSizing: 'border-box', padding: '12px 13px', border: '1px solid #414b43', borderRadius: 10, background: '#0f1411', color: '#edf2e8', fontSize: 15, outlineColor: '#ccff80' },
  hint: { color: '#98a397', fontWeight: 400 },
  error: { marginTop: 16, padding: '10px 12px', borderRadius: 9, background: '#402522', color: '#ffb9ad', fontSize: 13 },
  submit: { width: '100%', marginTop: 22, padding: 13, border: 0, borderRadius: 10, background: '#ccff80', color: '#213600', fontSize: 15, fontWeight: 800, cursor: 'pointer' },
  switch: { margin: '20px 0 0', textAlign: 'center', color: '#a8b1a5', fontSize: 13 },
  link: { border: 0, background: 'none', color: '#ccff80', cursor: 'pointer', font: 'inherit', fontWeight: 700 },
}
