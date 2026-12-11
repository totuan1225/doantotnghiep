"""Stage display-only tracking for a source-frame interval; keep all measurements.

Publish/rollback uses repair_player_identity.py with the resulting manifest.
"""
import argparse
import hashlib
import json
from pathlib import Path
import sqlite3

from app import db
from app.cv.video_io import iter_frames
from app.cv.visual_players import VisualPlayerTracker
from app.identity_repair import fingerprint, snapshot


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('video_id')
    ap.add_argument('--start',type=int,required=True)
    ap.add_argument('--end',type=int,required=True)
    ap.add_argument('--output',type=Path,required=True)
    args=ap.parse_args()
    if args.start<0 or args.end<args.start:
        ap.error('Invalid inclusive source-frame range')
    out=args.output.resolve();out.mkdir(parents=True,exist_ok=True)
    before,staged=out/'before.db',out/'staged.db'
    snapshot(Path(db.DB_PATH),before);snapshot(before,staged)
    with sqlite3.connect(staged) as con:
        con.row_factory=sqlite3.Row
        video=dict(con.execute('SELECT * FROM videos WHERE id=?',(args.video_id,)).fetchone())
        chunks=con.execute("SELECT chunk_index,payload FROM overlays WHERE video_id=? AND source='pass2'",(args.video_id,)).fetchall()
        entries={e['f']:e for row in chunks for e in json.loads(row['payload'])}
        original=fingerprint(con,args.video_id)
        tracker=VisualPlayerTracker(video['fps']);count=0;changed=[]
        for f,frame in iter_frames(video['path'],start_frame=args.start,end_frame=args.end+1):
            e=entries.get(f)
            if e is None:
                tracker=VisualPlayerTracker(video['fps']);continue
            tracked=tracker.update(frame,e.get('players',[])+e.get('unidentified_players',[]),f)
            e.pop('visual_players',None)
            if tracked:
                e['visual_players']=tracked
                changed.append({'f':f,'players':tracked});count+=len(tracked)
        revision=hashlib.sha256(json.dumps(changed,sort_keys=True).encode()).hexdigest()[:16]
        for row in chunks:
            old=json.loads(row['payload']);updated=[entries[e['f']] for e in old]
            if old!=updated:
                con.execute("UPDATE overlays SET payload=? WHERE video_id=? AND source='pass2' AND chunk_index=?",
                            (db.dumps(updated),args.video_id,row['chunk_index']))
        con.commit()
        manifest={'video_id':args.video_id,'source_fingerprint':original,
                  'staged_fingerprint':fingerprint(con,args.video_id),
                  'algorithm':'visual-player-mil-v1','revision':revision,
                  'start':args.start,'end':args.end,'visual_boxes':count,'frames':len(changed)}
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    (out/'visual-boxes.json').write_text(json.dumps(changed,indent=2),encoding='utf-8')
    print(json.dumps(manifest,indent=2),flush=True)


if __name__=='__main__':main()
