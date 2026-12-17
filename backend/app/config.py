"""Central configuration. Loads .env from the repo root."""
from __future__ import annotations

import logging
import os
import secrets
from pathlib import Path

from dotenv import load_dotenv

from .hw_profile import active_profile
from .paths import repo_root
from .secrets_bootstrap import load_anthropic_key

REPO_ROOT = repo_root()
load_dotenv(REPO_ROOT / ".env")
load_anthropic_key()

DATA_DIR = Path(os.getenv("DATA_DIR", REPO_ROOT / "data"))
VIDEO_DIR = DATA_DIR / "videos"
DB_PATH = DATA_DIR / "app.db"

# local (default, unchanged behavior) | s3 (EC2 deployment: uploads go to S3,
# triggering the s3:ObjectCreated -> instance-start pipeline). See storage_s3.py.
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local")
S3_VIDEO_BUCKET = os.getenv("S3_VIDEO_BUCKET", "")

# Optional: SQS queue that S3 pushes ObjectCreated events to (video uploads,
# jobs/*/pass2_request.json, jobs/*/kill_request.json — see cloud_ingest.py).
# When set, the worker long-polls this queue as its PRIMARY discovery path
# instead of relying solely on a fixed-interval bucket scan — see
# cloud_ingest.py's module docstring for why the scan-only design needed
# this. Left unset, behavior is unchanged (scan-only, same as before this
# was added) — this is additive, not a required migration.
SQS_JOB_QUEUE_URL = os.getenv("SQS_JOB_QUEUE_URL", "")

# Whether THIS container is allowed to run Pass 1/2 itself. Default True —
# unchanged behavior for plain local dev and for the EC2 worker (which must
# still process what it downloads). Set RUN_PROCESSING=0 on a UI-only
# container (STORAGE_BACKEND=s3, e.g. the developer's Mac in the hybrid
# setup): it uploads to S3 and displays/syncs results, but never calls
# pipeline.start_processing/reprocess — that's left entirely to the EC2
# worker instance woken by the S3 upload trigger. See api/media.py's
# upload_video/reprocess (the two gated call sites) and pipeline.py's
# seed_cloud_placeholder/mirror_cloud_chain_status (how a RUN_PROCESSING=0
# container still shows meaningful job status despite never running one).
RUN_PROCESSING = os.getenv("RUN_PROCESSING", "1").strip().lower() not in ("0", "false", "no", "")

# Account authentication. Local development gets a stable random key stored
# under DATA_DIR; hosted environments must inject their own secret.
APP_ENV = os.getenv("APP_ENV", "development").strip().lower()
JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY", "").strip()
JWT_TTL_MINUTES = max(5, int(os.getenv("JWT_TTL_MINUTES", "60")))
AUTH_COOKIE_SECURE = os.getenv("AUTH_COOKIE_SECURE", "true" if APP_ENV == "production" else "false").strip().lower() in (
    "1", "true", "yes", "on",
)
BOOTSTRAP_ADMIN_EMAIL = os.getenv("BOOTSTRAP_ADMIN_EMAIL", "").strip().lower()
BOOTSTRAP_ADMIN_PASSWORD = os.getenv("BOOTSTRAP_ADMIN_PASSWORD", "")
BOOTSTRAP_ADMIN_NAME = os.getenv("BOOTSTRAP_ADMIN_NAME", "PickleIQ Admin").strip()

if not RUN_PROCESSING and STORAGE_BACKEND != "s3":
    # Nothing else in this deployment would ever process a locally-stored
    # video, so this combination silently strands every upload forever.
    logging.getLogger("config").warning(
        "RUN_PROCESSING=0 with STORAGE_BACKEND=%r — uploaded videos will "
        "never be processed by anything (RUN_PROCESSING=0 only makes sense "
        "with STORAGE_BACKEND=s3, relying on a separate cloud worker)",
        STORAGE_BACKEND)

ANTHROPIC_API_KEY = os.getenv("ANTHROPIC_API_KEY", "")
ANTHROPIC_MODEL = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5")
# The discrepancy report is a bounded "explain + route these discrepancies"
# task — the actual parameter math is already done deterministically in
# learning.updates before the LLM is ever called, so the model only writes the
# explanatory markdown and the occasional suggestion. That's a Haiku task, and
# using it (with a capped thinking budget, see reporter.py) cuts report cost
# several-fold vs Sonnet. Override with ANTHROPIC_REPORT_MODEL if you want the
# heavier model for a particularly gnarly clip.
ANTHROPIC_REPORT_MODEL = os.getenv("ANTHROPIC_REPORT_MODEL", "claude-haiku-4-5-20251001")
# Coaching tips are the opposite shape of task from the discrepancy report:
# weak/noisy numeric signal that must be translated into trustworthy,
# non-fabricated coaching language under a dense set of never-say-X
# constraints (see rallyanalysis/coaching.py SYSTEM). That is exactly where a
# stronger writer earns its cost — and it runs at most once per video, on
# explicit user action, so the spend is bounded. Kept separate from
# ANTHROPIC_REPORT_MODEL so tuning one never silently retunes the other.
ANTHROPIC_COACHING_MODEL = os.getenv("ANTHROPIC_COACHING_MODEL", "claude-sonnet-5")

CV_DEVICE = os.getenv("CV_DEVICE", "auto")
# YOLO-pose weights for player detection/tracking. Nano is the default: MEASURED
# on clip #1 that yolo11s/m give no extra far-side recall at 2-4x the cost (see
# learning/params.py pose_imgsz note). Override to try a heavier model without a
# code change, e.g. POSE_MODEL=yolo11s-pose.pt.
POSE_MODEL = os.getenv("POSE_MODEL", "yolo11n-pose.pt")
TRACKNET_WEIGHTS = os.getenv("TRACKNET_WEIGHTS", "")
# TrackNet inference is ~5x slower per Pass 2 frame, and the pretrained
# tennis/badminton weights do NOT transfer well to this fixed down-the-line
# pickleball view without fine-tuning (measured: no end-detection gain on real
# footage). So the installed default weights are OFF unless you opt in with
# TRACKNET_ENABLED=1. An explicit TRACKNET_WEIGHTS path always wins (see
# ball_tracknet.weights_path). The real payoff is a FINE-TUNED model later.
# An explicit env var always wins over the hardware profile default below.
_HW_PROFILE = active_profile()
_tracknet_env = os.getenv("TRACKNET_ENABLED")
if _tracknet_env is not None:
    TRACKNET_ENABLED = _tracknet_env.strip().lower() not in ("0", "false", "no", "")
elif _HW_PROFILE and _HW_PROFILE["tracknet"] is not None:
    TRACKNET_ENABLED = bool(_HW_PROFILE["tracknet"])
else:
    TRACKNET_ENABLED = False

# Pass 2 ball detection/tracking. DISABLED by default right now: rally boundaries
# come solely from Pass 1 and Pass 2's ball outputs are display-only (detect_events
# runs model=None), so turning the ball off breaks nothing while player detection
# is the focus — and it drops the per-frame motion/HSV ball detect + trajectory
# select + per-window Kalman/height/event reasoning (~10 ms/frame, ~11% of Pass 2).
# Set PASS2_BALL=1 to bring it back. Same env-wins-over-profile precedence.
_pass2_ball_env = os.getenv("PASS2_BALL")
if _pass2_ball_env is not None:
    PASS2_BALL_ENABLED = _pass2_ball_env.strip().lower() not in ("0", "false", "no", "")
elif _HW_PROFILE and _HW_PROFILE["pass2_ball"] is not None:
    PASS2_BALL_ENABLED = bool(_HW_PROFILE["pass2_ball"])
else:
    PASS2_BALL_ENABLED = False

# fp16 | fp32 for pose (OpenVINO export) + TrackNet inference; whether to try
# the OpenVINO GPU pose path at all. Both hardware-profile-only (no plain env
# var today) since they're per-GPU, not per-run, choices.
HW_PRECISION = _HW_PROFILE["precision"] if _HW_PROFILE else "fp16"
HW_OPENVINO_ENABLED = _HW_PROFILE["openvino"] if _HW_PROFILE else True

# Job timeout safeguard (jobs.py): a hung job used to sit in 'running'
# forever with zero output/error (observed once: ~22.8h, nothing). These
# bound how long any one job of a kind may run before jobs.py marks it
# 'error' and lets the queue move on — generous enough not to false-positive
# a real long Pass 2 run, bounded enough to catch a true hang. Override per
# kind if a real workload routinely needs more.
JOB_TIMEOUT_PASS1_S = int(os.getenv("JOB_TIMEOUT_PASS1_S", str(2 * 3600)))
JOB_TIMEOUT_PASS2_S = int(os.getenv("JOB_TIMEOUT_PASS2_S", str(3 * 3600)))
JOB_TIMEOUT_PASS2_RANGE_S = int(os.getenv("JOB_TIMEOUT_PASS2_RANGE_S", str(3600)))
JOB_TIMEOUT_CONTACTS_S = int(os.getenv("JOB_TIMEOUT_CONTACTS_S", str(1800)))
JOB_TIMEOUT_LEARN_S = int(os.getenv("JOB_TIMEOUT_LEARN_S", str(4 * 3600)))
JOB_TIMEOUT_DEFAULT_S = int(os.getenv("JOB_TIMEOUT_DEFAULT_S", str(3 * 3600)))

# EC2 self-stop toggle (self_stop.py / api/media.py): default True preserves
# today's behavior (stop the instance once the job queue empties). Flipped
# off during active testing so the instance doesn't disappear mid-session —
# see self_stop.get_enabled/set_enabled for the S3-synced local state this
# seeds.
SELF_STOP_ENABLED_DEFAULT = os.getenv("SELF_STOP_ENABLED_DEFAULT", "1").strip().lower() not in (
    "0", "false", "no", "")

# After Pass 1 finishes, keep the instance up this long so the user can pick
# rallies and trigger Pass 2 without paying the ~4 min cold-start. Applies
# when self-stop is deciding whether an "empty queue" is safe to stop on.
SELF_STOP_PASS1_GRACE_S = int(os.getenv("SELF_STOP_PASS1_GRACE_S", str(10 * 60)))

# After Pass 2 finishes, keep the instance up this long so the user can
# actually review clips and click "Generate coaching report" — that request
# is a plain synchronous API call, never a queued job, so nothing else in
# should_auto_stop's job-queue view knows to wait for it. Without this, the
# instance stops the instant the queue empties post-Pass-2, before the user
# ever gets a window to click the button. Only applies with the toggle ON
# (OFF is a real kill switch — see self_stop.py). Longer than the Pass 1
# grace: this gap includes actually watching/reviewing the clip, not just
# picking rallies.
SELF_STOP_COACHING_GRACE_S = int(os.getenv("SELF_STOP_COACHING_GRACE_S", str(20 * 60)))

# LLM configuration (OpenAI-compatible Chat Completions + optional Anthropic fallback).
# Runtime UI Settings stored in SQLite `llm_settings` override these defaults
# when set (non-empty); .env provides initial values when DB settings are unset.
DEFAULT_OPENAI_BASE_URL = "https://api.pgsgrove.com/v1"
DEFAULT_OPENAI_MODEL = "deepseek-v4.1-flash"
DEFAULT_OPENAI_MODELS = (
    "deepseek-v4.1-flash",
    "deepseek-v4.1-flash-1017",
    "mimo-v2.6-flash",
    "deepseek-v4-flash-0731",
    "glm-5.3-flash",
)


def parse_model_list(raw: str | None) -> list[str]:
    seen: list[str] = []
    for part in (raw or "").split(","):
        item = part.strip()
        if item and item not in seen:
            seen.append(item)
    return seen or list(DEFAULT_OPENAI_MODELS)


LLM_PROVIDER = os.getenv("LLM_PROVIDER", "auto").strip().lower() or "auto"
OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", DEFAULT_OPENAI_BASE_URL).strip() or DEFAULT_OPENAI_BASE_URL
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "").strip()
OPENAI_MODEL = os.getenv("OPENAI_MODEL", DEFAULT_OPENAI_MODEL).strip() or DEFAULT_OPENAI_MODEL
OPENAI_COACHING_MODEL = os.getenv("OPENAI_COACHING_MODEL", "").strip()
OPENAI_REPORT_MODEL = os.getenv("OPENAI_REPORT_MODEL", "").strip()
OPENAI_MODELS = parse_model_list(os.getenv("OPENAI_MODELS"))
OPENAI_VISION_ENABLED = os.getenv("OPENAI_VISION_ENABLED", "false").strip().lower() in (
    "1", "true", "yes", "on",
)
COACHING_LANGUAGE = os.getenv("COACHING_LANGUAGE", "vi").strip().lower() or "vi"

# Optional, explicit Gemini video review for rally outcomes. The key remains
# server-side; this feature is disabled until an operator configures it.
GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "").strip()
GEMINI_VIDEO_MODEL = os.getenv("GEMINI_VIDEO_MODEL", "gemini-3.8-flash").strip()
GEMINI_VIDEO_ENABLED = os.getenv("GEMINI_VIDEO_ENABLED", "false").strip().lower() in (
    "1", "true", "yes", "on",
)
GEMINI_VIDEO_MAX_SECONDS = max(30, min(900, int(os.getenv("GEMINI_VIDEO_MAX_SECONDS", "600"))))
GEMINI_VIDEO_MAX_BYTES = max(50_000_000, int(os.getenv("GEMINI_VIDEO_MAX_BYTES", str(2_000_000_000))))
GEMINI_REQUEST_TIMEOUT_MS = max(60_000, min(1_800_000, int(os.getenv("GEMINI_REQUEST_TIMEOUT_MS", "900000"))))
GEMINI_FILE_PROCESSING_TIMEOUT_S = max(180, min(1_800, int(os.getenv("GEMINI_FILE_PROCESSING_TIMEOUT_S", "900"))))
GEMINI_VIDEO_DAILY_CALLS_PER_USER = max(1, int(os.getenv("GEMINI_VIDEO_DAILY_CALLS_PER_USER", "3")))
GEMINI_VIDEO_DAILY_CALLS_PER_PROJECT = max(1, int(os.getenv("GEMINI_VIDEO_DAILY_CALLS_PER_PROJECT", "30")))

for _d in (DATA_DIR, VIDEO_DIR):
    _d.mkdir(parents=True, exist_ok=True)

if not JWT_SECRET_KEY and APP_ENV != "production":
    _jwt_secret_path = DATA_DIR / ".jwt_secret"
    try:
        JWT_SECRET_KEY = _jwt_secret_path.read_text(encoding="ascii").strip()
    except FileNotFoundError:
        JWT_SECRET_KEY = ""
    if len(JWT_SECRET_KEY) < 32:
        JWT_SECRET_KEY = secrets.token_urlsafe(48)
        _fd = os.open(_jwt_secret_path, os.O_CREAT | os.O_TRUNC | os.O_WRONLY, 0o600)
        with os.fdopen(_fd, "w", encoding="ascii") as _secret_file:
            _secret_file.write(JWT_SECRET_KEY)
