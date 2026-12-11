"""Read-only player occupancy from measured Pass 2 coordinates, never boxes."""
from __future__ import annotations

import hashlib
import json
import math
from collections import Counter, OrderedDict
from threading import Lock

from .. import db
from ..cv.court import COURT_W, COURT_L, NET_Y, KITCHEN
from .shot_context import zone_for_court_y

SCHEMA = 1
BIN = .5
BUFFER = 2.
COLS = math.ceil((COURT_W + 2 * BUFFER) / BIN)
ROWS = math.ceil((COURT_L + 2 * BUFFER) / BIN)
# Reject implausible one-frame leaps, not legitimate positions beyond a line.
MAX_SPEED_MPS = 12.
SOURCES = {'full_frame', 'far_roi', 'player_roi'}
_cache: OrderedDict = OrderedDict()
_lock = Lock()


class _ContextReader:
    def __init__(self, entries):
        self.entries = entries

    def read_range(self, start, end):
        return [e for e in self.entries if start <= e['f'] <= end]


def intervals_for(records, labels, entries, fps):
    """Same trim/review primitives as /refined, without its write/self-heal path."""
    from .active_play import trim_active_play_spans_with_ball_end, is_supported_rally_span
    from .refined_bounds import record_frame_limits, adjust_record_spans
    from .reviewed_spans import apply_reviews
    drawn = {r['id'] for r in labels if db.loads(r.get('meta'), {}).get('user_drawn')}
    limits = record_frame_limits(records, fps, drawn)
    spans = []
    for i, rec in enumerate(records):
        if (rec.get('verdict') != 'rally' or rec.get('refined_start_frame') is None
                or rec.get('refined_end_frame') is None):
            continue
        a, b = limits[i]
        sample = [e for e in entries if a <= e['f'] <= b]
        score = None if rec.get('pass1_window_id') in drawn else (rec.get('confidence') or {}).get('mean_p_live')
        trimmed = trim_active_play_spans_with_ball_end(sample, a, b, fps)
        if rec.get('pass1_window_id') not in drawn:
            trimmed = adjust_record_spans(rec,trimmed,fps)
        for start, end, ball_end in trimmed:
            if is_supported_rally_span(sample, start, end, fps, score):
                spans.append(dict(window_id=rec['pass1_window_id'], start_frame=start,
                                  end_frame=end, ball_end_frame=ball_end, player_end_frame=end))
    reviewed = apply_reviews(spans, labels, context_reader=_ContextReader(entries))
    if records:
        return [(s['start_frame'], s['ball_end_frame']) for s in reviewed]
    # Legacy explicitly accepted labels; never resurrect coarse Pass 1 windows.
    accepted = [r for r in labels if r.get('source') in ('human', 'pass2')]
    return [(r['start_frame'], r['end_frame']) for r in accepted]


def merge_intervals(intervals):
    merged = []
    for a, b in sorted(intervals):
        if b < a:
            continue
        if merged and a <= merged[-1][1] + 1:
            merged[-1][1] = max(b, merged[-1][1])
        else:
            merged.append([a, b])
    return merged


def aggregate(entries, intervals, fps, player_count=4):
    """Every unique observed player/frame contributes exactly 1/fps seconds."""
    if not math.isfinite(fps) or fps <= 0:
        raise ValueError('Invalid video FPS')
    intervals = merge_intervals(intervals)
    expected_frames = sum(b-a+1 for a, b in intervals)
    grids = {pid: Counter() for pid in range(1, player_count+1)}
    zones = {pid: Counter() for pid in grids}
    excluded = {pid: Counter() for pid in grids}
    previous = {}
    seen = set()
    span_index = 0
    for e in sorted(entries, key=lambda e: e.get('f', -1)):
        f = e.get('f')
        if type(f) is not int:
            continue
        while span_index < len(intervals) and intervals[span_index][1] < f:
            span_index += 1
            previous.clear()
        if span_index >= len(intervals):
            break
        if f < intervals[span_index][0]:
            continue
        for p in e.get('players', []):
            pid = p.get('id')
            if type(pid) is not int or pid not in grids:
                continue
            if (pid, f) in seen:
                excluded[pid]['duplicate'] += 1
                continue
            # Legacy measured players predate provenance/confidence fields.
            if p.get('id_ambiguous') or p.get('observation_source', 'full_frame') not in SOURCES:
                excluded[pid]['uncertain_source'] += 1
                continue
            xy = p.get('cxy')
            if (not isinstance(xy, (list, tuple)) or len(xy) != 2
                    or not all(type(v) in (int, float) and math.isfinite(v) for v in xy)):
                excluded[pid]['missing_coordinate'] += 1
                continue
            confidence = p.get('detection_confidence')
            if confidence is not None and (not isinstance(confidence, (int, float))
                                           or not math.isfinite(confidence) or confidence < .25):
                excluded[pid]['low_confidence'] += 1
                continue
            x, y = xy
            if not (-BUFFER <= x <= COURT_W+BUFFER and -BUFFER <= y <= COURT_L+BUFFER):
                excluded[pid]['outside_buffer'] += 1
                continue
            last = previous.get(pid)
            # Only adjacent measured frames can establish a jump. A gap starts
            # a new measurement; it never contributes interpolated dwell time.
            previous[pid] = (f, x, y)
            if last and f == last[0]+1 and math.hypot(x-last[1], y-last[2]) * fps > MAX_SPEED_MPS:
                excluded[pid]['position_jump'] += 1
                continue
            seen.add((pid, f))
            col, row = int((x+BUFFER)/BIN), int((y+BUFFER)/BIN)
            grids[pid][(col, row)] += 1
            zone = zone_for_court_y(y) if 0 <= x <= COURT_W and 0 <= y <= COURT_L else 'outside'
            zones[pid][zone] += 1
    players = []
    for pid, grid in grids.items():
        count = sum(grid.values())
        players.append(dict(playerId=pid, bins=[[c, r, round(n/fps, 6)] for (c, r), n in sorted(grid.items())],
                            observedSeconds=round(count/fps, 6),
                            coverage=round(count/expected_frames, 6) if expected_frames else 0,
                            zoneSeconds={z: round(zones[pid][z]/fps, 6) for z in ('kitchen', 'midcourt', 'backcourt', 'outside')},
                            excludedCounts=dict(excluded[pid])))
    return dict(schemaVersion=SCHEMA, status='ready' if any(p['bins'] for p in players) else 'no_data',
                coordinateSystem='camera_far_left_metres', fps=fps,
                court=dict(width=COURT_W, length=COURT_L, netY=NET_Y, kitchen=KITCHEN),
                grid=dict(minX=-BUFFER, minY=-BUFFER, cols=COLS, rows=ROWS, binSizeMeters=BIN),
                intervals=intervals, expectedSeconds=round(expected_frames/fps, 6),
                intervalBasis='estimated_active_play', players=players,
                maxBinSeconds=max((cell[2] for p in players for cell in p['bins']), default=0))


def _snapshot(video_id):
    from ..refine.config import load_config, override_path
    from ..refine.refine import resolve_path
    path = resolve_path(load_config(override_path()).out_dir) / f'{video_id}.json'
    raw = path.read_bytes() if path.exists() else b''
    with db.connect() as con:
        con.execute('BEGIN')
        video = con.execute('SELECT * FROM videos WHERE id=?', (video_id,)).fetchone()
        if video is None:
            raise LookupError('Video not found')
        video = dict(video)
        rows = con.execute("SELECT payload FROM overlays WHERE video_id=? AND source='pass2' ORDER BY chunk_index", (video_id,)).fetchall()
        labels = [dict(r) for r in con.execute('SELECT * FROM rally_labels WHERE video_id=? ORDER BY start_frame,id', (video_id,))]
        job = con.execute("SELECT status FROM jobs WHERE video_id=? AND kind='pass2' ORDER BY created_at DESC LIMIT 1", (video_id,)).fetchone()
    digest = hashlib.sha256(raw + db.dumps([video, labels, dict(job) if job else None]).encode())
    payloads = [r['payload'] for r in rows]
    for payload in payloads:
        digest.update(payload.encode())
    return video, labels, payloads, raw, job, digest.hexdigest()


def get_heatmap(video_id, start_frame=None, end_frame=None):
    video, labels, payloads, raw, job, revision = _snapshot(video_id)
    total = int(video.get('frame_count') or 0)
    if (start_frame is None) != (end_frame is None):
        raise ValueError('start_frame and end_frame are required together')
    if start_frame is not None and not 0 <= start_frame <= end_frame < total:
        raise ValueError('Invalid frame range for this video')
    key = (video_id, revision, start_frame, end_frame)
    with _lock:
        if key in _cache:
            _cache.move_to_end(key)
            return _cache[key]
    fps = float(video.get('fps') or 30)
    data = json.loads(raw) if raw else {}
    pending = bool(data.get('partial')) or bool(job and job['status'] in ('running', 'queued'))
    entries = [e for payload in payloads for e in db.loads(payload, [])] if not pending else []
    entries.sort(key=lambda e: e['f'])
    p1 = [r for r in labels if r['source'] == 'pass1']
    records = data.get('records') or []
    intervals = intervals_for(records, p1 if records else labels, entries, fps) if not pending else []
    low, high = (start_frame, end_frame) if start_frame is not None else (0, total-1)
    intervals = [(max(a, low), min(b, high)) for a, b in intervals if max(a, low) <= min(b, high)]
    result = aggregate(entries, intervals, fps, 2 if video.get('match_type') == 'singles' else 4)
    result['sourceRevision'] = revision
    if pending:
        result['status'] = 'processing'
    # Immutable response values only. No cache of heavyweight pose/frame JSON.
    with _lock:
        _cache[key] = result
        _cache.move_to_end(key)
        while len(_cache) > 8:
            _cache.popitem(last=False)
    return result
