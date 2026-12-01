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

RESULT_TABLES = ('overlays', 'contact_events', 'coaching_reports', 'player_identity_confirmations')
INPUT_TABLES = RESULT_TABLES + ('videos', 'jobs', 'rally_labels', 'coaching_selections', 'coaching_marks', 'tip_feedback')
ALGORITHM_VERSION = 'physical-player-v8-pose'


def fingerprint(con, video_id: str) -> str:
    digest = hashlib.sha256()
    for table in INPUT_TABLES:
        key = 'id' if table == 'videos' else 'video_id'
        rows = sorted(json.dumps(tuple(r), ensure_ascii=True) for r in con.execute(
            f'SELECT * FROM {table} WHERE {key}=?', (video_id,)))
        digest.update(json.dumps([table, rows]).encode())
    return digest.hexdigest()


def snapshot(source: Path, target: Path):
    if source.resolve() == target.resolve() or target.exists():
        raise ValueError('Snapshot destination must be a new file')
    target.parent.mkdir(parents=True, exist_ok=True)
    with sqlite3.connect(f'file:{source.as_posix()}?mode=ro', uri=True) as src:
        with sqlite3.connect(target) as dst:
            src.backup(dst)


def publish(source: Path, staged: Path, video_id: str, expected: str):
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
        for table in RESULT_TABLES:
            columns = [r[1] for r in con.execute(f'PRAGMA main.table_info({table})')]
            names = ','.join(f'"{col}"' for col in columns)
            con.execute(f'DELETE FROM main.{table} WHERE video_id=?', (video_id,))
            con.execute(f'INSERT INTO main.{table} ({names}) SELECT {names} FROM repaired.{table} WHERE video_id=?', (video_id,))


def stage(video_id: str, anchor: dict, directory: Path, *, progress=print, recover_missing=False,
          pose_cache_path: Path | None = None) -> dict:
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
        if existing and (existing['status'] != 'confirmed' or existing['reference_frame'] != body.reference_frame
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
    revision = hashlib.sha256(json.dumps([ALGORITHM_VERSION, anchor, recover_missing], sort_keys=True).encode()).hexdigest()[:16]
    manifest = {'video_id':video_id, 'source_fingerprint':original, 'revision':revision,
                'algorithm': ALGORITHM_VERSION, 'reference_frame':body.reference_frame}
    try:
        db.DB_PATH = staged
        with db.connect() as con:
            con.execute("INSERT INTO player_identity_confirmations(video_id,status,reference_frame,players_json,updated_at)"
                        " VALUES(?,'confirmed',?,?,?) ON CONFLICT(video_id) DO UPDATE SET updated_at=excluded.updated_at",
                        (video_id, body.reference_frame, db.dumps(players), db.now()))
        recovery = {}
        count = reidentify_stored_pass2(video_id, progress=lambda f: progress(f'identity frame {f}'),
                                       recover_missing=recover_missing,recovery_stats=recovery,pose_cache=raw_cache)
        manifest['pose_recovery'] = recovery
        progress(f'identity complete: {count} frames; rebuilding contacts')
        contact_detect.save_events(video_id, contact_detect.detect_contacts_for_video(video_id))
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
