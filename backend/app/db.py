"""SQLite persistence. One connection per call site (SQLite + WAL handles
concurrent readers; writes are short). JSON-heavy columns keep the schema
flexible while staying storage-light — we persist parameters, labels,
discrepancies, notes and feature traces, never derived video."""
from __future__ import annotations

import json
import sqlite3
import time
import uuid
from typing import Any

from .config import DB_PATH

SCHEMA = """
CREATE TABLE IF NOT EXISTS admin_audit (
  id TEXT PRIMARY KEY,
  actor_id TEXT NOT NULL,
  action TEXT NOT NULL,
  target_id TEXT NOT NULL,
  reason TEXT NOT NULL,
  details_json TEXT NOT NULL DEFAULT '{}',
  created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_admin_audit_created ON admin_audit(created_at DESC);

CREATE TABLE IF NOT EXISTS users (
  id TEXT PRIMARY KEY,
  name TEXT NOT NULL,
  email TEXT NOT NULL UNIQUE COLLATE NOCASE,
  password_hash TEXT NOT NULL,
  role TEXT NOT NULL CHECK (role IN ('LEARNER','COACH','ADMIN')),
  status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active','disabled')),
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS videos (
  id TEXT PRIMARY KEY,
  filename TEXT NOT NULL,
  path TEXT NOT NULL,
  fps REAL, width INTEGER, height INTEGER, frame_count INTEGER,
  uploaded_at REAL NOT NULL,
  calibration_id TEXT,              -- clip-local override; NULL = use global
  learned_params_version INTEGER    -- version snapshot used at processing time
);

CREATE TABLE IF NOT EXISTS jobs (
  id TEXT PRIMARY KEY,
  video_id TEXT NOT NULL,
  kind TEXT NOT NULL,               -- pass1 | pass2 | contacts | learn | score_analysis_*;
                                     -- also per-selection dynamic values
                                     -- 'pass2_range_<selection_id>' (see
                                     -- pipeline._build_do_pass2_range)
  status TEXT NOT NULL,             -- 'queued' | 'running' | 'done' | 'error'
  progress REAL DEFAULT 0,
  message TEXT DEFAULT '',
  created_at REAL NOT NULL,
  updated_at REAL NOT NULL
);

-- Durable Gemini review cache and usage accounting. The API key is never
-- persisted. The usage log enforces the shared project and per-user budgets.
CREATE TABLE IF NOT EXISTS gemini_score_analyses (
  video_id TEXT NOT NULL,
  scope TEXT NOT NULL CHECK (scope IN ('pilot','full')),
  status TEXT NOT NULL,
  model TEXT NOT NULL,
  prompt_version TEXT NOT NULL DEFAULT 'pickleball-rally-review-v1',
  job_id TEXT,
  result_json TEXT,
  usage_json TEXT,
  error_code TEXT,
  requested_by TEXT,
  updated_at REAL NOT NULL,
  PRIMARY KEY (video_id, scope)
);
CREATE TABLE IF NOT EXISTS gemini_video_usage (
  id TEXT PRIMARY KEY,
  video_id TEXT NOT NULL,
  user_id TEXT NOT NULL,
  scope TEXT NOT NULL,
  model TEXT NOT NULL,
  prompt_tokens INTEGER,
  output_tokens INTEGER,
  created_at REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_gemini_usage_user_time
  ON gemini_video_usage(user_id, created_at DESC);
CREATE TABLE IF NOT EXISTS gemini_score_reviews (
  video_id TEXT NOT NULL,
  rally_id TEXT NOT NULL,
  winner_team TEXT NOT NULL CHECK (winner_team IN ('team_a','team_b')),
  reviewed_by TEXT NOT NULL,
  updated_at REAL NOT NULL,
  PRIMARY KEY (video_id, rally_id)
);
CREATE TABLE IF NOT EXISTS coverage_region_reviews (
  video_id TEXT NOT NULL,
  start_frame INTEGER NOT NULL,
  end_frame INTEGER NOT NULL,
  classification TEXT NOT NULL CHECK (classification IN ('play','non_play')),
  confirmed_shots INTEGER NOT NULL DEFAULT 0 CHECK (confirmed_shots >= 0),
  note TEXT NOT NULL DEFAULT '',
  updated_at REAL NOT NULL,
  PRIMARY KEY (video_id, start_frame, end_frame)
);
CREATE TABLE IF NOT EXISTS shot_event_reviews (
  video_id TEXT NOT NULL,
  snapshot TEXT NOT NULL,
  event_id TEXT NOT NULL,
  frame INTEGER,
  rally_id TEXT,
  verdict TEXT NOT NULL CHECK (verdict IN ('confirmed','rejected','added')),
  note TEXT NOT NULL DEFAULT '',
  reviewed_by TEXT NOT NULL,
  updated_at REAL NOT NULL,
  PRIMARY KEY (video_id, snapshot, event_id)
);
CREATE TABLE IF NOT EXISTS shot_review_completions (
  video_id TEXT NOT NULL,
  snapshot TEXT NOT NULL,
  timeline_complete INTEGER NOT NULL CHECK (timeline_complete IN (0,1)),
  reviewed_by TEXT NOT NULL,
  updated_at REAL NOT NULL,
  PRIMARY KEY (video_id, snapshot)
);
CREATE TABLE IF NOT EXISTS pickleball_score_settings (
  video_id TEXT PRIMARY KEY,
  mode TEXT NOT NULL CHECK (mode IN ('side_out','rally')),
  starting_server TEXT CHECK (starting_server IN ('team_a','team_b')),
  server_number INTEGER NOT NULL DEFAULT 2 CHECK (server_number IN (1,2)),
  start_score_a INTEGER NOT NULL DEFAULT 0,
  start_score_b INTEGER NOT NULL DEFAULT 0,
  updated_by TEXT NOT NULL,
  updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS rally_labels (
  id TEXT PRIMARY KEY,
  video_id TEXT NOT NULL,
  source TEXT NOT NULL,             -- 'human' | 'pass1' | 'pass2'
  start_frame INTEGER NOT NULL,
  end_frame INTEGER NOT NULL,
  meta TEXT DEFAULT '{}'            -- e.g. terminal event type, confidence
);

CREATE TABLE IF NOT EXISTS overlays (
  video_id TEXT NOT NULL,
  source TEXT NOT NULL,             -- 'pass1' | 'pass2'
  chunk_index INTEGER NOT NULL,     -- frames are chunked to keep rows small
  payload TEXT NOT NULL,            -- JSON: per-frame players/ball/events
  PRIMARY KEY (video_id, source, chunk_index)
);

CREATE TABLE IF NOT EXISTS calibrations (
  id TEXT PRIMARY KEY,
  scope TEXT NOT NULL,              -- 'global' | 'clip_local'
  video_id TEXT,                    -- set when clip_local
  corner_points TEXT NOT NULL,      -- JSON [{name, x, y}]
  homography TEXT NOT NULL,         -- JSON 3x3 (image -> court metres)
  focal_px REAL,                    -- estimated focal length, for ball depth
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS learned_params (
  version INTEGER PRIMARY KEY AUTOINCREMENT,
  params TEXT NOT NULL,             -- JSON dict of tunables
  origin TEXT NOT NULL,             -- 'default' | 'report:<id>' | 'manual'
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS user_notes (
  id TEXT PRIMARY KEY,
  video_id TEXT NOT NULL,
  text TEXT NOT NULL,
  source TEXT NOT NULL,             -- 'typed' | 'voice'
  scope TEXT NOT NULL,              -- 'global' | 'clip_local'
  video_time REAL,                  -- optional timestamp the note refers to
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS discrepancies (
  id TEXT PRIMARY KEY,
  video_id TEXT NOT NULL,
  report_id TEXT NOT NULL,
  human_rally TEXT,                 -- JSON {start_frame,end_frame} or NULL
  ai_rally TEXT,                    -- JSON {start_frame,end_frame} or NULL
  type TEXT NOT NULL,               -- 'boundary_drift' | 'missed' | 'extra'
  temporal_iou REAL,
  start_error INTEGER,              -- frames (ai - human); NULL if missed/extra
  end_error INTEGER,
  feature_trace TEXT                -- JSON per-frame trace around boundaries
);

CREATE TABLE IF NOT EXISTS reports (
  id TEXT PRIMARY KEY,
  video_id TEXT NOT NULL,
  ai_source TEXT NOT NULL,          -- which pass was compared
  summary TEXT NOT NULL,            -- JSON metrics summary
  llm_report TEXT,                  -- markdown from Anthropic (NULL if no key)
  llm_suggestions TEXT,             -- JSON structured param suggestions
  applied_params_version INTEGER,   -- LearnedParams version created from this
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS ball_corrections (
  id TEXT PRIMARY KEY,
  video_id TEXT NOT NULL,
  frame INTEGER NOT NULL,
  x REAL NOT NULL, y REAL NOT NULL,
  scope TEXT NOT NULL DEFAULT 'clip_local',
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS ball_tracks (
  video_id TEXT PRIMARY KEY,         -- one external ball track per clip (latest wins)
  payload TEXT NOT NULL,             -- JSON {frame: [x, y, diameter|null, confidence]} in full-res px
  source TEXT,                       -- which external tracker produced it (e.g. 'mti_v1')
  n_frames INTEGER,
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS window_grades (
  id TEXT PRIMARY KEY,
  video_id TEXT NOT NULL,
  pass1_start_frame INTEGER NOT NULL, -- the graded Pass 1 window span; grades key
  pass1_end_frame INTEGER NOT NULL,   -- on the span, NOT pass1_window_id (re-minted
                                      -- every Pass 1 run), re-associated by IoU
  ai_verdict TEXT,                    -- 'rally'|'rejected' snapshot at grade time
  ai_rejection_reason TEXT,           -- 'no_serve'|'low_live_ratio'|'too_short'|NULL
  serve_gate_score REAL,              -- snapshot, for the recommendation sweep
  human_verdict TEXT NOT NULL,        -- 'keep' | 'drop' (human judgment, not "AI ok")
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS pending_changes (
  id TEXT PRIMARY KEY,
  video_id TEXT,                    -- clip that triggered it (context)
  param TEXT NOT NULL,
  from_value REAL,
  to_value REAL NOT NULL,
  risk TEXT NOT NULL,               -- 'medium' (low-risk auto-applies, never queued)
  rationale TEXT,
  evidence TEXT,                    -- JSON (evidence_n, harness before/after once decided)
  status TEXT NOT NULL,             -- 'pending'|'approved'|'rejected'|'rejected_by_harness'|'superseded'
  created_at REAL NOT NULL,
  decided_at REAL
);

CREATE TABLE IF NOT EXISTS param_eval (
  id TEXT PRIMARY KEY,
  version INTEGER,                  -- learned_params version this scores (NULL = rejected candidate)
  scope TEXT NOT NULL,              -- 'baseline'|'auto:label'|'approved'|'manual'
  mean_abs_start_err REAL,
  mean_abs_end_err REAL,
  match_rate REAL,
  n_clips INTEGER,
  n_matched INTEGER,
  n_extra INTEGER,
  applied INTEGER NOT NULL,         -- 1 = committed version, 0 = rejected candidate
  detail TEXT,                      -- JSON (before/after metrics, proposal, trigger)
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS contact_events (
  contact_id TEXT PRIMARY KEY,
  video_id TEXT NOT NULL,
  rally_id TEXT NOT NULL,
  frame_idx INTEGER NOT NULL,
  timestamp_s REAL NOT NULL,
  player_id INTEGER NOT NULL,
  team TEXT NOT NULL,               -- 'near' | 'far'
  court_x REAL, court_y REAL,
  shot_side TEXT,                   -- 'left' | 'right'
  hand_speed_peak REAL,
  confidence REAL,
  is_serve INTEGER NOT NULL DEFAULT 0
);

CREATE TABLE IF NOT EXISTS coaching_reports (
  video_id TEXT PRIMARY KEY,        -- one report per video (latest wins, regenerate on request)
  tips_json TEXT NOT NULL,          -- JSON [{contact_id, frame, timestamp_s, category, tip, tone}]
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS tip_feedback (
  video_id TEXT NOT NULL,
  contact_id TEXT NOT NULL,
  rating INTEGER NOT NULL,          -- 1 = helpful, -1 = not helpful
  category TEXT,
  tone TEXT,
  tip_text TEXT,
  created_at REAL NOT NULL,
  PRIMARY KEY (video_id, contact_id)
);

CREATE TABLE IF NOT EXISTS coaching_selections (
  id TEXT PRIMARY KEY,
  video_id TEXT NOT NULL,
  start_frame INTEGER NOT NULL,
  end_frame INTEGER NOT NULL,
  source TEXT NOT NULL,             -- 'pass1_accepted' | 'user_drawn'
  status TEXT NOT NULL,             -- 'pending' | 'processing' | 'ready' | 'failed'
  rally_label_id TEXT,              -- FK to rally_labels.id, set only when source='pass1_accepted'
  overlay_source TEXT,              -- overlays.source string holding this range's Pass 2 output
  error_message TEXT,               -- set when status='failed'
  created_at REAL NOT NULL
);

-- Expert ground-truth labels on coaching moments — the calibration baseline
-- for frame_metrics' spike thresholds. Distinct from tip_feedback above:
-- that rates TIP COPY (one binary per surfaced tip, so it can never say
-- whether an UNSURFACED moment was actually bad); this rates the PLAY
-- itself over a frame span, including moments the detector never flagged.
--
-- source='spike'    a detected spike the expert reviewed (spike_id set) —
--                   yields true/false positives.
-- source='freeform' a span the expert marked while scrubbing, independent of
--                   detection — the ONLY way to measure what the detector
--                   MISSES (false negatives), which is the whole point.
--
-- metric is the expert's attribution ('knee_bend_deg', ...) when they can name
-- one, NULL when the moment is simply bad without a single clean cause.
CREATE TABLE IF NOT EXISTS coaching_marks (
  id TEXT PRIMARY KEY,
  video_id TEXT NOT NULL,
  rally_id TEXT,                    -- NULL on freeform marks outside a known rally
  player_id INTEGER NOT NULL,
  focus TEXT NOT NULL,              -- 'form' | 'positioning'
  start_frame INTEGER NOT NULL,
  end_frame INTEGER NOT NULL,
  verdict TEXT NOT NULL,            -- 'bad' | 'fine' | 'good'
  metric TEXT,
  note TEXT,
  source TEXT NOT NULL,             -- 'spike' | 'freeform'
  spike_id TEXT,                    -- frame_metrics spike id when source='spike'
  created_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS model_registry (
  version INTEGER PRIMARY KEY AUTOINCREMENT,
  kind TEXT NOT NULL,               -- 'rally_end' | 'serve_start' | 'tracknet'
  path TEXT NOT NULL,               -- data/models/<kind>/v<version>.pt
  status TEXT NOT NULL,             -- 'shadow' | 'live' | 'rejected' | 'archived'
  metrics TEXT,                     -- JSON held-out metrics (vs incumbent)
  parent_version INTEGER,
  trained_on TEXT,                  -- JSON {video_ids, n_windows, n_clips, label_hash}
  origin TEXT NOT NULL,             -- 'manual_cli' | 'auto_trigger'
  created_at REAL NOT NULL,
  promoted_at REAL
);

-- Single-row runtime AI/LLM configuration saved from the Settings page.
-- Null/empty values fall back to .env defaults via llm_client.get_effective_llm_config().
CREATE TABLE IF NOT EXISTS llm_settings (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  provider TEXT NOT NULL DEFAULT 'auto',
  base_url TEXT NOT NULL DEFAULT 'https://api.pgsgrove.com/v1',
  api_key TEXT,
  model TEXT NOT NULL DEFAULT 'deepseek-v4.1-flash',
  coaching_model TEXT,
  report_model TEXT,
  vision_enabled INTEGER NOT NULL DEFAULT 0,
  language TEXT NOT NULL DEFAULT 'vi',
  allowed_models_json TEXT,
  updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS user_profile (
  id INTEGER PRIMARY KEY CHECK (id = 1),
  display_name TEXT NOT NULL DEFAULT 'Vận Động Viên PickleIQ',
  club TEXT NOT NULL DEFAULT 'CLB Pickleball Local',
  dominant_hand TEXT NOT NULL DEFAULT 'right',
  skill_level TEXT NOT NULL DEFAULT 'DUPR 3.5+',
  preferred_mode TEXT NOT NULL DEFAULT 'doubles',
  bio TEXT NOT NULL DEFAULT '',
  updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS account_profiles (
  user_id TEXT PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
  display_name TEXT NOT NULL DEFAULT 'Vận Động Viên PickleIQ',
  club TEXT NOT NULL DEFAULT 'CLB Pickleball Local',
  dominant_hand TEXT NOT NULL DEFAULT 'right',
  skill_level TEXT NOT NULL DEFAULT 'DUPR 3.5+',
  preferred_mode TEXT NOT NULL DEFAULT 'doubles',
  bio TEXT NOT NULL DEFAULT '',
  updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS player_identity_confirmations (
  video_id TEXT PRIMARY KEY REFERENCES videos(id) ON DELETE CASCADE,
  status TEXT NOT NULL CHECK (status IN ('pending','confirmed')),
  reference_frame INTEGER,
  players_json TEXT,
  updated_at REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS player_identity_profiles (
  video_id TEXT PRIMARY KEY REFERENCES videos(id) ON DELETE CASCADE,
  status TEXT NOT NULL CHECK (status IN ('collecting','ready','uncertain')),
  reference_frame INTEGER,
  match_type TEXT,
  players_json TEXT NOT NULL DEFAULT '[]',
  quality_json TEXT NOT NULL DEFAULT '{}',
  algorithm_version TEXT NOT NULL,
  updated_at REAL NOT NULL
);
"""

# Columns added after the initial schema shipped. executescript won't ALTER an
# existing table, so add them idempotently on startup.
_ADDED_COLUMNS = [
    ("users", "auth_version", "INTEGER NOT NULL DEFAULT 0"),
    ("videos", "last_labels_hash", "TEXT"),
    ("videos", "model_versions", "TEXT"),
    ("videos", "match_type", "TEXT"),  # 'singles' | 'doubles' | NULL (unset)
    # 'form' | 'positioning' | NULL (unset = form). Which metric family the
    # coaching report evaluates — see rallyanalysis/coaching.resolve_focus.
    ("videos", "coaching_focus", "TEXT"),
    ("videos", "s3_key", "TEXT"),      # set when STORAGE_BACKEND=s3; NULL in local mode
    ("videos", "user_id", "TEXT NOT NULL DEFAULT 'legacy'"),
    ("gemini_score_analyses", "prompt_version", "TEXT NOT NULL DEFAULT 'pickleball-rally-review-v1'"),
    # Ground-truth ball-event marks (viewer marking mode). NULL event_type =
    # legacy row = plain position mark. in_out is the human's call on a bounce;
    # in_out_suggested is what the homography said at save time; disagree=1
    # rows flag likely calibration error near lines.
    ("ball_corrections", "event_type", "TEXT"),
    ("ball_corrections", "court_x", "REAL"),
    ("ball_corrections", "court_y", "REAL"),
    ("ball_corrections", "in_out", "TEXT"),
    ("ball_corrections", "in_out_suggested", "TEXT"),
    ("ball_corrections", "disagree", "INTEGER DEFAULT 0"),
    # NULL = current/trustworthy; otherwise a short machine-readable reason a
    # report predates a data-accuracy fix and shouldn't be acted on as-is
    # without regenerating (e.g. "generated_before_confidence_fix" — see the
    # backfill in init_db below). TEXT rather than a single-purpose boolean so
    # a future different staleness reason doesn't need its own new column.
    ("coaching_reports", "stale_reason", "TEXT"),
    # JSON [{player_id, player_label, theme}] — one per-player session theme
    # from the same single coaching LLM call as tips_json. NULL/absent on
    # reports generated before themes existed (rendered as "no theme", never
    # backfilled — regenerating the report is the upgrade path). Superseded by
    # general_json on new reports; kept so legacy reports still render.
    ("coaching_reports", "themes_json", "TEXT"),
    # Which metric family this report was generated under ('form' |
    # 'positioning'); NULL on reports that predate selectable focus (= form).
    ("coaching_reports", "focus", "TEXT"),
    # JSON [{player_id, player_label, summary, takeaways}] — per-player
    # general feedback (one-sentence summary + 3-4 takeaway bullets) from
    # the same single LLM call. Replaces themes_json on new reports; NULL on
    # older ones. Rows predating this shape carry {praise, improve} instead
    # (see coaching.get_report's legacy-shape handling) — never re-migrated
    # in place, regenerating the report is the upgrade path.
    ("coaching_reports", "general_json", "TEXT"),
    # JSON {player_id: jpeg_b64} — one representative photo per player (see
    # keyframes.extract_identity_photos), so the UI can show who's who
    # instead of an unlabeled seat number. NULL on reports generated before
    # this existed, or when extraction wasn't possible for that video.
    ("coaching_reports", "player_photos_json", "TEXT"),
]

STALE_BEFORE_CONFIDENCE_FIX = "generated_before_confidence_fix"


def connect() -> sqlite3.Connection:
    con = sqlite3.connect(DB_PATH, timeout=30)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA journal_mode=WAL")
    con.execute("PRAGMA foreign_keys=ON")
    return con


def init_db() -> None:
    with connect() as con:
        users_exist = con.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='users'").fetchone()
        if users_exist and 'auth_version' not in {r['name'] for r in con.execute('PRAGMA table_info(users)')}:
            backup_path = DB_PATH.with_name(f'{DB_PATH.stem}.pre-admin-{time.time_ns()}{DB_PATH.suffix}')
            with sqlite3.connect(backup_path) as target:
                con.backup(target)
        video_table = con.execute(
            "SELECT 1 FROM sqlite_master WHERE type='table' AND name='videos'"
        ).fetchone()
        if video_table:
            video_columns = {r["name"] for r in con.execute("PRAGMA table_info(videos)")}
            if "user_id" not in video_columns:
                backup_path = DB_PATH.with_name(
                    f"{DB_PATH.stem}.pre-auth-{time.time_ns()}{DB_PATH.suffix}"
                )
                target = sqlite3.connect(backup_path)
                try:
                    con.backup(target)
                finally:
                    target.close()
        con.executescript(SCHEMA)
        for table, col, coltype in _ADDED_COLUMNS:
            have = {r["name"] for r in con.execute(f"PRAGMA table_info({table})")}
            if col not in have:
                con.execute(f"ALTER TABLE {table} ADD COLUMN {col} {coltype}")
                if (table, col) == ("coaching_reports", "stale_reason"):
                    # One-time backfill, the moment this column is created:
                    # every row that already exists was necessarily built by
                    # the pre-fix coaching.py (the fix can't have produced a
                    # row before its own migration ran), so it may contain
                    # fabricated-neutral feature values silently reported as
                    # "in range". Only runs inside this one-shot ADD COLUMN
                    # branch, so reports saved after this point (stale_reason
                    # set explicitly by save_report) are never touched again.
                    con.execute(
                        "UPDATE coaching_reports SET stale_reason=? WHERE stale_reason IS NULL",
                        (STALE_BEFORE_CONFIDENCE_FIX,))
        con.execute("CREATE INDEX IF NOT EXISTS idx_videos_user_uploaded ON videos(user_id, uploaded_at DESC)")
        # coaching_reports moved from one aggregate narrative to per-shot tips
        # (tips_json) — it's a regeneratable cache, not source data, so drop
        # and recreate on the old schema rather than migrate columns.
        cols = {r["name"] for r in con.execute("PRAGMA table_info(coaching_reports)")}
        if cols and "tips_json" not in cols:
            con.execute("DROP TABLE coaching_reports")
            con.executescript(SCHEMA)


# Every table that keys off video_id via a NOT NULL column — no FK cascade
# is declared (see SCHEMA above), so a video delete has to clear each of
# these explicitly. Single source of truth for that list: it used to live
# inline in api/media.py's delete_video and drifted out of sync with the
# schema twice (coaching_selections, coaching_marks both went live without
# ever being added here) — a video "deleted" from the UI kept orphaned rows
# in both until this got centralized. cloud_ingest.py's kill-request handler
# (the EC2-worker-side half of a delete) uses this same list for the same
# reason: one place decides what "belongs to a video," not two lists that
# can silently disagree. Tables with only a nullable/contextual video_id
# (pending_changes, calibrations' clip-local rows) are deliberately excluded
# — those rows don't exclusively belong to one video the way these do.
VIDEO_SCOPED_TABLES = (
    "jobs", "rally_labels", "overlays", "calibrations", "user_notes",
    "discrepancies", "reports", "ball_corrections", "ball_tracks",
    "window_grades", "contact_events", "coaching_reports",
    "coaching_selections", "coaching_marks", "tip_feedback",
    "player_identity_confirmations",
    "player_identity_profiles",
    "gemini_score_analyses", "gemini_score_reviews", "coverage_region_reviews",
    "shot_event_reviews", "shot_review_completions",
    "pickleball_score_settings",
)


def delete_video_rows(video_id: str, con: sqlite3.Connection | None = None) -> None:
    """Deletes every row keyed to this video across VIDEO_SCOPED_TABLES, plus
    the videos row itself. Pass an open connection to fold this into a
    caller's own transaction; opens/commits its own otherwise."""
    def _run(c: sqlite3.Connection) -> None:
        for table in VIDEO_SCOPED_TABLES:
            c.execute(f"DELETE FROM {table} WHERE video_id=?", (video_id,))
        c.execute("DELETE FROM videos WHERE id=?", (video_id,))

    if con is not None:
        _run(con)
    else:
        with connect() as con:
            _run(con)


def new_id() -> str:
    return uuid.uuid4().hex


def now() -> float:
    return time.time()


def rows_to_dicts(rows: list[sqlite3.Row]) -> list[dict[str, Any]]:
    return [dict(r) for r in rows]


def loads(s: str | None, default: Any = None) -> Any:
    if s is None:
        return default
    return json.loads(s)


def dumps(v: Any) -> str:
    return json.dumps(v, separators=(",", ":"))
