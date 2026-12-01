"""Shared OpenAI-compatible (Chat Completions) + Anthropic LLM client helper.

All outbound LLM requests, URL normalization, secret masking, and resilient
JSON/vision fallbacks live here so coaching, discrepancy reporting, chat, and
the UI Settings endpoints share one consistent contract.
"""
from __future__ import annotations

from contextlib import closing
import json
import logging
import re
import sqlite3
import time
from urllib.parse import urlparse

from . import config, db

log = logging.getLogger("app.llm_client")

VALID_PROVIDERS = ("auto", "openai", "anthropic")
VALID_LANGUAGES = ("vi", "en")

_THINK_BLOCK_RE = re.compile(r"<think>[\s\S]*?</think>", re.IGNORECASE)
_CODE_FENCE_RE = re.compile(r"```(?:json)?\s*([\s\S]*?)```", re.IGNORECASE)


class LLMCallError(RuntimeError):
    """Structured failure raised when callers request explicit error details."""

    def __init__(self, status_code: int, message: str, provider: str = "openai"):
        super().__init__(message)
        self.status_code = status_code
        self.message = message
        self.provider = provider


def normalize_base_url(url: str | None) -> str:
    raw = (url or "").strip()
    if not raw:
        return config.DEFAULT_OPENAI_BASE_URL
    parsed = urlparse(raw)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError("Base URL phải bắt đầu bằng http:// hoặc https:// và có tên miền hợp lệ.")
    cleaned = raw.rstrip("/")
    for suffix in ("/chat/completions", "/models"):
        if cleaned.lower().endswith(suffix):
            cleaned = cleaned[: -len(suffix)].rstrip("/")
    return cleaned


def mask_api_key(key: str | None) -> str:
    val = (key or "").strip()
    if not val:
        return ""
    if len(val) <= 8:
        return "•" * len(val)
    prefix = val[:5] if val.startswith(("pgsk_", "sk-or", "sk-an", "sk-pr")) else val[:3]
    return f"{prefix}••••{val[-4:]}"


def _read_db_settings() -> dict | None:
    try:
        with closing(db.connect()) as con, con:
            row = con.execute("SELECT * FROM llm_settings WHERE id = 1").fetchone()
            return dict(row) if row is not None else None
    except sqlite3.OperationalError:
        return None


def _parse_models_json(raw: str | None, extra: str | None = None) -> list[str]:
    merged: list[str] = []
    if raw:
        try:
            loaded = json.loads(raw)
            if isinstance(loaded, list):
                for item in loaded:
                    text = str(item or "").strip()
                    if text and text not in merged:
                        merged.append(text)
        except Exception:  # noqa: BLE001
            pass
    for item in config.OPENAI_MODELS:
        if item not in merged:
            merged.append(item)
    if extra and extra.strip() and extra.strip() not in merged:
        merged.insert(0, extra.strip())
    return merged


def resolve_effective_provider(
    provider_pref: str | None,
    openai_key: str | None,
    anthropic_key: str | None,
) -> str | None:
    pref = (provider_pref or "auto").strip().lower()
    if pref == "openai":
        return "openai" if (openai_key or "").strip() else None
    if pref == "anthropic":
        return "anthropic" if (anthropic_key or "").strip() else None
    if (openai_key or "").strip():
        return "openai"
    if (anthropic_key or "").strip():
        return "anthropic"
    return None


def get_effective_llm_config(
    *,
    openai_key_override: str | None = None,
    anthropic_key_override: str | None = None,
    use_db: bool = True,
) -> dict:
    """Resolve effective LLM configuration across DB Settings -> .env -> defaults."""
    row = _read_db_settings() if use_db else None

    provider = ((row or {}).get("provider") or config.LLM_PROVIDER or "auto").strip().lower()
    if provider not in VALID_PROVIDERS:
        provider = "auto"

    raw_base_url = ((row or {}).get("base_url") or config.OPENAI_BASE_URL or config.DEFAULT_OPENAI_BASE_URL).strip()
    try:
        base_url = normalize_base_url(raw_base_url)
    except ValueError:
        base_url = config.DEFAULT_OPENAI_BASE_URL

    db_key = ((row or {}).get("api_key") or "").strip()
    env_key = (config.OPENAI_API_KEY if openai_key_override is None else openai_key_override or "").strip()
    if db_key:
        openai_api_key = db_key
        api_key_source = "db"
    elif env_key:
        openai_api_key = env_key
        api_key_source = "env"
    else:
        openai_api_key = ""
        api_key_source = "none"

    anthropic_api_key = (
        config.ANTHROPIC_API_KEY if anthropic_key_override is None else anthropic_key_override or ""
    ).strip()

    model = ((row or {}).get("model") or config.OPENAI_MODEL or config.DEFAULT_OPENAI_MODEL).strip()
    coaching_model = (
        ((row or {}).get("coaching_model") or "").strip()
        or config.OPENAI_COACHING_MODEL
        or model
    )
    report_model = (
        ((row or {}).get("report_model") or "").strip()
        or config.OPENAI_REPORT_MODEL
        or model
    )
    vision_enabled = (
        bool((row or {}).get("vision_enabled"))
        if row is not None and row.get("vision_enabled") is not None
        else bool(config.OPENAI_VISION_ENABLED)
    )
    language = ((row or {}).get("language") or config.COACHING_LANGUAGE or "vi").strip().lower()
    if language not in VALID_LANGUAGES:
        language = "vi"

    allowed_models = _parse_models_json((row or {}).get("allowed_models_json"), extra=model)
    effective_provider = resolve_effective_provider(provider, openai_api_key, anthropic_api_key)

    return {
        "provider": provider,
        "effective_provider": effective_provider,
        "base_url": base_url,
        "openai_api_key": openai_api_key,
        "api_key_source": api_key_source,
        "anthropic_api_key": anthropic_api_key,
        "anthropic_model": config.ANTHROPIC_MODEL,
        "anthropic_report_model": config.ANTHROPIC_REPORT_MODEL,
        "anthropic_coaching_model": config.ANTHROPIC_COACHING_MODEL,
        "model": model,
        "coaching_model": coaching_model,
        "report_model": report_model,
        "vision_enabled": vision_enabled,
        "language": language,
        "allowed_models": allowed_models,
    }


def sanitize_llm_config(cfg: dict) -> dict:
    """Return frontend-safe view with masked key and no secret material."""
    key = cfg.get("openai_api_key") or ""
    anthropic_key = cfg.get("anthropic_api_key") or ""
    return {
        "provider": cfg.get("provider") or "auto",
        "effective_provider": cfg.get("effective_provider"),
        "base_url": cfg.get("base_url") or config.DEFAULT_OPENAI_BASE_URL,
        "model": cfg.get("model") or config.DEFAULT_OPENAI_MODEL,
        "coaching_model": cfg.get("coaching_model") or cfg.get("model") or config.DEFAULT_OPENAI_MODEL,
        "report_model": cfg.get("report_model") or cfg.get("model") or config.DEFAULT_OPENAI_MODEL,
        "vision_enabled": bool(cfg.get("vision_enabled")),
        "language": cfg.get("language") or "vi",
        "allowed_models": list(cfg.get("allowed_models") or config.DEFAULT_OPENAI_MODELS),
        "has_api_key": bool(key),
        "api_key_masked": mask_api_key(key),
        "api_key_source": cfg.get("api_key_source") or "none",
        "has_anthropic_key": bool(anthropic_key),
    }


def save_llm_settings(updates: dict) -> dict:
    """Persist runtime LLM preferences into SQLite `llm_settings`.

    When `api_key` is omitted or blank, keeps the previously saved DB key intact
    so users can switch models/URLs without re-entering secrets.
    """
    existing = _read_db_settings() or {}
    current = get_effective_llm_config()

    provider = (updates.get("provider") or existing.get("provider") or current["provider"]).strip().lower()
    if provider not in VALID_PROVIDERS:
        raise ValueError("Provider phải là 'auto', 'openai' hoặc 'anthropic'.")

    base_url = normalize_base_url(
        updates.get("base_url") if updates.get("base_url") is not None else current["base_url"]
    )
    model = (updates.get("model") if updates.get("model") is not None else current["model"]).strip()
    if not model:
        raise ValueError("Model không được để trống.")

    coaching_model = (
        updates.get("coaching_model")
        if updates.get("coaching_model") is not None
        else (existing.get("coaching_model") or "")
    ).strip() or None
    report_model = (
        updates.get("report_model")
        if updates.get("report_model") is not None
        else (existing.get("report_model") or "")
    ).strip() or None

    raw_key = updates.get("api_key")
    if raw_key is not None and raw_key.strip():
        api_key = raw_key.strip()
    else:
        api_key = (existing.get("api_key") or "").strip() or None

    vision_val = updates.get("vision_enabled")
    vision_enabled = int(bool(current["vision_enabled"] if vision_val is None else vision_val))

    language = (updates.get("language") or existing.get("language") or current["language"]).strip().lower()
    if language not in VALID_LANGUAGES:
        raise ValueError("Ngôn ngữ phải là 'vi' hoặc 'en'.")

    allowed_in = updates.get("allowed_models")
    if isinstance(allowed_in, list) and allowed_in:
        cleaned_models = []
        for m in allowed_in:
            text = str(m or "").strip()
            if text and text not in cleaned_models:
                cleaned_models.append(text)
        if model not in cleaned_models:
            cleaned_models.insert(0, model)
        allowed_models_json = json.dumps(cleaned_models)
    else:
        allowed_models_json = existing.get("allowed_models_json") or json.dumps(
            _parse_models_json(None, extra=model)
        )

    db.init_db()
    with closing(db.connect()) as con, con:
        con.execute(
            """
            INSERT OR REPLACE INTO llm_settings
            (id, provider, base_url, api_key, model, coaching_model, report_model,
             vision_enabled, language, allowed_models_json, updated_at)
            VALUES (1, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                provider,
                base_url,
                api_key,
                model,
                coaching_model,
                report_model,
                vision_enabled,
                language,
                allowed_models_json,
                db.now(),
            ),
        )
    return sanitize_llm_config(get_effective_llm_config())


def clear_saved_api_key() -> dict:
    db.init_db()
    with closing(db.connect()) as con, con:
        existing = con.execute("SELECT 1 FROM llm_settings WHERE id = 1").fetchone()
        if existing is not None:
            con.execute(
                "UPDATE llm_settings SET api_key = NULL, updated_at = ? WHERE id = 1",
                (db.now(),),
            )
    return sanitize_llm_config(get_effective_llm_config())


def create_openai_client(api_key: str, base_url: str, timeout: float = 90.0):
    from openai import OpenAI

    return OpenAI(
        api_key=api_key,
        base_url=normalize_base_url(base_url),
        timeout=timeout,
    )


def extract_json_payload(text: str | None) -> dict | list | None:
    """Parse JSON from standard, thinking-tagged (<think>), or markdown-fenced replies."""
    raw = (text or "").strip()
    if not raw:
        return None
    cleaned = _THINK_BLOCK_RE.sub("", raw).strip()
    for candidate in (cleaned, raw):
        if not candidate:
            continue
        try:
            return json.loads(candidate)
        except Exception:  # noqa: BLE001
            pass
        fenced = _CODE_FENCE_RE.search(candidate)
        if fenced:
            inner = fenced.group(1).strip()
            try:
                return json.loads(inner)
            except Exception:  # noqa: BLE001
                pass
        extracted = _extract_balanced_braces(candidate)
        if extracted:
            try:
                return json.loads(extracted)
            except Exception:  # noqa: BLE001
                pass
    return None


def _extract_balanced_braces(text: str) -> str | None:
    start = text.find("{")
    if start < 0:
        return None
    depth = 0
    in_str = False
    escaped = False
    for idx in range(start, len(text)):
        ch = text[idx]
        if in_str:
            if escaped:
                escaped = False
            elif ch == "\\":
                escaped = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return text[start : idx + 1]
    return None


def _message_text(message) -> str:
    content = getattr(message, "content", None)
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts = []
        for block in content:
            if isinstance(block, dict):
                if block.get("type") == "text":
                    parts.append(str(block.get("text") or ""))
            elif getattr(block, "type", None) == "text":
                parts.append(str(getattr(block, "text", "") or ""))
        return "\n".join(parts)
    return ""


def _strip_vision_from_messages(messages: list[dict]) -> tuple[list[dict], bool]:
    changed = False
    out: list[dict] = []
    for msg in messages:
        content = msg.get("content")
        if isinstance(content, list):
            text_parts = []
            for block in content:
                if block.get("type") == "image_url":
                    changed = True
                elif block.get("type") == "text":
                    txt = str(block.get("text") or "")
                    # Drop per-frame caption lines that accompanied stripped images.
                    if "frame:" in txt and txt.lstrip().startswith("contact_id "):
                        changed = True
                    else:
                        text_parts.append(txt)
            out.append({**msg, "content": "\n\n".join(p for p in text_parts if p)})
        else:
            out.append(msg)
    return out, changed


def _map_openai_error(exc: Exception) -> LLMCallError:
    from openai import APIConnectionError, APIStatusError, APITimeoutError, AuthenticationError, RateLimitError

    if isinstance(exc, AuthenticationError):
        return LLMCallError(401, "OpenAI API Key không hợp lệ hoặc bị từ chối.")
    if isinstance(exc, RateLimitError):
        return LLMCallError(429, "Endpoint AI đang quá tải hoặc vượt hạn mức (429). Vui lòng thử lại sau.")
    if isinstance(exc, (APITimeoutError, APIConnectionError)):
        return LLMCallError(502, f"Không thể kết nối tới endpoint AI OpenAI-compatible ({exc}).")
    if isinstance(exc, APIStatusError):
        code = int(getattr(exc, "status_code", 502) or 502)
        msg = getattr(exc, "message", None) or str(exc)
        return LLMCallError(code if 400 <= code < 600 else 502, f"Lỗi API AI ({code}): {msg}")
    return LLMCallError(502, f"Lỗi gọi OpenAI API: {exc}")


def chat_completions_json(
    *,
    system: str,
    user_content: str | list[dict],
    model: str,
    api_key: str,
    base_url: str,
    temperature: float = 0.3,
    max_tokens: int = 8192,
    timeout: float = 120.0,
) -> tuple[dict | None, dict]:
    """Execute an OpenAI Chat Completions JSON call with response_format and vision fallbacks."""
    client = create_openai_client(api_key=api_key, base_url=base_url, timeout=timeout)
    messages: list[dict] = [
        {"role": "system", "content": system},
        {"role": "user", "content": user_content},
    ]

    from openai import BadRequestError, APIStatusError

    use_response_format = True
    used_vision = isinstance(user_content, list)
    t0 = time.perf_counter()

    while True:
        kwargs: dict = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        if use_response_format:
            kwargs["response_format"] = {"type": "json_object"}
        try:
            resp = client.chat.completions.create(**kwargs)
            break
        except (BadRequestError, APIStatusError) as exc:
            status = getattr(exc, "status_code", None)
            msg_low = str(exc).lower()
            if status in (400, 422):
                stripped, had_images = _strip_vision_from_messages(messages)
                if had_images and any(k in msg_low for k in ("image", "vision", "multimodal", "content", "type")):
                    log.warning("Endpoint rejected vision blocks for model %s — retrying text-only", model)
                    messages = stripped
                    used_vision = False
                    continue
                if use_response_format and any(k in msg_low for k in ("response_format", "json_object", "structured")):
                    log.warning("Endpoint rejected response_format=json_object for model %s — retrying plain", model)
                    use_response_format = False
                    continue
            raise _map_openai_error(exc) from exc
        except Exception as exc:  # noqa: BLE001
            raise _map_openai_error(exc) from exc

    latency_ms = int((time.perf_counter() - t0) * 1000)
    choice = (getattr(resp, "choices", None) or [None])[0]
    text = _message_text(getattr(choice, "message", None)) if choice else ""
    parsed = extract_json_payload(text)
    if not isinstance(parsed, dict):
        log.error("OpenAI-compatible response was not valid JSON (preview=%r)", text[:200])
        return None, {
            "provider": "openai",
            "model": getattr(resp, "model", None) or model,
            "latency_ms": latency_ms,
            "used_vision": used_vision,
            "raw_preview": text[:200],
        }
    return parsed, {
        "provider": "openai",
        "model": getattr(resp, "model", None) or model,
        "latency_ms": latency_ms,
        "used_vision": used_vision,
    }


def anthropic_tools_to_openai(tools: list[dict]) -> list[dict]:
    converted = []
    for t in tools:
        converted.append({
            "type": "function",
            "function": {
                "name": t["name"],
                "description": t.get("description", ""),
                "parameters": t.get("input_schema", {"type": "object", "properties": {}}),
            },
        })
    return converted


def chat_completions_with_tools(
    *,
    system: str,
    history: list[dict],
    tools: list[dict],
    dispatch_fn,
    model: str,
    api_key: str,
    base_url: str,
    max_rounds: int = 10,
    timeout: float = 90.0,
) -> tuple[str, list[dict]]:
    """Bounded OpenAI tool-calling loop matching api/chat.py's assistant semantics."""
    client = create_openai_client(api_key=api_key, base_url=base_url, timeout=timeout)
    oai_tools = anthropic_tools_to_openai(tools)
    messages: list[dict] = [{"role": "system", "content": system}]
    messages.extend(history)
    actions: list[dict] = []
    reply = ""

    for _ in range(max_rounds):
        try:
            resp = client.chat.completions.create(
                model=model,
                messages=messages,
                tools=oai_tools,
                temperature=0.2,
                max_tokens=4096,
            )
        except Exception as exc:  # noqa: BLE001
            raise _map_openai_error(exc) from exc

        choice = (getattr(resp, "choices", None) or [None])[0]
        msg = getattr(choice, "message", None)
        if msg is None:
            break
        reply = _message_text(msg).strip()
        tool_calls = getattr(msg, "tool_calls", None) or []
        if not tool_calls:
            break

        messages.append({
            "role": "assistant",
            "content": msg.content or "",
            "tool_calls": [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {
                        "name": tc.function.name,
                        "arguments": tc.function.arguments or "{}",
                    },
                }
                for tc in tool_calls
            ],
        })
        for tc in tool_calls:
            try:
                args = json.loads(tc.function.arguments or "{}")
            except Exception:  # noqa: BLE001
                args = {}
            out = dispatch_fn(tc.function.name, args)
            actions.append({"tool": tc.function.name, "input": args})
            messages.append({
                "role": "tool",
                "tool_call_id": tc.id,
                "content": str(out),
            })

    return reply, actions


def test_llm_connection(overrides: dict | None = None) -> dict:
    """Send a lightweight verification call against the configured or form LLM."""
    overrides = overrides or {}
    cfg = get_effective_llm_config()

    provider_pref = (overrides.get("provider") or cfg["provider"] or "auto").strip().lower()
    base_url = normalize_base_url(
        overrides.get("base_url") if overrides.get("base_url") is not None else cfg["base_url"]
    )
    raw_key = (overrides.get("api_key") or "").strip()
    openai_key = raw_key or cfg["openai_api_key"]
    anthropic_key = cfg["anthropic_api_key"]
    model = (overrides.get("model") or cfg["model"] or config.DEFAULT_OPENAI_MODEL).strip()

    chosen = resolve_effective_provider(provider_pref, openai_key, anthropic_key)
    if chosen is None:
        raise LLMCallError(400, "Chưa có API Key hợp lệ để kiểm tra kết nối.")

    t0 = time.perf_counter()
    if chosen == "anthropic":
        import anthropic

        client = anthropic.Anthropic(api_key=anthropic_key)
        try:
            resp = client.messages.create(
                model=cfg["anthropic_model"],
                max_tokens=24,
                messages=[{"role": "user", "content": "Reply with OK"}],
            )
            preview = "".join(b.text for b in resp.content if getattr(b, "type", None) == "text").strip()
            return {
                "ok": True,
                "provider": "anthropic",
                "model": cfg["anthropic_model"],
                "base_url": "https://api.anthropic.com",
                "latency_ms": int((time.perf_counter() - t0) * 1000),
                "reply_preview": preview or "OK",
            }
        except Exception as exc:  # noqa: BLE001
            raise LLMCallError(502, f"Anthropic test failed: {exc}", provider="anthropic") from exc

    client = create_openai_client(api_key=openai_key, base_url=base_url, timeout=30.0)
    try:
        resp = client.chat.completions.create(
            model=model,
            messages=[{"role": "user", "content": "Reply with OK."}],
            max_tokens=24,
            temperature=0,
        )
    except Exception as exc:  # noqa: BLE001
        raise _map_openai_error(exc) from exc

    choice = (getattr(resp, "choices", None) or [None])[0]
    preview = _message_text(getattr(choice, "message", None)) if choice else ""
    return {
        "ok": True,
        "provider": "openai",
        "model": getattr(resp, "model", None) or model,
        "base_url": base_url,
        "latency_ms": int((time.perf_counter() - t0) * 1000),
        "reply_preview": _THINK_BLOCK_RE.sub("", preview).strip()[:120] or "OK",
    }


def discover_openai_models(overrides: dict | None = None) -> dict:
    """Query `{base_url}/models` using form overrides or saved credentials."""
    overrides = overrides or {}
    cfg = get_effective_llm_config()
    base_url = normalize_base_url(
        overrides.get("base_url") if overrides.get("base_url") is not None else cfg["base_url"]
    )
    api_key = (overrides.get("api_key") or "").strip() or cfg["openai_api_key"]
    if not api_key:
        raise LLMCallError(400, "Vui lòng nhập hoặc lưu API Key trước khi tải danh sách model.")

    client = create_openai_client(api_key=api_key, base_url=base_url, timeout=20.0)
    try:
        page = client.models.list()
    except Exception as exc:  # noqa: BLE001
        raise _map_openai_error(exc) from exc

    discovered: list[str] = []
    for item in getattr(page, "data", []) or []:
        mid = getattr(item, "id", None)
        if mid and mid not in discovered:
            discovered.append(mid)
    for default_m in cfg["allowed_models"]:
        if default_m not in discovered:
            discovered.append(default_m)

    return {"base_url": base_url, "models": discovered}
