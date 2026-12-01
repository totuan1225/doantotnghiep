# X.15 — Tích hợp AI chuẩn OpenAI và Trang Cài đặt Cấu hình (URL, API Key, Model)

Nguồn yêu cầu:
- Người dùng yêu cầu tích hợp chức năng nhận xét AI chuẩn OpenAI (khởi đầu với endpoint `https://api.pgsgrove.com/v1`, các model `deepseek-v4.1-flash`, `deepseek-v4.1-flash-1017`, `mimo-v2.6-flash`, `deepseek-v4-flash-0731`, `glm-5.3-flash`) để thay thế các nhận xét tĩnh hiện tại trong khối **Mốc Nhận Xét & Ghi Chú HLV**.
- Xây dựng thêm **Trang Cài đặt AI (`Settings`)** ngay trong giao diện PickleIQ Studio để người dùng tự cấu hình **Base URL**, **API Key** và **Model** mà không phải chỉnh tay file `.env`.

---

## Phân tích

### 1. Hiện trạng mã nguồn & Nguyên nhân lỗi văn mẫu tĩnh

- **Cấu hình LLM hiện tại ([config.py](../../backend/app/config.py))**:
  - Chỉ đọc `ANTHROPIC_API_KEY`, `ANTHROPIC_MODEL`, `ANTHROPIC_REPORT_MODEL`, `ANTHROPIC_COACHING_MODEL` từ `.env` và `secrets_bootstrap.py`. Chưa có biến cấu hình nào cho OpenAI-compatible (`OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `LLM_PROVIDER`).
  - Trong `backend/.venv` hiện có `httpx==0.28.1` và `anthropic==2.10.0`, chưa cài thư viện `openai` (và chưa cài `pytest`).
- **Ba điểm gọi LLM đang phụ thuộc cứng vào SDK Anthropic**:
  1. [coaching.py](../../backend/app/rallyanalysis/coaching.py) (`generate_llm_tips`, `generate_coaching_report`): dùng `anthropic.Anthropic.messages.stream` với `thinking={"type": "adaptive"}`, `output_config={"format": {"type": "json_schema", "schema": TIPS_SCHEMA}}` và truyền kèm ảnh crop `frames_by_contact`. Khi thiếu hoặc sai key Anthropic, hàm trả `({}, [])` rồi `build_report` gọi `_generate_fallback_tips` / `_generate_fallback_general` và lưu văn mẫu tĩnh lặp lại vào bảng SQLite `coaching_reports`.
  2. [reporter.py](../../backend/app/analysis/reporter.py) (`generate_report`): dùng `anthropic.Anthropic` sinh báo cáo markdown cho luồng đối chiếu Pass 1/Pass 2 ở `/testing`.
  3. [chat.py](../../backend/app/api/chat.py) (`POST /api/chat`): dùng `anthropic.Anthropic` kèm agentic tool-use loop (`TOOLS`).
- **Xung đột kiểm thử có sẵn cần xử lý cùng lượt**:
  - Chạy trực tiếp `.\.venv\Scripts\python.exe -m app.rallyanalysis.tests.test_coaching` cho thấy `test_build_report_degrades_gracefully_when_llm_fn_returns_empty` hiện `FAIL` do `build_report` tự chèn `_generate_fallback_tips` ngay cả khi `llm_fn` giả lập trả `{}`.
  - Ngoài ra các unit test trong `test_coaching.py` pin chặt nội dung chuỗi tiếng Anh của `SYSTEM` / `system_prompt()` và monkeypatch `ANTHROPIC_API_KEY`; mọi thay đổi chỉ thị ngôn ngữ tiếng Việt và provider mới phải giữ nguyên `SYSTEM` gốc để không phá các assertion này.
- **Dữ liệu cache cũ trên SQLite**:
  - Bảng `coaching_reports` đang lưu các bản ghi tạo từ fallback tĩnh trước đó; ngay cả khi backend đã có API Key đúng, giao diện vẫn hiện nhận xét cũ cho tới khi có thao tác **"Tạo lại nhận xét AI"** (`POST /api/rally-analysis/{video_id}/coaching-report`).

### 2. Đầu vào, Đầu ra & Ràng buộc tương thích OpenAI-Compatible

- **Endpoint mục tiêu mặc định**: `https://api.pgsgrove.com/v1` (chuẩn OpenAI Chat Completions `POST /chat/completions` và liệt kê model `GET /models`).
- **Các Model IDs cần hỗ trợ sẵn**:
  - Mặc định đề xuất: `deepseek-v4.1-flash`
  - Danh sách gợi ý sẵn: `deepseek-v4.1-flash`, `deepseek-v4.1-flash-1017`, `mimo-v2.6-flash`, `deepseek-v4-flash-0731`, `glm-5.3-flash`, cộng thêm quyền nhập tay Model ID bất kỳ hoặc nạp từ `/models`.
- **Rủi ro kỹ thuật từ các gateway OpenAI-compatible**:
  1. *Không hỗ trợ `image_url` trên model text-only* (`deepseek-v4.1-flash`, `glm-5.3-flash`, ...): nếu gửi khung hình JPEG như nhánh Anthropic rất dễ nhận HTTP 400. Cần đặt `vision_enabled=False` làm mặc định và có **tự động retry bỏ ảnh (text-only JSON telemetry)** nếu bật vision mà provider từ chối multimodal.
  2. *Khác biệt `response_format` / markdown / reasoning tags*: một số model trả `<think>...</think>` hoặc bọc ```` ```json ... ``` ```` hoặc từ chối `response_format={"type": "json_schema"}`. Chuẩn hóa dùng `response_format={"type": "json_object"}` (tự retry không `response_format` khi gặp 400) kết hợp bộ trích JSON an toàn.
  3. *Chuẩn hóa URL đầu vào trên trang Settings*: người dùng có thể dán `https://api.pgsgrove.com/v1`, `https://api.pgsgrove.com/v1/` hoặc `https://api.pgsgrove.com/v1/chat/completions`. Backend cần chuẩn hóa cắt hậu tố `/chat/completions` và dấu `/` cuối để `openai.OpenAI(base_url=...)` luôn gọi đúng đường dẫn.
  4. *Bảo mật API Key*: mọi call AI & Test Connection thực hiện hoàn toàn từ backend FastAPI; endpoint đọc cấu hình **chỉ trả key dạng che (`pgsk_••••xxxx`)**, không bao giờ trả raw key về trình duyệt và không ghi key thật vào Git.

---

## Kiến trúc & Kế hoạch triển khai

### 1. Thiết kế lưu trữ cấu hình (SQLite `llm_settings` + `.env`)

- **Bảng mới trong [db.py](../../backend/app/db.py)** (khởi tạo idempotent trong `SCHEMA` / `init_db()`):
  - Tên bảng: `llm_settings` (dùng single-row config với `id INTEGER PRIMARY KEY CHECK (id = 1)`).
  - Các cột:
    - `provider TEXT` (`'auto' | 'openai' | 'anthropic'`, mặc định `'auto'`)
    - `base_url TEXT` (mặc định `https://api.pgsgrove.com/v1`)
    - `api_key TEXT` (lưu cục bộ khi người dùng nhập qua UI Settings; cho phép NULL để rơi về `.env`)
    - `model TEXT` (mặc định `'deepseek-v4.1-flash'`)
    - `coaching_model TEXT` (NULL = dùng theo `model`)
    - `report_model TEXT` (NULL = dùng theo `model`)
    - `vision_enabled INTEGER DEFAULT 0`
    - `language TEXT DEFAULT 'vi'`
    - `allowed_models_json TEXT` (JSON list các model gợi ý)
    - `updated_at REAL`
- **Thứ tự ưu tiên nạp cấu hình runtime (`resolve_llm_config()`)**:
  1. Giá trị khác rỗng đang lưu trong SQLite `llm_settings` (`api_key_source = 'db'`).
  2. Biến môi trường trong `.env` (`OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `ANTHROPIC_API_KEY`...).
  3. Giá trị mặc định an toàn (`https://api.pgsgrove.com/v1`, `deepseek-v4.1-flash`, `vi`).
- **Quy tắc ghi cập nhật API Key**:
  - Khi người dùng bấm **Lưu** trên trang Cài đặt mà bỏ trống ô API Key, giữ nguyên `api_key` hiện tại trong DB (chỉ xóa khi gọi API xóa key hoặc bấm *"Xóa API Key"*).

### 2. Lớp gọi AI chuẩn OpenAI dùng chung ([llm_client.py](../../backend/app/llm_client.py))

1. **Thư viện**: thêm `openai>=1.50.0` vào [requirements.txt](../../backend/requirements.txt) và cài vào `PickleIQ/backend/.venv`.
2. **Hàm lõi trong `llm_client.py`**:
   - `normalize_base_url(url: str) -> str`: kiểm tra scheme `http`/`https`, bỏ khoảng trắng, bỏ `/` thừa và bỏ `/chat/completions` nếu bị dán dư.
   - `mask_api_key(key: str) -> str`: che toàn bộ phần giữa (vd `pgsk_••••1234`), tuyệt đối không log raw key.
   - `get_effective_llm_config() -> dict`: tổng hợp DB + env (`config.py`).
   - `extract_json_payload(text: str) -> dict | None`: bóc `<think>...</think>`, tìm khối ```` ```json ```` hoặc cặp `{...}` cân bằng ngoài cùng trước khi `json.loads`.
   - `chat_completions_json(...)`: gọi `OpenAI(api_key=..., base_url=..., timeout=60.0).chat.completions.create(...)`:
     - Thử `response_format={"type": "json_object"}` → nếu `BadRequestError` liên quan `response_format`, tự động retry không gửi `response_format`.
     - Nếu có block ảnh mà gặp lỗi 400 unsupported image/vision → tự động retry với payload text-only thuần dữ liệu thống kê & contact.
     - Trả về tuple `(parsed_dict, metadata)` gồm `provider`, `model`, `latency_ms`, `used_vision`.
   - `chat_completions_with_tools(...)`: chuyển đổi Anthropic `TOOLS` schema sang OpenAI `[{"type": "function", "function": ...}]` và xử lý vòng lặp `tool_calls` cho `/api/chat`.
   - `test_openai_connection(cfg_override)` và `discover_openai_models(cfg_override)`:
     - Test gọi 1 completion siêu nhẹ (`max_tokens=16`, prompt `"Reply with OK"`), đo `latency_ms`, phân loại lỗi rõ ràng (`401` sai key, `404` sai Base URL/model, `429` vượt hạn mức, `Timeout`/`ConnectionError`).
     - Discover gọi `client.models.list()` (hoặc `GET {base_url}/models`) trả về danh sách model ID có sẵn nếu endpoint hỗ trợ.

### 3. Nối các chức năng AI Backend & API mới

1. **Cập nhật [config.py](../../backend/app/config.py) & [.env.example](../../.env.example)**:
   - Thêm các biến: `LLM_PROVIDER`, `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL`, `OPENAI_COACHING_MODEL`, `OPENAI_REPORT_MODEL`, `OPENAI_MODELS`, `OPENAI_VISION_ENABLED`, `COACHING_LANGUAGE`.
2. **Tạo router Settings mới ([settings.py](../../backend/app/api/settings.py)) và gắn vào [main.py](../../backend/app/main.py)** dưới prefix `/api`:
   - `GET /api/llm/settings`: trả `provider`, `base_url`, `model`, `coaching_model`, `report_model`, `vision_enabled`, `language`, `allowed_models`, `has_api_key`, `api_key_masked`, `api_key_source`.
   - `PUT /api/llm/settings`: validate URL/model/provider, lưu SQLite `llm_settings`, trả cấu hình đã che key.
   - `DELETE /api/llm/settings/key`: xóa API Key đã lưu trong DB (quay về fallback `.env` nếu có hoặc rỗng).
   - `POST /api/llm/settings/test`: kiểm tra kết nối trực tiếp bằng payload tạm từ form (hoặc key đang lưu nếu form để trống ô key).
   - `POST /api/llm/models/discover`: lấy danh sách model từ `{base_url}/models` hợp nhất với 5 model mặc định.
3. **Cập nhật Coaching Engine ([coaching.py](../../backend/app/rallyanalysis/coaching.py) & [rally_analysis.py](../../backend/app/api/rally_analysis.py))**:
   - Cho `generate_llm_tips(..., model=None, provider=None, language=None)` đọc cấu hình từ `get_effective_llm_config()`.
   - Với nhánh OpenAI-compatible: giữ nguyên dữ liệu đã lọc an toàn (`shots`, `player_tendencies`, `session_context`, `general_context`, `feedback_history`), gắn mô tả JSON schema + chỉ thị tiếng Việt (khi `language == "vi"`) vào system message gửi đi, **không sửa** các hằng số `SYSTEM` / `system_prompt()` để bảo toàn unit test.
   - Khôi phục đúng hành vi `build_report`: khi `llm_fn` giả lập trả `{}` trong unit test, trả `tips=[]` đúng theo test `test_build_report_degrades_gracefully_when_llm_fn_returns_empty`. Ở tầng API `POST /api/rally-analysis/{video_id}/coaching-report` (nhận thêm `focus` và `model` tùy chọn), trả rõ trạng thái `source` (`"openai" | "anthropic" | "fallback"`) và `model` đã dùng; nếu người dùng bấm tạo lại chủ động mà chưa cấu hình key hợp lệ hoặc endpoint lỗi thì trả lỗi 400/502 rõ ràng kèm thông điệp hướng dẫn mở trang **Cài đặt AI** (không âm thầm ghi đè report lỗi bằng văn mẫu tĩnh).
4. **Đồng bộ [reporter.py](../../backend/app/analysis/reporter.py) & [chat.py](../../backend/app/api/chat.py)**:
   - Cho phép chạy qua `llm_client` khi provider giải ra là `openai`, giữ nguyên nhánh `anthropic` cũ khi dùng key Anthropic.

### 4. Trang Cài đặt AI & Nút tái tạo nhận xét trên Frontend (`PickleIQ Studio`)

1. **API client ([api.js](../../frontend/src/api.js))**:
   - Thêm `getLlmSettings()`, `updateLlmSettings(body)`, `deleteLlmApiKey()`, `testLlmConnection(body)`, `discoverLlmModels(body)`.
   - Cập nhật `generateCoachingReport(id, { focus, model, signal })`.
2. **Điều hướng Sidebar ([StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx))**:
   - Thêm mục thứ 5 trong `NAV_ITEMS`: `{ id: 'settings', label: 'Cài đặt AI', icon: 'tune' }`.
   - Nạp sẵn `llmSettings` lúc khởi động để hiển thị badge trạng thái AI trên sidebar/header (vd: `AI: deepseek-v4.1-flash` hoặc `AI: Chưa cấu hình`) và truyền callback `onOpenSettings` xuống các màn hình.
3. **Component mới [SettingsPage.jsx](../../frontend/src/studio/SettingsPage.jsx)** (phong cách Stitch dark theme `#0f131c` / `#181c24` / accent `#ccff80` cô lập dưới `.studio-root` trong [studio.css](../../frontend/src/studio/studio.css)):
   - **Thẻ 1 — Trạng thái & Dán nhanh (One-paste Setup)**:
     - Badge trạng thái hiện tại (`Đã kết nối DB` / `Đọc từ .env` / `Chưa cấu hình`), hiển thị key dạng che `pgsk_••••xxxx`.
     - Khung **"Dán nhanh cấu hình (`.env` snippet)"**: người dùng dán thẳng đoạn:
       ```env
       OPENAI_BASE_URL=https://api.pgsgrove.com/v1
       OPENAI_API_KEY=pgsk_YOUR_KEY
       OPENAI_MODEL=deepseek-v4.1-flash
       ```
       rồi bấm **"Áp dụng vào form"** để tự động tách điền Base URL, API Key và Model.
   - **Thẻ 2 — Cấu hình Kết nối Chuẩn OpenAI**:
     - **Provider**: `Tự động (Ưu tiên OpenAI)` / `OpenAI-Compatible` / `Anthropic Claude`.
     - **Base URL**: ô nhập + nút chọn nhanh preset `PGSGrove (api.pgsgrove.com/v1)`, `OpenAI (api.openai.com/v1)`, `Ollama Local (localhost:11434/v1)`.
     - **API Key**: ô password kèm nút ẩn/hiện (`visibility`) + chú thích *"Để trống nếu muốn giữ nguyên khóa đang lưu"* + nút *"Xóa key đã lưu"*.
     - **Model AI mặc định**: dropdown 5 model (`deepseek-v4.1-flash`, `deepseek-v4.1-flash-1017`, `mimo-v2.6-flash`, `deepseek-v4-flash-0731`, `glm-5.3-flash`) + tùy chọn nhập tay model khác + nút **"Tải danh sách từ `/models`"**.
   - **Thẻ 3 — Tùy chọn Coaching & Kiểm tra Kết nối**:
     - Ngôn ngữ nhận xét (`Tiếng Việt` / `English`), tùy chọn gửi ảnh khung hình (`Vision frames` — mặc định tắt cho các model `-flash`), model riêng cho Report/Chat (tùy chọn).
     - Nhóm nút hành động: **"Kiểm tra kết nối (Test AI)"** (hiển thị kết quả latency ms + phản hồi mẫu từ model hoặc thông báo lỗi cụ thể) và **"Lưu cấu hình"**.
4. **Cập nhật khối nhận xét ở [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx) & [OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx)**:
   - Tại header khối **Mốc Nhận Xét & Ghi Chú HLV** và **Khuyến Nghị Huấn Luyện AI**:
     - Hiển thị model đang dùng + nút **"Tạo lại nhận xét AI"** (gọi `POST /api/rally-analysis/{video_id}/coaching-report` và làm mới UI ngay).
     - Nếu chưa có API Key hợp lệ hoặc phát hiện dữ liệu hiện tại là fallback tĩnh, hiển thị dải nhắc gọn kèm nút **"Mở Cài đặt AI"** điều hướng thẳng tới tab `settings`.
   - Không làm thay đổi giao diện nội bộ `/testing`.

---

## Thứ tự thực hiện

1. **Bước 1 — Hạ tầng Backend & Schema DB**: Cập nhật `requirements.txt`, cài `openai` vào `backend/.venv`, mở rộng `db.py` (bảng `llm_settings`), `config.py` và `.env.example`.
2. **Bước 2 — OpenAI Client dùng chung**: Viết `backend/app/llm_client.py` (chuẩn hóa URL, che key, `chat_completions_json`, retry response_format/vision, parser JSON, `chat_completions_with_tools`, test & discover models).
3. **Bước 3 — API Settings & Nâng cấp Coaching / Reporter / Chat**: Tạo `backend/app/api/settings.py`, gắn vào `main.py`, cập nhật `coaching.py` + `rally_analysis.py` + `reporter.py` + `chat.py`, xử lý bug `test_build_report_degrades_gracefully_when_llm_fn_returns_empty`.
4. **Bước 4 — Giao diện Frontend `SettingsPage.jsx` & Tích hợp Studio**: Cập nhật `api.js`, `studio.css`, `StudioApp.jsx`, tạo `SettingsPage.jsx`, thêm nút **"Tạo lại nhận xét AI"** ở `VideoAnalysisWorkspace.jsx` và `OverviewDashboard.jsx`.
5. **Bước 5 — Unit Test & Smoke Test thực tế**: Viết thêm test OpenAI & Settings API (test JSON parse, `<think>` strip, fallback vision, masking API key, giữ nguyên key khi cập nhật rỗng); chạy kiểm thử backend + build frontend; chạy test thực tế với endpoint `https://api.pgsgrove.com/v1` + `pgsk_...` trên clip thật trong DB.
6. **Bước 6 — Nghiệm thu & Cập nhật sổ theo dõi**: Review diff toàn bộ, ghi `DEC-0005`, cập nhật `TASK_STATUS.md`, `CHANGELOG.md` và hoàn thiện hồ sơ `X.15.md`.

---

## Tiêu chí nghiệm thu & Cách kiểm tra

| Tiêu chí nghiệm thu | Cách kiểm tra |
| --- | --- |
| Gọi thành công AI chuẩn OpenAI (`/v1/chat/completions`) qua `https://api.pgsgrove.com/v1` với `deepseek-v4.1-flash` và các model cùng gateway | Bấm **Kiểm tra kết nối** ở trang Settings & gọi `POST /api/llm/settings/test`; xem phản hồi 200 kèm `latency_ms` và nội dung model trả về |
| Trang **Cài đặt AI** cấu hình đầy đủ Base URL, API Key, Model, dán nhanh block `.env`, lưu bền vững qua SQLite | Lưu cấu hình → tải lại trang (`F5`) → kiểm tra `GET /api/llm/settings` giữ đúng URL/Model và chỉ trả `api_key_masked`, `has_api_key: true` |
| API không bao giờ làm lộ API Key thô về frontend hoặc trong log | Kiểm tra response của `GET /api/llm/settings`, `PUT /api/llm/settings`, `POST /api/llm/settings/test` chỉ có chuỗi che `pgsk_••••xxxx` |
| Bấm **"Tạo lại nhận xét AI"** trên trận đấu thay thế được nhận xét fallback tĩnh bằng nhận xét tiếng Việt từ AI | Mở tab **Động học & Video AI** trên clip sẵn có → bấm tạo lại → kiểm tra nội dung mới tại **Mốc Nhận Xét & Ghi Chú HLV** và SQLite `coaching_reports` |
| Tất cả unit test coaching/settings & frontend build/checks đều đạt (giữ nguyên `/testing`) | `.\.venv\Scripts\python.exe -m pyflakes backend/app`, test backend cho `llm_client`/`settings`/`coaching` (kể cả fix case `test_build_report_degrades_gracefully_when_llm_fn_returns_empty`), `node frontend/verify-pickleiq-integration.mjs`, `node frontend/verify-overlay-draw.mjs`, `npm run build` |

---

## Migration & Khôi phục

- **Migration**: Bảng mới `llm_settings` dùng `CREATE TABLE IF NOT EXISTS` trong `db.py`, không làm thay đổi hay mất dữ liệu bảng `coaching_reports`, `videos`, `user_notes` hiện có.
- **Khôi phục**: Nếu muốn quay lại hành vi cũ, chỉ cần đặt `LLM_PROVIDER=anthropic` (hoặc xóa cấu hình DB qua `DELETE /api/llm/settings/key`), hệ thống lập tức dùng lại `.env` hiện tại hoặc degrading về trạng thái không có AI.
- Ngày đọc lại kế hoạch và điều chỉnh trước khi code: 2026-11-26 (bổ sung giữ `allow_fallback=False` ở `build_report()` kèm `strict` trên API nút Tạo lại AI để Pass 2 nền không vỡ khi chưa có key, đồng thời đóng `sqlite3` bằng `contextlib.closing` tránh khóa file trên Windows).

## Nhật ký triển khai

- Cài `openai-3.59.0` vào `PickleIQ/backend/.venv`, cập nhật [requirements.txt](../../backend/requirements.txt), [.env.example](../../.env.example), [config.py](../../backend/app/config.py) và bảng `llm_settings` trong [db.py](../../backend/app/db.py).
- Tạo [llm_client.py](../../backend/app/llm_client.py) và [settings.py](../../backend/app/api/settings.py), gắn `settings.router` vào [main.py](../../backend/app/main.py).
- Nâng cấp [coaching.py](../../backend/app/rallyanalysis/coaching.py), [rally_analysis.py](../../backend/app/api/rally_analysis.py), [reporter.py](../../backend/app/analysis/reporter.py) và [chat.py](../../backend/app/api/chat.py) dùng cấu hình từ `llm_client.get_effective_llm_config()`.
- Tạo [SettingsPage.jsx](../../frontend/src/studio/SettingsPage.jsx) và nối vào [StudioApp.jsx](../../frontend/src/studio/StudioApp.jsx), [api.js](../../frontend/src/api.js), [studio.css](../../frontend/src/studio/studio.css), [VideoAnalysisWorkspace.jsx](../../frontend/src/studio/VideoAnalysisWorkspace.jsx) và [OverviewDashboard.jsx](../../frontend/src/studio/OverviewDashboard.jsx).
- Viết mới [test_llm_client.py](../../backend/app/rallyanalysis/tests/test_llm_client.py) và cách ly biến/DB cho 4 ca Anthropic mock trong [test_coaching.py](../../backend/app/rallyanalysis/tests/test_coaching.py).
- Liên kết quyết định: [DEC-0005](../tracking/DECISIONS.md#dec-0005).

## Bug

- Đã sửa và đóng [BUG-0011](../tracking/BUGS.md#bug-0011) (`build_report` trả văn mẫu tĩnh khi `llm_fn` giả lập trả `{}`).

## Tự review và bằng chứng

- Đã đọc và đối chiếu toàn bộ diff mã backend/frontend tạo mới và chỉnh sửa.
- Kết quả kiểm tra thực tế (chạy sau lần sửa code cuối):
  - `.\.venv\Scripts\python.exe -m compileall -q app`: exit code 0.
  - `.\.venv\Scripts\python.exe -m unittest app.rallyanalysis.tests.test_llm_client -v`: **7/7 tests OK** (`0.957s`, gồm normalize URL, che API key, parse JSON có `<think>`/fence, lưu/xóa key SQLite không làm lộ secret, fallback vision->text và `response_format`, và endpoint HTTP `/api/llm/settings*`).
  - `.\.venv\Scripts\python.exe -m app.rallyanalysis.tests.test_match_summary`: **8/8 ok**.
  - Toàn bộ hàm `test_*` trong [test_coaching.py](../../backend/app/rallyanalysis/tests/test_coaching.py) (chạy trực tiếp bằng `.venv\Scripts\python.exe` với shim `monkeypatch`/`caplog` do `.venv` chưa cài `pytest`): **97 passed, 0 failed** (bao gồm `test_build_report_degrades_gracefully_when_llm_fn_returns_empty`).
  - `node verify-pickleiq-integration.mjs` & `node verify-overlay-draw.mjs`: **Pass**.
  - `npm run build`: **60 modules transformed, built in 1.03s**.
  - Live server (`127.0.0.1:8420` & `localhost:5173`): `/api/health` -> `{"ok":true}`, `/api/llm/settings` (trực tiếp + qua Vite proxy) -> `200`, `http://localhost:5173/`, `SettingsPage.jsx`, `StudioApp.jsx` -> `200`.
- Điểm chưa xác minh tự động bằng môi trường ngoài:
  - Kiểm tra hiển thị trực tiếp trên Chrome (`chrome_devtools`) chưa chạy được do máy không mở Chrome remote debugging (`DevToolsActivePort` không tồn tại).
  - Gọi thật tới `https://api.pgsgrove.com/v1` bằng API Key thật cần người dùng dán `pgsk_...` vào tab **Cài đặt AI** rồi bấm **Kiểm tra kết nối** và **Tạo lại nhận xét AI**.

## Kết thúc

- Ngày hoàn thành: 2026-11-26
- Liên kết changelog: [Changelog X.15](../tracking/CHANGELOG.md#x15) · [DEC-0005](../tracking/DECISIONS.md#dec-0005) · [BUG-0011](../tracking/BUGS.md#bug-0011)
