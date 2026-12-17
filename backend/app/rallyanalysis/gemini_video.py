"""Explicit Gemini video review for rally outcome candidates.

Provider output is evidence for review, never a trusted score by itself. Keep
the API key on the backend and delete the temporary Google Files API object
after each request.
"""
from __future__ import annotations

import json
import importlib
import logging
import math
import subprocess
import sys
import tempfile
import time
from pathlib import Path

from .. import config
from ..jobs import JobCancelled

PROMPT_VERSION = "pickleball-rally-review-v1"
log = logging.getLogger(__name__)


class GeminiVideoError(RuntimeError):
    def __init__(self, code: str, message: str):
        super().__init__(message)
        self.code = code


def require_sdk():
    """Load the SDK and make wrong-interpreter failures actionable."""
    try:
        return importlib.import_module("google.genai")
    except ModuleNotFoundError as exc:
        if exc.name == "google" or (exc.name and exc.name.startswith("google.genai")):
            raise GeminiVideoError(
                "sdk_missing",
                "Gemini SDK is missing from backend interpreter "
                f"{sys.executable}. Install backend/requirements.txt in this environment.",
            ) from exc
        raise GeminiVideoError(
            "sdk_import_failed",
            f"Gemini SDK has a missing dependency in backend interpreter {sys.executable}.",
        ) from exc
    except ImportError as exc:
        raise GeminiVideoError(
            "sdk_import_failed",
            f"Gemini SDK could not load in backend interpreter {sys.executable}.",
        ) from exc


def _clip_for_pilot(source: Path, seconds: int, output: Path) -> None:
    command = [
        "ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(source),
        "-t", str(seconds), "-map", "0:v:0", "-map", "0:a?", "-c:v", "libx264",
        "-preset", "veryfast", "-crf", "28", "-c:a", "aac", "-movflags", "+faststart",
        str(output),
    ]
    try:
        subprocess.run(command, check=True, capture_output=True, timeout=180)
    except FileNotFoundError as exc:
        # OpenCV's bundled video writer is a fallback for developer machines
        # without a system ffmpeg executable. This pilot is visual-only.
        try:
            import cv2
            capture = cv2.VideoCapture(str(source))
            fps = float(capture.get(cv2.CAP_PROP_FPS) or 30.0)
            if not fps > 0:
                fps = 30.0
            width = int(capture.get(cv2.CAP_PROP_FRAME_WIDTH))
            height = int(capture.get(cv2.CAP_PROP_FRAME_HEIGHT))
            writer = cv2.VideoWriter(
                str(output), cv2.VideoWriter_fourcc(*"mp4v"), fps, (width, height),
            )
            if not capture.isOpened() or width <= 0 or height <= 0 or not writer.isOpened():
                capture.release()
                writer.release()
                raise GeminiVideoError("pilot_encoder_unavailable", "OpenCV could not prepare the pilot video.")
            frame_limit = int(seconds * fps)
            written = 0
            for _ in range(frame_limit):
                ok, frame = capture.read()
                if not ok:
                    break
                writer.write(frame)
                written += 1
            capture.release()
            writer.release()
            if written == 0:
                raise GeminiVideoError("pilot_clip_empty", "The source video did not yield frames for the pilot.")
        except GeminiVideoError:
            raise
        except Exception as cv_exc:
            raise GeminiVideoError("pilot_extract_failed", "Could not prepare the 30-second pilot clip.") from cv_exc
    except subprocess.CalledProcessError as exc:
        raise GeminiVideoError("clip_extract_failed", "Could not prepare the pilot video clip.") from exc
    except subprocess.TimeoutExpired as exc:
        raise GeminiVideoError("clip_extract_timeout", "Preparing the pilot clip timed out.") from exc


def _provider_failure(exc: Exception) -> GeminiVideoError:
    """Map provider errors without persisting their potentially sensitive body."""
    http_code = getattr(exc, "status_code", None)
    if http_code is None:
        http_code = getattr(exc, "code", None)  # google.genai.errors.APIError uses .code
    try:
        http_code = int(http_code) if http_code is not None else None
    except (TypeError, ValueError):
        http_code = None
    status = str(getattr(exc, "status", "") or "").upper()
    error_type = type(exc).__name__

    if http_code == 429 or status in {"RESOURCE_EXHAUSTED", "TOO_MANY_REQUESTS"}:
        code, message = "quota_or_rate_limit", "Google Gemini quota or request-rate limit was reached. Check quota before retrying."
    elif http_code in {401, 403} or status in {"UNAUTHENTICATED", "PERMISSION_DENIED"}:
        code, message = "provider_auth", "Google rejected the Gemini API key or project permissions."
    elif http_code in {408, 504} or "TIMEOUT" in error_type.upper() or status in {"DEADLINE_EXCEEDED", "TIMEOUT"}:
        code, message = "provider_timeout", "Google timed out while processing the video. The request timeout is configurable."
    elif http_code in {500, 502, 503} or status in {"INTERNAL", "UNAVAILABLE"}:
        code, message = "provider_unavailable", "Google Gemini is temporarily unavailable. Retry after checking service status."
    elif http_code in {400, 413, 415} or status == "INVALID_ARGUMENT":
        code, message = "provider_request_rejected", "Google rejected the video request. Check format, duration, model, and API limits."
    else:
        code, message = "provider_error", "Google Gemini could not complete the request. Check backend logs for sanitized status details."

    log.warning("Gemini provider failure type=%s http_code=%s provider_status=%s",
                error_type, http_code, status or "unknown")
    return GeminiVideoError(code, message)


def analyze_video(video_path: str | Path, scope: str, rallies: list[dict], fps: float,
                  model: str | None = None, progress_callback=None) -> tuple[dict, dict]:
    """Send either the opening 30s pilot or the full video for structured review."""
    if not config.GEMINI_VIDEO_ENABLED or not config.GEMINI_API_KEY:
        raise GeminiVideoError("not_configured", "Gemini video review is not configured on this server.")
    if scope not in ("pilot", "full"):
        raise GeminiVideoError("invalid_scope", "Scope must be 'pilot' or 'full'.")

    source = Path(video_path)
    if not source.is_file():
        raise GeminiVideoError("video_unavailable", "The original video file is not available on this worker.")
    if source.stat().st_size > config.GEMINI_VIDEO_MAX_BYTES:
        raise GeminiVideoError("video_too_large", "Video exceeds the configured Gemini upload size limit.")

    selected_model = model or config.GEMINI_VIDEO_MODEL
    genai = require_sdk()

    client = genai.Client(
        api_key=config.GEMINI_API_KEY,
        http_options=genai.types.HttpOptions(timeout=config.GEMINI_REQUEST_TIMEOUT_MS),
    )
    remote = None
    with tempfile.TemporaryDirectory(prefix="pickleiq-gemini-") as temp_dir:
        review_path = source
        time_offset = 0.0
        if scope == "pilot":
            review_path = Path(temp_dir) / "pilot.mp4"
            _clip_for_pilot(source, 30, review_path)
            time_offset = 0.0
        if review_path.stat().st_size > config.GEMINI_VIDEO_MAX_BYTES:
            raise GeminiVideoError("video_too_large", "Prepared video exceeds the configured upload size limit.")

        relevant = []
        for rally in rallies:
            start = int(rally.get("start_frame", 0)) / max(float(fps), 1.0)
            end = int(rally.get("end_frame", 0)) / max(float(fps), 1.0)
            if scope == "pilot" and start >= 30:
                continue
            relevant.append({"rally_id": str(rally.get("id", rally.get("rally_id", ""))),
                             "start_seconds": round(start, 2),
                             "end_seconds": round(min(end, 30.0) if scope == "pilot" else end, 2),
                             "truncated_in_pilot": bool(scope == "pilot" and end > 30.0)})

        prompt = (
            "Review this pickleball match video and return only valid JSON with keys: "
            "events (array), opening_server_team, notes. For each supplied rally_id, "
            "report winner_team as team_a/team_b/null, event_type as played_rally, "
            "fault_or_serve_miss, between_rally_hit, replay, or unknown, terminal_seconds "
            "(video timestamp), decisive_evidence (short visual description), and confidence "
            "(0..1). Also report any clearly visible rally missing from the supplied spans "
            "with rally_id null and its start/end timestamps. Do not guess when the video "
            "does not show the decisive ending; use null and explain why. Distinguish a "
            "between-point ball return from a competitive serve. Team identity: team_a is "
            "the far-side team at the start of the video and team_b is near-side; account "
            "for court switches using player identities. Confidence is a prioritization hint, "
            "not proof. Timestamps are relative to the provided video.\n"
            f"Known candidate rally spans: {json.dumps(relevant, ensure_ascii=False)}"
        )
        try:
            if progress_callback:
                progress_callback(0.08, "Đang tải video lên Gemini")
            remote = client.files.upload(file=str(review_path))
            deadline = time.monotonic() + config.GEMINI_FILE_PROCESSING_TIMEOUT_S
            processing_started = time.monotonic()
            last_progress_update = 0.0
            while getattr(remote, "state", None) and str(remote.state).upper().endswith("PROCESSING"):
                if time.monotonic() > deadline:
                    raise GeminiVideoError("provider_processing_timeout", "Google video processing timed out.")
                time.sleep(3)
                remote = client.files.get(name=remote.name)
                if progress_callback and time.monotonic() - last_progress_update >= 9:
                    elapsed = time.monotonic() - processing_started
                    fraction = min(1.0, elapsed / config.GEMINI_FILE_PROCESSING_TIMEOUT_S)
                    progress_callback(0.20 + 0.35 * fraction, "Google đang xử lý tệp video")
                    last_progress_update = time.monotonic()
            if getattr(remote, "state", None) and str(remote.state).upper().endswith("FAILED"):
                raise GeminiVideoError("provider_file_failed", "Google could not process the uploaded video.")
            if progress_callback:
                progress_callback(0.62, "Đang yêu cầu Gemini phân tích diễn biến")
            response = client.models.generate_content(
                model=selected_model,
                contents=[remote, prompt],
                config={"response_mime_type": "application/json"},
            )
            if progress_callback:
                progress_callback(0.90, "Gemini đã trả kết quả; đang kiểm tra dữ liệu")
            payload = json.loads(response.text or "{}")
            events = payload.get("events")
            if not isinstance(events, list):
                raise GeminiVideoError("invalid_provider_output", "Gemini returned no events array.")
            normalized = []
            known_ids = {r["rally_id"] for r in relevant}
            for event in events:
                if not isinstance(event, dict):
                    continue
                rid = str(event.get("rally_id")) if event.get("rally_id") is not None else None
                if rid and rid not in known_ids:
                    continue
                winner = event.get("winner_team")
                if winner not in ("team_a", "team_b"):
                    winner = None
                try:
                    confidence = max(0.0, min(1.0, float(event.get("confidence", 0))))
                except (TypeError, ValueError):
                    confidence = 0.0
                try:
                    terminal = float(event["terminal_seconds"]) + time_offset
                except (KeyError, TypeError, ValueError):
                    terminal = None
                if terminal is not None and (not math.isfinite(terminal) or terminal < 0
                                             or (scope == "pilot" and terminal > 30)):
                    terminal = None
                    winner = None
                normalized.append({
                    "rally_id": rid,
                    "winner_team": winner,
                    "event_type": str(event.get("event_type") or "unknown")[:40],
                    "terminal_seconds": terminal,
                    "decisive_evidence": str(event.get("decisive_evidence") or "")[:500],
                    "confidence": confidence,
                    "status": "candidate" if winner else "unknown",
                })
                if rid is None:
                    for source_key, target_key in (("start_seconds", "start_seconds"),
                                                   ("end_seconds", "end_seconds")):
                        try:
                            timestamp = float(event[source_key])
                            normalized[-1][target_key] = max(0.0, timestamp) if math.isfinite(timestamp) else None
                        except (KeyError, TypeError, ValueError):
                            normalized[-1][target_key] = None
            usage = getattr(response, "usage_metadata", None)
            usage_payload = {
                "prompt_tokens": getattr(usage, "prompt_token_count", None),
                "output_tokens": getattr(usage, "candidates_token_count", None),
                "total_tokens": getattr(usage, "total_token_count", None),
                "model": selected_model,
            }
            return {
                "scope": scope,
                "prompt_version": PROMPT_VERSION,
                "events": normalized,
                "opening_server_team": payload.get("opening_server_team")
                    if payload.get("opening_server_team") in ("team_a", "team_b") else None,
                "notes": str(payload.get("notes") or "")[:1500],
                "reviewed_rallies": len(relevant),
                "provider_result_is_unverified": True,
            }, usage_payload
        except GeminiVideoError:
            raise
        except JobCancelled:
            raise
        except Exception as exc:  # Do not expose provider response bodies or request data.
            raise _provider_failure(exc) from exc
        finally:
            if remote is not None:
                try:
                    client.files.delete(name=remote.name)
                except Exception:
                    pass
