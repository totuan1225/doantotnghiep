"""Stage an identity repair on a SQLite snapshot, then publish one clip atomically.

This is an offline maintenance operation, never a bypass in the public PUT API.
The source fingerprint prevents publishing over results changed during review.
"""
from __future__ import annotations

import hashlib
import json
import sqlite3
from pathlib import Path

from . import db

RESULT_TABLES = ('overlays', 'contact_events', 'coaching_reports', 'player_identity_confirmations', 'player_identity_profiles')
INPUT_TABLES = RESULT_TABLES + ('videos', 'jobs', 'rally_labels', 'coaching_selections', 'coaching_marks', 'tip_feedback')
ALGORITHM_VERSION = 'physical-player-v15-kit-individuals'


def _observations_from_snapshot(before: Path, cached: Path, video_id: str):
    """Restore measured poses only from the same media/calibration/frame data."""
    def read(path):
        with sqlite3.connect(f'file:{path.resolve().as_posix()}?mode=ro',uri=True) as con:
            video=con.execute('SELECT * FROM videos WHERE id=?',(video_id,)).fetchone()
            calibration=sorted(con.execute("SELECT * FROM calibrations WHERE video_id=? OR scope='global'",(video_id,)).fetchall())
            entries={e['f']:e for row in con.execute(
                "SELECT payload FROM overlays WHERE video_id=? AND source='pass2'",(video_id,))
                     for e in json.loads(row[0])}
        return video,calibration,entries
    video,calibration,current=read(before)
    old_video,old_calibration,old=read(cached)
    fields=('f','ball','world','evt','ball_visual','obs','interp')
    if (video is None or video!=old_video or calibration!=old_calibration or current.keys()!=old.keys()
            or any({k:e[k] for k in fields if k in e}!={k:old[f][k] for k in fields if k in old[f]}
                   for f,e in current.items())):
        raise ValueError('Observation snapshot does not match video, calibration and ball frames')
    poses={f:e.get('players',[])+e.get('unidentified_players',[]) for f,e in old.items()}
    digest=hashlib.sha256(json.dumps(poses,sort_keys=True).encode()).hexdigest()
    return poses,dict(frames=len(poses),pose_digest=digest,snapshot=str(cached.resolve()))


def fingerprint(con, video_id: str) -> str:
    digest = hashlib.sha256()
    for table in INPUT_TABLES:
        if table == 'player_identity_profiles' and not con.execute("SELECT 1 FROM sqlite_master WHERE name=?",(table,)).fetchone():
            continue
        key = 'id' if table == 'videos' else 'video_id'
        rows = sorted(json.dumps(tuple(r), ensure_ascii=True) for r in con.execute(
            f'SELECT * FROM {table} WHERE {key}=?', (video_id,)))
        if table == 'player_identity_profiles' and not rows:
            continue  # Empty additive table keeps old snapshot fingerprints valid.
        digest.update(json.dumps([table, rows]).encode())
    return digest.hexdigest()


def snapshot(source: Path, target: Path):
    if source.resolve() == target.resolve() or target.exists():
        raise ValueError('Snapshot destination must be a new file')
    target.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(f'file:{source.as_posix()}?mode=ro', uri=True) as src:
        with sqlite3.connect(target) as dst:
            src.backup(dst)


def publish(source: Path, staged: Path, video_id: str, expected: str, *, reviewed_labels=False):
    if source.resolve() == staged.resolve():
        raise ValueError('Cannot publish a database to itself')
    # All artifacts become visible in the same transaction. Never replace the
    # whole DB: other videos/accounts may have changed while the repair ran.
    with sqlite3.connect(source) as con:
        con.execute('ATTACH DATABASE ? AS repaired', (str(staged),))
        con.execute('BEGIN IMMEDIATE')
        if con.execute("SELECT 1 FROM jobs WHERE video_id=? AND status IN ('queued','running')", (video_id,)).fetchone():
            raise ValueError('Video has an active job')
        if fingerprint(con, video_id) != expected:
            raise ValueError('Video changed since snapshot; stage a fresh repair')
        if reviewed_labels:
            # Publish audited segmentation metadata with the derived contacts/report.
            # This option cannot change labels, their authority, or unrelated meta.
            current = {r[0]: r for r in con.execute(
                'SELECT * FROM main.rally_labels WHERE video_id=?', (video_id,))}
            proposed = {r[0]: r for r in con.execute(
                'SELECT * FROM repaired.rally_labels WHERE video_id=?', (video_id,))}
            if current.keys() != proposed.keys():
                raise ValueError('Review cannot replace rally labels')
            for key, row in current.items():
                other = proposed[key]
                if row[:-1] != other[:-1]:
                    raise ValueError('Review cannot change label boundaries or authority')
                before_meta, after_meta = (json.loads(r[-1] or '{}') for r in (row, other))
                before_meta.pop('analysis_review', None)
                after_meta.pop('analysis_review', None)
                if before_meta != after_meta or (row != other and row[2] != 'pass1'):
                    raise ValueError('Review cannot change unrelated metadata')
                if row != other:
                    con.execute('UPDATE main.rally_labels SET meta=? WHERE id=? AND video_id=?',
                                (other[-1], key, video_id))
        for table in RESULT_TABLES:
            if table == 'player_identity_profiles' and not con.execute("SELECT 1 FROM main.sqlite_master WHERE name=?",(table,)).fetchone():
                if (con.execute("SELECT 1 FROM repaired.sqlite_master WHERE name=?",(table,)).fetchone()
                        and con.execute(f'SELECT 1 FROM repaired.{table} WHERE video_id=?',(video_id,)).fetchone()):
                    raise ValueError('Migrate the target database before publishing automatic identities')
                continue
            columns = [r[1] for r in con.execute(f'PRAGMA main.table_info({table})')]
            names = ','.join(f'"{col}"' for col in columns)
            con.execute(f'DELETE FROM main.{table} WHERE video_id=?', (video_id,))
            if table == 'player_identity_profiles' and not con.execute("SELECT 1 FROM repaired.sqlite_master WHERE name=?",(table,)).fetchone():
                continue
            con.execute(f'INSERT INTO main.{table} ({names}) SELECT {names} FROM repaired.{table} WHERE video_id=?', (video_id,))


def stage_existing(video_id: str, directory: Path, **kwargs) -> dict:
    """Rebuild with the saved authority; never invent a human confirmation."""
    from .player_identities import get_confirmation
    from .auto_player_profiles import get
    reference=get_confirmation(video_id)
    if not reference or reference['status']!='confirmed':
        reference=get(video_id)
        if not reference or reference['status']!='ready':
            raise ValueError('A saved ready reference is required')
    with db.connect() as con:
        video=con.execute('SELECT match_type FROM videos WHERE id=?',(video_id,)).fetchone()
    anchor={'reference_frame':reference['reference_frame'],'match_type':video['match_type'],'players':reference['players']}
    return stage(video_id,anchor,directory,preserve_reference=True,**kwargs)


def stage(video_id: str, anchor: dict, directory: Path, *, progress=print, recover_missing=False,
          pose_cache_path: Path | None = None, preserve_reference=False,
          observation_snapshot_path: Path | None = None) -> dict:
    from .api.player_identities import ConfirmationIn, validate_confirmation
    from .cv.confirmed_identity import ConfirmedIdentityTracker
    from .cv.pass2 import reidentify_stored_pass2
    from .player_identities import reference_image
    from .rallyanalysis import coaching, contact_detect, match_summary, report_stats
    from .match_export import build_isports_match_json

    directory.mkdir(parents=True, exist_ok=True)
    source = Path(db.DB_PATH)
    before, staged = directory / 'before.db', directory / 'staged.db'
    body = ConfirmationIn.model_validate(anchor)
    players = validate_confirmation(body)
    with db.connect() as con:
        video = con.execute('SELECT * FROM videos WHERE id=?', (video_id,)).fetchone()
        if not video:
            raise ValueError('Video not found')
        if con.execute("SELECT 1 FROM jobs WHERE video_id=? AND status IN ('queued','running')", (video_id,)).fetchone():
            raise ValueError('Video has an active job')
        existing = con.execute('SELECT * FROM player_identity_confirmations WHERE video_id=?', (video_id,)).fetchone()
        if preserve_reference:
            from .auto_player_profiles import get
            reference = (dict(existing) if existing and existing['status']=='confirmed' else None)
            if reference is not None:
                reference['players']=json.loads(reference['players_json'])
            else:
                reference=get(video_id)
            if (not reference or reference['status'] not in ('confirmed','ready')
                    or reference['reference_frame']!=body.reference_frame or reference['players']!=players):
                raise ValueError('Saved reference does not match the requested rebuild')
        elif existing and (existing['status'] != 'confirmed' or existing['reference_frame'] != body.reference_frame
                           or json.loads(existing['players_json']) != players):
            raise ValueError('Cannot replace a pending or different immutable anchor')
        if video['match_type'] != body.match_type:
            raise ValueError('Repair must preserve match type')
    image = reference_image(dict(video), body.reference_frame)
    ConfirmedIdentityTracker(image, players, body.reference_frame, video['fps'])
    snapshot(source, before)
    snapshot(before, staged)
    with sqlite3.connect(before) as con:
        original = fingerprint(con, video_id)
    raw_cache = None
    restored = None
    if observation_snapshot_path is not None:
        if recover_missing or pose_cache_path is not None:
            raise ValueError('Observation restore cannot be combined with pose recovery')
        raw_cache,restored=_observations_from_snapshot(before,observation_snapshot_path,video_id)
    if pose_cache_path is not None:
        if not recover_missing:
            raise ValueError('Pose cache requires recovery mode')
        cached_manifest = json.loads((pose_cache_path.parent/'manifest.json').read_text(encoding='utf-8'))
        if cached_manifest['video_id']!=video_id or cached_manifest['source_fingerprint']!=original:
            raise ValueError('Pose cache does not match the current source snapshot')
        with sqlite3.connect(f'file:{pose_cache_path.resolve().as_posix()}?mode=ro',uri=True) as con:
            if fingerprint(con,video_id)!=cached_manifest['staged_fingerprint']:
                raise ValueError('Pose cache changed since it was generated')
            raw_cache = {e['f']:e.get('players',[])+e.get('unidentified_players',[])
                         for row in con.execute("SELECT payload FROM overlays WHERE video_id=? AND source='pass2'",(video_id,))
                         for e in json.loads(row[0])}
    revision_input=[ALGORITHM_VERSION,anchor,recover_missing]
    if restored:revision_input.append(restored['pose_digest'])
    revision = hashlib.sha256(json.dumps(revision_input, sort_keys=True).encode()).hexdigest()[:16]
    manifest = {'video_id':video_id, 'source_fingerprint':original, 'revision':revision,
                'algorithm': ALGORITHM_VERSION, 'reference_frame':body.reference_frame}
    if restored:manifest['observation_restore']=restored
    try:
        db.DB_PATH = staged
        if not preserve_reference:
            with db.connect() as con:
                con.execute("INSERT INTO player_identity_confirmations(video_id,status,reference_frame,players_json,updated_at)"
                            " VALUES(?,'confirmed',?,?,?) ON CONFLICT(video_id) DO UPDATE SET updated_at=excluded.updated_at",
                            (video_id, body.reference_frame, db.dumps(players), db.now()))
        recovery = {}
        count = reidentify_stored_pass2(video_id, progress=lambda f: progress(f'identity frame {f}'),
                                       recover_missing=recover_missing,recovery_stats=recovery,pose_cache=raw_cache,
                                       restore_observations=restored is not None)
        manifest['pose_recovery'] = recovery
        progress(f'identity complete: {count} frames; rebuilding contacts')
        with db.connect() as con:
            old_ids = {(r['rally_id'], r['frame_idx'], r['player_id']): r['contact_id']
                       for r in con.execute('SELECT * FROM contact_events WHERE video_id=?', (video_id,))}
        events = contact_detect.detect_contacts_for_video(video_id)
        retained = 0
        for event in events:
            key = (event.rally_id, event.frame_idx, event.player_id)
            if key in old_ids:
                event.contact_id = old_ids[key]
                retained += 1
        contact_detect.save_events(video_id, events)
        manifest['retained_contact_ids'] = retained
        with db.connect() as con:
            chunks = con.execute("SELECT chunk_index,payload FROM overlays WHERE video_id=? AND source='pass2'", (video_id,)).fetchall()
            observations, labelled, unknown, duplicates = 0, 0, 0, 0
            for chunk in chunks:
                entries = db.loads(chunk['payload'], [])
                for e in entries:
                    ids = [p['id'] for p in e.get('players', [])]
                    duplicates += len(ids) - len(set(ids))
                    labelled += len(ids)
                    unknown += len(e.get('unidentified_players', []))
                    observations += len(ids) + len(e.get('unidentified_players', []))
                    e['identity_version'] = revision
                con.execute("UPDATE overlays SET payload=? WHERE video_id=? AND source='pass2' AND chunk_index=?",
                            (db.dumps(entries), video_id, chunk['chunk_index']))
        if duplicates or not labelled:
            raise ValueError('Invalid staged player identities')
        progress('rebuilding coaching from corrected measurements (local templates)')
        vectors, focus, _, _, _, _, _, general, _ = coaching._build_vectors_meta(video_id)
        stats = report_stats.get_report_stats(video_id)
        # Local deterministic feedback uses the corrected metrics. Do not copy
        # prose about the wrong person or send frames to an external service.
        report = coaching.build_report(video_id, vectors, llm_fn=lambda *_: ({}, []),
                                       focus=focus, general_context=general,
                                       stats_summary=coaching._summarize_stats(stats), allow_fallback=True)
        coaching.save_report(report)
        summary = match_summary.get_match_summary(video_id)
        exported = build_isports_match_json(video_id)
        (directory / 'match-summary.json').write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding='utf-8')
        (directory / 'match-export.json').write_text(json.dumps(exported, ensure_ascii=False, indent=2), encoding='utf-8')
        manifest.update(frames=count, labelled=labelled, unknown=unknown, observations=observations,
                        duplicate_ids=duplicates, coaching_source='local_templates')
        with sqlite3.connect(staged) as con:
            manifest['staged_fingerprint'] = fingerprint(con, video_id)
        (directory / 'manifest.json').write_text(json.dumps(manifest, indent=2), encoding='utf-8')
        return manifest
    finally:
        db.DB_PATH = source
