"""Offline, reversible repair. Stage first; review evidence before --publish.

.venv/Scripts/python repair_player_identity.py VIDEO --anchors anchors.json --output ../data/debug/x23-run
.venv/Scripts/python repair_player_identity.py VIDEO --output ../data/debug/x23-run --publish
"""
import argparse
import json
import sqlite3
from pathlib import Path

from app import db
from app.identity_repair import fingerprint, publish, stage, stage_existing


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('video_id')
    parser.add_argument('--anchors', type=Path)
    parser.add_argument('--existing-reference',action='store_true',help='Rebuild with the saved manual/automatic reference without creating a confirmation')
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--recover-missing',action='store_true',help='Recover missing source-frame pose detections on the staged DB')
    parser.add_argument('--pose-cache',type=Path,help='Reuse source-validated raw pose detections from a previous staged DB')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--publish', action='store_true')
    mode.add_argument('--rollback', action='store_true')
    args = parser.parse_args()
    directory = args.output.resolve()
    if args.publish or args.rollback:
        manifest = json.loads((directory / 'manifest.json').read_text(encoding='utf-8'))
        if manifest['video_id'] != args.video_id:
            raise ValueError('Manifest is for another video')
        staged = directory / 'staged.db'
        if args.rollback:
            publish(Path(db.DB_PATH), directory / 'before.db', args.video_id, manifest['staged_fingerprint'])
            print('Restored this clip from the pre-repair snapshot.')
            return
        with sqlite3.connect(f'file:{staged.as_posix()}?mode=ro', uri=True) as con:
            if fingerprint(con, args.video_id) != manifest['staged_fingerprint']:
                raise ValueError('Staged results changed since review')
        publish(Path(db.DB_PATH), staged, args.video_id, manifest['source_fingerprint'])
        print('Published identity, contacts and coaching atomically. Reload the results page.')
    else:
        if args.existing_reference:
            if args.anchors is not None:
                parser.error('--existing-reference cannot be combined with --anchors')
            print(json.dumps(stage_existing(args.video_id,directory,recover_missing=args.recover_missing,
                                            pose_cache_path=args.pose_cache),indent=2))
            return
        if args.anchors is None:
            parser.error('--anchors or --existing-reference is required when staging')
        anchors = json.loads(args.anchors.read_text(encoding='utf-8'))
        print(json.dumps(stage(args.video_id, anchors, directory,recover_missing=args.recover_missing,
                               pose_cache_path=args.pose_cache), indent=2))


if __name__ == '__main__':
    main()
