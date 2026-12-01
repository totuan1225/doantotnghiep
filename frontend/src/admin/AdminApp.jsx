import React, { useEffect, useRef, useState } from 'react'
import { adminApi } from './api.js'
import './admin.css'

const STATUS = { active: 'Hoạt động', disabled: 'Đã khóa', queued: 'Đang chờ', running: 'Đang xử lý', done: 'Hoàn thành', error: 'Lỗi', cancelled: 'Đã hủy' }
const ROLES = { ADMIN: 'Quản trị viên', COACH: 'Huấn luyện viên', LEARNER: 'Học viên' }
const NAV = [['overview', 'Tổng quan', '◫'], ['users', 'Tài khoản', '◉'], ['videos', 'Video', '▷'], ['jobs', 'Tác vụ phân tích', '≋'], ['audit', 'Nhật ký quản trị', '☷'], ['system', 'Hệ thống & tích hợp', '⚙']]
const date = value => value ? new Date(value * 1000).toLocaleString('vi-VN') : '—'
const badge = value => <span className={`ad-badge ad-${value}`}>{STATUS[value] || value || 'Chưa phân tích'}</span>

function useData(path, params, revision) {
  const [state, setState] = useState({ data: null, loading: true, error: '' })
  const key = JSON.stringify(params)
  useEffect(() => {
    const controller = new AbortController()
    setState({ data: null, loading: true, error: '' })
    adminApi.get(path, JSON.parse(key), controller.signal)
      .then(data => { if (!controller.signal.aborted) setState({ data, loading: false, error: '' }) })
      .catch(error => { if (!controller.signal.aborted) setState({ data: null, loading: false, error: error.message }) })
    return () => controller.abort()
  }, [path, key, revision])
  return state
}

function Notice({ state, children }) {
  if (state.loading) return <p className="ad-empty" role="status">Đang tải dữ liệu…</p>
  if (state.error) return <p className="ad-error" role="alert">Không tải được dữ liệu: {state.error}</p>
  return children
}

function Pager({ data, page, setPage }) {
  const pages = Math.max(1, Math.ceil((data?.total || 0) / 20))
  return <footer className="ad-pager"><span>{data?.total || 0} kết quả · Trang {page}/{pages}</span><div>
    <button disabled={page <= 1} onClick={() => setPage(page - 1)}>Trước</button>
    <button disabled={page >= pages} onClick={() => setPage(page + 1)}>Sau</button>
  </div></footer>
}

function Modal({ title, close, children }) {
  const ref = useRef(null)
  useEffect(() => { ref.current.showModal() }, [])
  return <dialog className="ad-dialog" ref={ref} onCancel={close} onClick={e => { if (e.target === ref.current) close() }}>
    <header><h2>{title}</h2><button aria-label="Đóng chi tiết" onClick={close}>×</button></header>{children}
  </dialog>
}

function AccountPanel({ account, user, close, refresh }) {
  const [role, setRole] = useState(account.role)
  const [status, setStatus] = useState(account.status)
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function save(event) {
    event.preventDefault(); setBusy(true); setError('')
    try { await adminApi.changeUser(account.id, { role, status, reason: reason.trim() }); refresh('Đã lưu tài khoản. Các phiên đăng nhập cũ đã được vô hiệu hóa.'); close() }
    catch (e) { setError(e.message); setBusy(false) }
  }
  return <Modal title="Chi tiết tài khoản" close={() => { if (!busy) close() }}>
    <div className="ad-detail"><strong>{account.name}</strong><span>{account.email}</span><small>ID: {account.id}</small>
      <span>Ngày tạo: {date(account.created_at)} · {account.video_count} video</span></div>
    <form onSubmit={save}>
      <label>Vai trò<select value={role} disabled={busy || account.id === user.id} onChange={e => setRole(e.target.value)}>
        {Object.entries(ROLES).map(([key, label]) => <option key={key} value={key}>{label}</option>)}</select></label>
      <label>Trạng thái<select value={status} disabled={busy || account.id === user.id} onChange={e => setStatus(e.target.value)}>
        <option value="active">Hoạt động</option><option value="disabled">Đã khóa</option></select></label>
      {account.id === user.id ? <p className="ad-muted">Đây là tài khoản quản trị bạn đang sử dụng.</p> : <>
        <label>Lý do thay đổi<textarea required minLength={3} maxLength={500} value={reason} onChange={e => setReason(e.target.value)} placeholder="Nhập lý do để lưu vào nhật ký" disabled={busy} /></label>
        <p className="ad-muted">Đổi vai trò hoặc trạng thái sẽ kết thúc các phiên đăng nhập hiện có.</p>
        {error && <p className="ad-error" role="alert">{error}</p>}
        <button className="ad-primary" disabled={busy || (role === account.role && status === account.status)}>{busy ? 'Đang lưu…' : 'Xác nhận thay đổi'}</button>
      </>}
    </form>
  </Modal>
}

function VideoPanel({ video, close, openJobs }) {
  return <Modal title="Chi tiết video" close={close}>
    <video className="ad-video" controls preload="metadata" src={`/api/videos/${encodeURIComponent(video.id)}/stream`} />
    <div className="ad-detail"><strong>{video.filename}</strong><span>Chủ sở hữu: {video.owner_name || video.user_id}</span>
      <span>{video.owner_email || 'Chưa gắn tài khoản'} · Tải lên {date(video.uploaded_at)}</span>
      <span>{video.width || '—'} × {video.height || '—'} · {video.fps ? `${Math.round(video.frame_count / video.fps)} giây` : 'Chưa có thời lượng'} · {video.match_type || 'Tự động'}</span>
      <small>ID: {video.id}</small></div>
    <div className="ad-actions"><button className="ad-primary" onClick={() => openJobs(video.id)}>Xem tác vụ phân tích</button>
      <a href={`/api/videos/${encodeURIComponent(video.id)}/export-match?download=true`}>Tải kết quả JSON</a></div>
  </Modal>
}

function JobPanel({ job, action, close, refresh }) {
  const [reason, setReason] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  async function submit(event) {
    event.preventDefault(); setBusy(true); setError('')
    try { await adminApi.jobAction(job.id, action, reason.trim()); refresh(action === 'cancel' ? 'Đã gửi yêu cầu hủy. Tác vụ đang chạy sẽ dừng tại điểm kiểm tra tiếp theo.' : 'Đã tạo tác vụ phân tích mới.'); close() }
    catch (e) { setError(e.message); setBusy(false) }
  }
  return <Modal title={action === 'cancel' ? 'Yêu cầu hủy tác vụ' : 'Thử lại phân tích'} close={() => { if (!busy) close() }}>
    <p>{job.filename} · {job.kind}</p><p className="ad-muted">{action === 'cancel' ? 'Kết quả hiện có được giữ lại.' : 'Phân tích lại sẽ dùng cấu hình hiện tại và có thể thay đổi kết quả. Pass 1 sẽ chạy lại chuỗi phân tích.'}</p>
    <form onSubmit={submit}><label>Lý do<textarea required minLength={3} maxLength={500} value={reason} disabled={busy} onChange={e => setReason(e.target.value)} /></label>
      {error && <p className="ad-error" role="alert">{error}</p>}<button className={action === 'cancel' ? 'ad-danger' : 'ad-primary'} disabled={busy}>{busy ? 'Đang gửi…' : 'Xác nhận'}</button></form>
  </Modal>
}

function Overview({ revision, navigate }) {
  const state = useData('overview', {}, revision)
  const data = state.data
  return <Notice state={state}>{data && <>
    <div className="ad-stats">
      {[[Object.values(data.users).reduce((a, b) => a + b, 0), 'Tài khoản', 'users'], [data.videos, 'Video đã tải', 'videos'], [(data.jobs.queued || 0) + (data.jobs.running || 0), 'Tác vụ đang chờ / chạy', 'jobs'], [data.jobs.error || 0, 'Tác vụ lỗi trong lịch sử', 'jobs']].map(([number, label, target]) => <button key={label} className="ad-stat" onClick={() => navigate(target)}><span>{label}</span><strong>{number}</strong><small>Xem chi tiết ↗</small></button>)}
    </div>
    <div className="ad-two"><section className="ad-card"><h2>Người dùng nền tảng</h2>{Object.entries(ROLES).map(([role, label]) => <div className="ad-summary-row" key={role}><span>{label}</span><strong>{data.users[role] || 0}</strong></div>)}<div className="ad-summary-row"><span>Tài khoản đã khóa</span><strong>{data.disabled_users}</strong></div></section>
      <section className="ad-card"><h2>Tình trạng phân tích</h2>{Object.entries(STATUS).filter(([s]) => !['active', 'disabled'].includes(s)).map(([status, label]) => <div className="ad-summary-row" key={status}><span>{label}</span><strong>{data.jobs[status] || 0}</strong></div>)}</section></div>
    <section className="ad-callout"><strong>Không gian vận hành PickleIQ</strong><p>Người dùng tự tải video và yêu cầu phân tích. Quản trị viên quản lý tài khoản, theo dõi tác vụ và xử lý các yêu cầu gặp lỗi.</p><button onClick={() => navigate('system')}>Xem trạng thái tích hợp 5 repo →</button></section>
  </>}</Notice>
}

function Collection({ section, user, revision, refresh, filterVideo, setFilterVideo, navigate }) {
  const [page, setPage] = useState(1)
  const [q, setQ] = useState('')
  const [search, setSearch] = useState('')
  const [role, setRole] = useState('')
  const [status, setStatus] = useState('')
  const [owner, setOwner] = useState('')
  const [since, setSince] = useState('')
  const [until, setUntil] = useState('')
  const [selected, setSelected] = useState(null)
  const state = useData(section, { page, page_size: 20, ...(section === 'jobs' ? { status, video_id: filterVideo } : { q: search }), ...(section === 'users' ? { role, status } : {}), ...(section === 'videos' ? { owner, status, ...(since ? { since: new Date(`${since}T00:00:00`).getTime() / 1000 } : {}), ...(until ? { until: new Date(`${until}T23:59:59.999`).getTime() / 1000 } : {}) } : {}) }, revision)
  const system = useData('system', {}, revision)
  const rows = state.data?.items || []
  const filter = setter => e => { setter(e.target.value); setPage(1) }
  return <>
    <div className="ad-toolbar">
      {section !== 'jobs' && <form onSubmit={e => { e.preventDefault(); setSearch(q); setPage(1) }} className="ad-search"><input aria-label="Tìm kiếm" placeholder={section === 'users' ? 'Tìm tên hoặc email…' : section === 'videos' ? 'Tìm tên video…' : 'Tìm thao tác, người thực hiện, lý do…'} value={q} onChange={e => setQ(e.target.value)} maxLength={200} /><button>Tìm kiếm</button></form>}
      {section === 'users' && <><select aria-label="Lọc vai trò" value={role} onChange={filter(setRole)}><option value="">Mọi vai trò</option>{Object.entries(ROLES).map(([r, label]) => <option key={r} value={r}>{label}</option>)}</select><select aria-label="Lọc trạng thái tài khoản" value={status} onChange={filter(setStatus)}><option value="">Mọi trạng thái</option><option value="active">Hoạt động</option><option value="disabled">Đã khóa</option></select></>}
      {section === 'videos' && <><input aria-label="Lọc theo ID chủ sở hữu" placeholder="ID chủ sở hữu" value={owner} maxLength={200} onChange={filter(setOwner)} /><select aria-label="Lọc trạng thái video" value={status} onChange={filter(setStatus)}><option value="">Mọi trạng thái</option><option value="unprocessed">Chưa phân tích</option>{['queued', 'running', 'error', 'done', 'cancelled'].map(s => <option key={s} value={s}>{STATUS[s]}</option>)}</select><label className="ad-date">Từ ngày<input type="date" value={since} max={until || undefined} onChange={filter(setSince)} /></label><label className="ad-date">Đến ngày<input type="date" value={until} min={since || undefined} onChange={filter(setUntil)} /></label></>}
      {section === 'jobs' && <><select aria-label="Lọc trạng thái tác vụ" value={status} onChange={filter(setStatus)}><option value="">Mọi trạng thái</option>{['queued', 'running', 'error', 'done', 'cancelled'].map(s => <option key={s} value={s}>{STATUS[s]}</option>)}</select><input aria-label="Lọc theo ID video" placeholder="ID video" value={filterVideo} maxLength={200} onChange={filter(setFilterVideo)} /></>}
    </div>
    {section === 'jobs' && system.data && !system.data.run_processing && <p className="ad-callout">Máy chủ đồng bộ từ cloud. Điều khiển hủy/chạy lại chỉ khả dụng trên worker xử lý.</p>}
    <section className="ad-card ad-table-card"><Notice state={state}>{rows.length === 0 ? <p className="ad-empty">Không có kết quả phù hợp.</p> : <div className="ad-table-scroll"><table>
      <thead><tr>{(section === 'users' ? ['Tài khoản', 'Vai trò', 'Trạng thái', 'Video', 'Ngày tạo', ''] : section === 'videos' ? ['Video', 'Chủ sở hữu', 'Lần xử lý gần nhất', 'Ngày tải', ''] : section === 'jobs' ? ['Video / Tác vụ', 'Trạng thái', 'Tiến độ', 'Cập nhật', ''] : ['Thời gian', 'Người thực hiện', 'Thao tác', 'Đối tượng', 'Lý do']).map((label, i) => <th key={i}>{label}</th>)}</tr></thead>
      <tbody>{rows.map(row => <tr key={row.id}>
        {section === 'users' && <><td><strong>{row.name}</strong><small>{row.email}</small></td><td>{ROLES[row.role]}</td><td>{badge(row.status)}</td><td>{row.video_count}</td><td>{date(row.created_at)}</td><td><button onClick={() => setSelected({ account: row })}>Chi tiết</button></td></>}
        {section === 'videos' && <><td><strong>{row.filename}</strong><small>{row.match_type || 'Tự động'}</small></td><td>{row.owner_name || row.user_id}<small>{row.owner_email}</small></td><td>{badge(row.status)}</td><td>{date(row.uploaded_at)}</td><td><button onClick={() => setSelected({ video: row })}>Xem video</button></td></>}
        {section === 'jobs' && <><td><strong>{row.filename || 'Video không còn tồn tại'}</strong><small>{row.kind} · {row.id.slice(0, 8)}</small></td><td>{badge(row.status)}</td><td><progress max="1" value={row.status === 'done' ? 1 : row.progress || 0} /><small>{row.status === 'done' ? 100 : Math.round((row.progress || 0) * 100)}%{row.queue_ahead != null ? ` · ${row.queue_ahead} tác vụ phía trước` : ''}</small></td><td>{date(row.updated_at)}</td><td>{system.data?.run_processing && <>
          {['running', 'queued'].includes(row.status) && <button className="ad-danger" onClick={() => setSelected({ job: row, action: 'cancel' })}>Hủy tác vụ</button>}
          {['error', 'cancelled'].includes(row.status) && ['pass1', 'pass2'].includes(row.kind) && <button onClick={() => setSelected({ job: row, action: 'retry' })}>Thử lại</button>}
        </>}</td></>}
        {section === 'audit' && <><td>{date(row.created_at)}</td><td>{row.actor_name || row.actor_id}</td><td>{({ 'account.update': 'Cập nhật tài khoản', 'job.cancel': 'Yêu cầu hủy', 'job.retry': 'Thử lại phân tích' })[row.action] || row.action}</td><td><code>{row.target_id}</code></td><td>{row.reason}</td></>}
      </tr>)}</tbody></table></div>}
      <Pager data={state.data} page={page} setPage={setPage} /></Notice></section>
    {selected?.account && <AccountPanel account={selected.account} user={user} close={() => setSelected(null)} refresh={refresh} />}
    {selected?.video && <VideoPanel video={selected.video} close={() => setSelected(null)} openJobs={id => { setFilterVideo(id); navigate('jobs') }} />}
    {selected?.job && <JobPanel {...selected} close={() => setSelected(null)} refresh={refresh} />}
  </>
}

function System({ revision }) {
  const state = useData('system', {}, revision)
  const data = state.data
  return <Notice state={state}>{data && <><section className="ad-card"><h2>Trạng thái vận hành</h2>
    <div className="ad-summary-row"><span>API</span>{badge('active')}</div><div className="ad-summary-row"><span>Xử lý video tại máy chủ</span><strong>{data.run_processing ? 'Đã bật' : 'Đồng bộ từ cloud'}</strong></div>
    <div className="ad-summary-row"><span>Worker trong tiến trình API</span><strong>{data.worker_alive ? 'Đang hoạt động' : 'Chưa khởi chạy'}</strong></div><div className="ad-summary-row"><span>Lưu trữ media</span><strong>{data.storage === 's3' ? 'Amazon S3' : 'Ổ đĩa cục bộ'}</strong></div>
    <div className="ad-summary-row"><span>Dung lượng trống của ổ đĩa máy chủ</span><strong>{(data.disk_free / 1024 ** 3).toFixed(1)} / {(data.disk_total / 1024 ** 3).toFixed(1)} GB</strong></div></section>
    <section className="ad-card"><h2>Các module của nền tảng hợp nhất</h2>{data.modules.map(module => <div className="ad-summary-row" key={module.name}><span>{module.name}</span><span className={`ad-badge ${module.status === 'available' ? 'ad-active' : ''}`}>{module.status === 'available' ? 'Đã tích hợp' : 'Chưa tích hợp'}</span></div>)}<p className="ad-muted">Các mục học tập và AI mở rộng sẽ được mở khi module tương ứng hoàn tất tích hợp.</p></section></>}</Notice>
}

export default function AdminApp({ user, onLogout, onHome }) {
  const [section, setSection] = useState('overview')
  const [revision, setRevision] = useState(0)
  const [message, setMessage] = useState('')
  const [filterVideo, setFilterVideo] = useState('')
  const refresh = text => { setRevision(value => value + 1); setMessage(text || '') }
  const navigate = next => { setSection(next); setMessage('') }
  useEffect(() => {
    if (section !== 'jobs' && section !== 'overview') return
    const timer = setInterval(() => { if (!document.hidden) setRevision(value => value + 1) }, 15000)
    return () => clearInterval(timer)
  }, [section])
  return <div className="admin-root"><aside className="ad-sidebar"><a className="ad-brand" href="/" onClick={e => { e.preventDefault(); onHome() }}><b>PI</b><span>PickleIQ<small>QUẢN TRỊ NỀN TẢNG</small></span></a>
    <div className="ad-nav-label">KHÔNG GIAN QUẢN TRỊ</div><nav aria-label="Điều hướng quản trị">{NAV.map(([id, label, icon]) => <button key={id} className={section === id ? 'selected' : ''} aria-current={section === id ? 'page' : undefined} onClick={() => { setFilterVideo(''); navigate(id) }}><span aria-hidden="true">{icon}</span>{label}</button>)}</nav>
    <div className="ad-sidebar-bottom"><p>PickleIQ Studio</p><button onClick={onHome}>← Về ứng dụng</button></div></aside>
    <div className="ad-body"><header className="ad-topbar"><span>Không gian quản trị <b>/ {NAV.find(([id]) => id === section)[1]}</b></span><div className="ad-account"><span className="ad-avatar">{user.name.slice(0, 1).toUpperCase()}</span><span>{user.name}<small>Quản trị viên</small></span><button onClick={onLogout}>Đăng xuất</button></div></header>
      <main><div className="ad-heading"><div><p className="ad-eyebrow">PICKLEIQ · ADMIN</p><h1>{NAV.find(([id]) => id === section)[1]}</h1><p className="ad-muted">{({ overview: 'Theo dõi người dùng, video và hoạt động phân tích.', users: 'Quản lý quyền truy cập và trạng thái tài khoản.', videos: 'Tra cứu video và kết quả theo chủ sở hữu.', jobs: 'Theo dõi tiến độ và xử lý tác vụ gặp sự cố.', audit: 'Lịch sử các thay đổi từ khu vực quản trị.', system: 'Trạng thái máy chủ và các module tích hợp.' })[section]}</p></div><button onClick={() => refresh()}>↻ Làm mới</button></div>
        {message && <p className="ad-success" role="status">{message}</p>}
        {section === 'overview' ? <Overview revision={revision} navigate={navigate} /> : section === 'system' ? <System revision={revision} /> : <Collection key={section} section={section} user={user} revision={revision} refresh={refresh} filterVideo={filterVideo} setFilterVideo={setFilterVideo} navigate={navigate} />}
      </main></div></div>
}
