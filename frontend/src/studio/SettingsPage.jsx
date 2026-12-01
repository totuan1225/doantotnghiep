import React, { useEffect, useMemo, useState } from 'react'
import { api } from '../api.js'

const URL_PRESETS = [
  {
    id: 'pgsgrove',
    label: 'PGSGrove (Khuyên dùng)',
    baseUrl: 'https://api.pgsgrove.com/v1',
    defaultModel: 'deepseek-v4.1-flash',
    provider: 'openai',
  },
  {
    id: 'openai',
    label: 'OpenAI Official',
    baseUrl: 'https://api.openai.com/v1',
    defaultModel: 'gpt-4o-mini',
    provider: 'openai',
  },
  {
    id: 'ollama',
    label: 'Ollama Local',
    baseUrl: 'http://localhost:11434/v1',
    defaultModel: 'llama3.1',
    provider: 'openai',
  },
]

const FALLBACK_MODELS = [
  'deepseek-v4.1-flash',
  'deepseek-v4.1-flash-1017',
  'mimo-v2.6-flash',
  'deepseek-v4-flash-0731',
  'glm-5.3-flash',
]

function parseEnvBlock(raw) {
  const out = {}
  for (const line of String(raw || '').split(/\r?\n/)) {
    const trimmed = line.trim()
    if (!trimmed || trimmed.startsWith('#')) continue
    const eqIdx = trimmed.indexOf('=')
    if (eqIdx <= 0) continue
    const key = trimmed.slice(0, eqIdx).trim().toUpperCase()
    let val = trimmed.slice(eqIdx + 1).trim()
    if ((val.startsWith('"') && val.endsWith('"')) || (val.startsWith("'") && val.endsWith("'"))) {
      val = val.slice(1, -1)
    }
    out[key] = val
  }
  return out
}

export default function SettingsPage({ llmSettings, onSettingsUpdated, onBack }) {
  const [provider, setProvider] = useState(llmSettings?.provider || 'auto')
  const [baseUrl, setBaseUrl] = useState(llmSettings?.base_url || 'https://api.pgsgrove.com/v1')
  const [apiKeyInput, setApiKeyInput] = useState('')
  const [showKey, setShowKey] = useState(false)
  const [model, setModel] = useState(llmSettings?.model || 'deepseek-v4.1-flash')
  const [coachingModel, setCoachingModel] = useState(
    llmSettings?.coaching_model && llmSettings.coaching_model !== llmSettings?.model
      ? llmSettings.coaching_model
      : '',
  )
  const [reportModel, setReportModel] = useState(
    llmSettings?.report_model && llmSettings.report_model !== llmSettings?.model
      ? llmSettings.report_model
      : '',
  )
  const [visionEnabled, setVisionEnabled] = useState(Boolean(llmSettings?.vision_enabled))
  const [language, setLanguage] = useState(llmSettings?.language || 'vi')
  const [modelPool, setModelPool] = useState(
    Array.isArray(llmSettings?.allowed_models) && llmSettings.allowed_models.length
      ? llmSettings.allowed_models
      : FALLBACK_MODELS,
  )

  const [envPaste, setEnvPaste] = useState('')
  const [pasteHint, setPasteHint] = useState('')

  const [saving, setSaving] = useState(false)
  const [testing, setTesting] = useState(false)
  const [discovering, setDiscovering] = useState(false)
  const [removingKey, setRemovingKey] = useState(false)

  const [saveMessage, setSaveMessage] = useState('')
  const [errorMessage, setErrorMessage] = useState('')
  const [testResult, setTestResult] = useState(null)

  useEffect(() => {
    if (!llmSettings) return
    setProvider(llmSettings.provider || 'auto')
    setBaseUrl(llmSettings.base_url || 'https://api.pgsgrove.com/v1')
    setModel(llmSettings.model || 'deepseek-v4.1-flash')
    setCoachingModel(
      llmSettings.coaching_model && llmSettings.coaching_model !== llmSettings.model
        ? llmSettings.coaching_model
        : '',
    )
    setReportModel(
      llmSettings.report_model && llmSettings.report_model !== llmSettings.model
        ? llmSettings.report_model
        : '',
    )
    setVisionEnabled(Boolean(llmSettings.vision_enabled))
    setLanguage(llmSettings.language || 'vi')
    if (Array.isArray(llmSettings.allowed_models) && llmSettings.allowed_models.length) {
      setModelPool(llmSettings.allowed_models)
    }
  }, [llmSettings])

  const allModels = useMemo(() => {
    const merged = []
    for (const item of [...FALLBACK_MODELS, ...modelPool, model]) {
      const m = String(item || '').trim()
      if (m && !merged.includes(m)) merged.push(m)
    }
    return merged
  }, [modelPool, model])

  const applyEnvSnippet = () => {
    setPasteHint('')
    const parsed = parseEnvBlock(envPaste)
    const keys = Object.keys(parsed)
    if (keys.length === 0) {
      setPasteHint('Chưa tìm thấy dòng cấu hình dạng KEY=VALUE nào trong ô dán.')
      return
    }
    if (parsed.OPENAI_BASE_URL) setBaseUrl(parsed.OPENAI_BASE_URL)
    if (parsed.OPENAI_MODEL) setModel(parsed.OPENAI_MODEL)
    if (parsed.LLM_PROVIDER) setProvider(parsed.LLM_PROVIDER.toLowerCase())
    if (parsed.COACHING_LANGUAGE) setLanguage(parsed.COACHING_LANGUAGE.toLowerCase())
    if (parsed.OPENAI_VISION_ENABLED) {
      setVisionEnabled(['1', 'true', 'yes', 'on'].includes(parsed.OPENAI_VISION_ENABLED.toLowerCase()))
    }
    if (parsed.OPENAI_MODELS) {
      const extras = parsed.OPENAI_MODELS.split(',').map((s) => s.trim()).filter(Boolean)
      if (extras.length) setModelPool((prev) => Array.from(new Set([...extras, ...prev])))
    }
    if (parsed.OPENAI_API_KEY) {
      setApiKeyInput(parsed.OPENAI_API_KEY)
      if (parsed.OPENAI_API_KEY === 'pgsk_YOUR_KEY') {
        setPasteHint('Đã điền URL & Model vào form — nhớ thay pgsk_YOUR_KEY bằng khóa thật của bạn.')
      } else {
        setPasteHint('Đã tách và điền cấu hình từ snippet `.env` vào form. Nhấn Lưu cấu hình để áp dụng.')
      }
    } else {
      setPasteHint('Đã áp dụng URL / Model vào form.')
    }
  }

  const handleSave = async (e) => {
    e?.preventDefault?.()
    setSaving(true)
    setErrorMessage('')
    setSaveMessage('')
    try {
      const payload = {
        provider,
        base_url: baseUrl.trim(),
        model: model.trim(),
        coaching_model: coachingModel.trim(),
        report_model: reportModel.trim(),
        vision_enabled: visionEnabled,
        language,
        allowed_models: allModels,
      }
      if (apiKeyInput.trim()) {
        payload.api_key = apiKeyInput.trim()
      }
      const saved = await api.updateLlmSettings(payload)
      onSettingsUpdated?.(saved)
      setApiKeyInput('')
      setSaveMessage('Đã lưu cấu hình AI thành công vào hệ thống.')
    } catch (err) {
      setErrorMessage(err?.message || 'Không thể lưu cấu hình AI.')
    } finally {
      setSaving(false)
    }
  }

  const handleTest = async () => {
    setTesting(true)
    setErrorMessage('')
    setSaveMessage('')
    setTestResult(null)
    try {
      const res = await api.testLlmSettings({
        provider,
        base_url: baseUrl.trim(),
        api_key: apiKeyInput.trim() || undefined,
        model: model.trim(),
      })
      setTestResult(res)
    } catch (err) {
      setErrorMessage(err?.message || 'Kiểm tra kết nối AI thất bại.')
    } finally {
      setTesting(false)
    }
  }

  const handleDiscoverModels = async () => {
    setDiscovering(true)
    setErrorMessage('')
    try {
      const res = await api.discoverLlmModels({
        base_url: baseUrl.trim(),
        api_key: apiKeyInput.trim() || undefined,
      })
      if (Array.isArray(res?.models) && res.models.length > 0) {
        setModelPool(res.models)
        setSaveMessage(`Đã tải ${res.models.length} model khả dụng từ ${res.base_url}.`)
      }
    } catch (err) {
      setErrorMessage(err?.message || 'Không tải được danh sách model từ endpoint.')
    } finally {
      setDiscovering(false)
    }
  }

  const handleClearDbKey = async () => {
    setRemovingKey(true)
    setErrorMessage('')
    setSaveMessage('')
    try {
      const saved = await api.deleteLlmApiKey()
      onSettingsUpdated?.(saved)
      setApiKeyInput('')
      setSaveMessage('Đã xóa API Key lưu trong Cài đặt.')
    } catch (err) {
      setErrorMessage(err?.message || 'Không thể xóa API Key.')
    } finally {
      setRemovingKey(false)
    }
  }

  const isConfigured = Boolean(llmSettings?.has_api_key || llmSettings?.has_anthropic_key)

  return (
    <div style={{ display: 'flex', flexDirection: 'column', gap: 18 }}>
      {/* HEADER STATUS CARD */}
      <section className="studio-card">
        <div className="studio-section-head" style={{ marginBottom: 0 }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: 12 }}>
            <div style={{ width: 42, height: 42, borderRadius: 12, background: 'rgba(204,255,128,0.14)', color: 'var(--st-primary)', display: 'grid', placeItems: 'center' }}>
              <span className="material-symbols-outlined">tune</span>
            </div>
            <div>
              <h1 className="studio-headline" style={{ margin: 0, fontSize: 22, fontWeight: 800 }}>
                Cài đặt Kết nối AI (Chuẩn OpenAI)
              </h1>
              <p className="studio-section-desc">
                Cấu hình Endpoint URL, API Key và Model AI dùng cho nhận xét HLV, báo cáo kỹ thuật và trợ lý phân tích.
              </p>
            </div>
          </div>

          <div style={{ display: 'flex', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <span className={`studio-chip ${isConfigured ? 'is-primary' : 'is-orange'}`}>
              {llmSettings?.effective_provider === 'openai'
                ? `OPENAI · ${llmSettings.model}`
                : llmSettings?.effective_provider === 'anthropic'
                  ? 'ANTHROPIC (.env)'
                  : 'CHƯA CÓ API KEY'}
            </span>
            {llmSettings?.has_api_key && (
              <span className="studio-chip is-cyan studio-mono">
                Key: {llmSettings.api_key_masked} ({llmSettings.api_key_source === 'db' ? 'DB' : '.env'})
              </span>
            )}
            {onBack && (
              <button type="button" className="studio-btn-secondary" onClick={onBack}>
                <span className="material-symbols-outlined" style={{ fontSize: 16 }}>arrow_back</span>
                Quay lại
              </button>
            )}
          </div>
        </div>
      </section>

      {errorMessage && (
        <div className="studio-callout is-error">
          <span className="material-symbols-outlined" style={{ fontSize: 18 }}>error</span>
          <span>{errorMessage}</span>
        </div>
      )}

      {saveMessage && (
        <div className="studio-callout is-success">
          <span className="material-symbols-outlined" style={{ fontSize: 18 }}>check_circle</span>
          <span>{saveMessage}</span>
        </div>
      )}

      {testResult?.ok && (
        <div className="studio-callout is-success">
          <span className="material-symbols-outlined" style={{ fontSize: 18 }}>bolt</span>
          <div>
            <strong>Kết nối thành công ({testResult.latency_ms} ms)</strong> — Provider: <code>{testResult.provider}</code> · Model: <code>{testResult.model}</code>
            {testResult.reply_preview && (
              <div style={{ fontSize: 12, marginTop: 2, color: 'var(--st-text-dim)' }}>
                Phản hồi mẫu: “{testResult.reply_preview}”
              </div>
            )}
          </div>
        </div>
      )}

      <div className="studio-settings-grid">
        {/* LEFT COLUMN: MAIN FORM */}
        <form className="studio-card studio-col-7" onSubmit={handleSave} style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 10, flexWrap: 'wrap' }}>
            <h2 className="studio-section-title" style={{ margin: 0 }}>Thông số Endpoint &amp; Xác thực</h2>
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap' }}>
              {URL_PRESETS.map((preset) => (
                <button
                  key={preset.id}
                  type="button"
                  className="studio-pill-btn"
                  onClick={() => {
                    setBaseUrl(preset.baseUrl)
                    setModel(preset.defaultModel)
                    setProvider(preset.provider)
                  }}
                >
                  {preset.label}
                </button>
              ))}
            </div>
          </div>

          <div className="studio-form-row-2">
            <label className="studio-field">
              <span className="studio-field-label">Chế độ Provider</span>
              <select
                className="studio-select"
                value={provider}
                onChange={(e) => setProvider(e.target.value)}
              >
                <option value="auto">Tự động (Ưu tiên OpenAI-compatible)</option>
                <option value="openai">OpenAI-Compatible (/v1/chat/completions)</option>
                <option value="anthropic">Anthropic Claude (theo .env)</option>
              </select>
            </label>

            <label className="studio-field">
              <span className="studio-field-label">Ngôn ngữ nhận xét AI</span>
              <select
                className="studio-select"
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
              >
                <option value="vi">Tiếng Việt (HLV Pickleball)</option>
                <option value="en">English</option>
              </select>
            </label>
          </div>

          <label className="studio-field">
            <span className="studio-field-label">OpenAI Base URL (`OPENAI_BASE_URL`)</span>
            <input
              type="url"
              required
              className="studio-input studio-mono"
              value={baseUrl}
              onChange={(e) => setBaseUrl(e.target.value)}
              placeholder="https://api.pgsgrove.com/v1"
            />
            <span className="studio-field-hint">
              Hệ thống tự chuẩn hóa dấu `/` cuối và gọi theo chuẩn `/chat/completions`.
            </span>
          </label>

          <div className="studio-field">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8 }}>
              <span className="studio-field-label">API Key (`OPENAI_API_KEY`)</span>
              {llmSettings?.api_key_source === 'db' && llmSettings?.has_api_key && (
                <button
                  type="button"
                  className="studio-btn-danger"
                  style={{ padding: '3px 8px', fontSize: 11 }}
                  disabled={removingKey}
                  onClick={handleClearDbKey}
                >
                  {removingKey ? 'Đang xóa...' : 'Xóa key trong DB'}
                </button>
              )}
            </div>
            <div style={{ display: 'flex', gap: 8 }}>
              <input
                type={showKey ? 'text' : 'password'}
                className="studio-input studio-mono"
                style={{ flex: 1 }}
                value={apiKeyInput}
                onChange={(e) => setApiKeyInput(e.target.value)}
                autoComplete="off"
                placeholder={
                  llmSettings?.has_api_key
                    ? `Đang dùng: ${llmSettings.api_key_masked} (để trống để giữ nguyên)`
                    : 'Dán khóa pgsk_... hoặc sk-...'
                }
              />
              <button
                type="button"
                className="studio-btn-secondary"
                onClick={() => setShowKey((prev) => !prev)}
                title={showKey ? 'Ẩn API Key' : 'Hiện API Key'}
              >
                <span className="material-symbols-outlined" style={{ fontSize: 18 }}>
                  {showKey ? 'visibility_off' : 'visibility'}
                </span>
              </button>
            </div>
            <span className="studio-field-hint">
              Khóa được lưu tại backend SQLite và không bao giờ trả nguyên văn về trình duyệt.
            </span>
          </div>

          <div className="studio-field">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 8, flexWrap: 'wrap' }}>
              <span className="studio-field-label">Model AI mặc định (`OPENAI_MODEL`)</span>
              <button
                type="button"
                className="studio-btn-secondary"
                style={{ padding: '4px 10px', fontSize: 11.5 }}
                disabled={discovering}
                onClick={handleDiscoverModels}
              >
                <span className="material-symbols-outlined" style={{ fontSize: 15 }}>sync</span>
                {discovering ? 'Đang tải...' : 'Tải model từ /models'}
              </button>
            </div>
            <input
              type="text"
              required
              className="studio-input studio-mono"
              value={model}
              onChange={(e) => setModel(e.target.value)}
              placeholder="deepseek-v4.1-flash"
            />
            <div style={{ display: 'flex', gap: 6, flexWrap: 'wrap', marginTop: 6 }}>
              {allModels.map((m) => (
                <button
                  key={m}
                  type="button"
                  className={`studio-pill-btn studio-mono${model === m ? ' is-selected' : ''}`}
                  onClick={() => setModel(m)}
                >
                  {m}
                </button>
              ))}
            </div>
          </div>

          <div className="studio-subcard" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <div style={{ fontSize: 12, fontWeight: 700, color: 'var(--st-text-dim)' }}>Tùy chọn nâng cao</div>
            <div className="studio-form-row-2">
              <label className="studio-field">
                <span className="studio-field-label">Model riêng Coaching (tuỳ chọn)</span>
                <input
                  type="text"
                  className="studio-input studio-mono"
                  value={coachingModel}
                  onChange={(e) => setCoachingModel(e.target.value)}
                  placeholder={`Mặc định: ${model}`}
                />
              </label>
              <label className="studio-field">
                <span className="studio-field-label">Model riêng Report Pass 1/2 (tuỳ chọn)</span>
                <input
                  type="text"
                  className="studio-input studio-mono"
                  value={reportModel}
                  onChange={(e) => setReportModel(e.target.value)}
                  placeholder={`Mặc định: ${model}`}
                />
              </label>
            </div>
            <label style={{ display: 'flex', alignItems: 'center', gap: 8, fontSize: 12.5, cursor: 'pointer', color: 'var(--st-text-dim)' }}>
              <input
                type="checkbox"
                checked={visionEnabled}
                onChange={(e) => setVisionEnabled(e.target.checked)}
              />
              Gửi kèm ảnh cắt khung hình (chỉ bật nếu model hỗ trợ Vision; các model `-flash` văn bản nên giữ tắt)
            </label>
          </div>

          <div style={{ display: 'flex', gap: 10, justifyContent: 'flex-end', flexWrap: 'wrap', marginTop: 4 }}>
            <button type="button" className="studio-btn-secondary is-accent-cyan" disabled={testing || saving} onClick={handleTest}>
              <span className="material-symbols-outlined" style={{ fontSize: 17 }}>network_check</span>
              {testing ? 'Đang kiểm tra...' : 'Kiểm tra kết nối'}
            </button>
            <button type="submit" className="studio-btn-primary" disabled={saving || testing}>
              <span className="material-symbols-outlined" style={{ fontSize: 17 }}>save</span>
              {saving ? 'Đang lưu...' : 'Lưu cấu hình'}
            </button>
          </div>
        </form>

        {/* RIGHT COLUMN: ONE-PASTE SNIPPET + QUICK GUIDE */}
        <div className="studio-col-5" style={{ display: 'flex', flexDirection: 'column', gap: 16 }}>
          <div className="studio-card" style={{ display: 'flex', flexDirection: 'column', gap: 12 }}>
            <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
              <span className="material-symbols-outlined" style={{ color: 'var(--st-secondary)' }}>content_paste_go</span>
              <h2 className="studio-section-title" style={{ margin: 0 }}>Dán nhanh từ `.env` (1 lần dán)</h2>
            </div>
            <p className="studio-section-desc" style={{ margin: 0 }}>
              Dán thẳng đoạn cấu hình từ PGSGrove (`Set up a tool in one paste`) để tự điền Base URL, API Key và Model.
            </p>
            <textarea
              className="studio-textarea studio-mono"
              rows={5}
              value={envPaste}
              onChange={(e) => setEnvPaste(e.target.value)}
              placeholder={'OPENAI_BASE_URL=https://api.pgsgrove.com/v1\nOPENAI_API_KEY=pgsk_...\nOPENAI_MODEL=deepseek-v4.1-flash'}
            />
            {pasteHint && (
              <div style={{ fontSize: 12, color: 'var(--st-secondary)' }}>{pasteHint}</div>
            )}
            <div style={{ display: 'flex', justifyContent: 'flex-end', gap: 8 }}>
              <button type="button" className="studio-btn-secondary" onClick={applyEnvSnippet}>
                Áp dụng vào form
              </button>
            </div>
          </div>

          <div className="studio-card" style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
            <h3 className="studio-section-title" style={{ margin: 0, fontSize: 15 }}>Sau khi lưu cấu hình AI</h3>
            <ol style={{ margin: 0, paddingLeft: 18, fontSize: 12.5, color: 'var(--st-text-dim)', lineHeight: 1.65 }}>
              <li>Nhấn <strong>Kiểm tra kết nối</strong> để xác nhận gateway phản hồi tốt và kiểm tra độ trễ (ms).</li>
              <li>Nhấn <strong>Lưu cấu hình</strong> để ghi bền vững vào SQLite backend.</li>
              <li>Mở lại tab <strong>Động học &amp; Video AI</strong> hoặc <strong>Tổng quan</strong> rồi bấm nút <strong>“Tạo lại nhận xét AI”</strong> để thay thế toàn bộ nhận xét mẫu cũ trong video bằng phân tích mới từ AI.</li>
            </ol>
          </div>
        </div>
      </div>
    </div>
  )
}
