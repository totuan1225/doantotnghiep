"""Atomic scoped publication, stale result guards, and reversible snapshots."""
import sqlite3

import pytest

from app import db
from app.identity_repair import fingerprint, publish, snapshot


@pytest.fixture
def databases(tmp_path, monkeypatch):
    source, staged = tmp_path / 'source.db', tmp_path / 'staged.db'
    monkeypatch.setattr(db, 'DB_PATH', source)
    db.init_db()
    with db.connect() as con:
        for vid in ('clip', 'other'):
            con.execute("INSERT INTO videos(id,filename,path,uploaded_at) VALUES(?,?,?,0)", (vid,vid,'unused'))
            con.execute("INSERT INTO overlays VALUES(?,'pass2',0,?)", (vid, '[{"f":1,"players":[]}]'))
    snapshot(source, staged)
    with sqlite3.connect(source) as con:
        original = fingerprint(con, 'clip')
    with sqlite3.connect(staged) as con:
        con.execute("UPDATE overlays SET payload='[]'")
        con.execute("INSERT INTO player_identity_confirmations(video_id,status,reference_frame,players_json,updated_at)"
                    " VALUES('clip','confirmed',1,'[]',2)")
    return source, staged, original


def test_publish_updates_only_target_clip_and_is_reversible(databases, tmp_path):
    source, staged, original = databases
    backup = tmp_path / 'before.db'
    snapshot(source, backup)
    publish(source, staged, 'clip', original)
    with sqlite3.connect(source) as con:
        assert con.execute("SELECT payload FROM overlays WHERE video_id='clip'").fetchone()[0] == '[]'
        assert con.execute("SELECT payload FROM overlays WHERE video_id='other'").fetchone()[0] != '[]'
        assert con.execute('SELECT COUNT(*) FROM player_identity_confirmations').fetchone()[0] == 1
        changed = fingerprint(con, 'clip')
    publish(source, backup, 'clip', changed)
    with sqlite3.connect(source) as con:
        assert fingerprint(con, 'clip') == original


def test_publish_refuses_results_changed_during_review(databases):
    source, staged, original = databases
    with sqlite3.connect(source) as con:
        con.execute("UPDATE overlays SET payload='[{}]' WHERE video_id='clip'")
    with pytest.raises(ValueError, match='changed'):
        publish(source, staged, 'clip', original)
    with sqlite3.connect(source) as con:
        assert con.execute('SELECT COUNT(*) FROM player_identity_confirmations').fetchone()[0] == 0


def test_publish_rolls_back_every_artifact_on_mid_transaction_failure(databases):
    source, staged, original = databases
    with sqlite3.connect(source) as con:
        con.execute("CREATE TRIGGER reject_identity BEFORE INSERT ON player_identity_confirmations"
                    " BEGIN SELECT RAISE(ABORT, 'test failure'); END")
    with pytest.raises(sqlite3.IntegrityError):
        publish(source, staged, 'clip', original)
    with sqlite3.connect(source) as con:
        assert fingerprint(con, 'clip') == original


def test_publish_rejects_active_jobs(databases):
    source, staged, original = databases
    with sqlite3.connect(source) as con:
        con.execute("INSERT INTO jobs(id,video_id,kind,status,created_at,updated_at) VALUES('j','clip','pass2','running',1,1)")
    with pytest.raises(ValueError, match='active job'):
        publish(source, staged, 'clip', original)


def test_repaired_speed_never_connects_unknown_or_nonconsecutive_frames():
    from app.cv.pass2 import recompute_player_speeds
    entries = [
        {'f':1, 'players':[{'id':3,'cxy':[1.,2.]}]},
        {'f':2, 'players':[{'id':3,'cxy':[1.1,2.]}]},
        {'f':3, 'players':[], 'unidentified_players':[{'track_id':3,'cxy':[5.,2.]}]},
        {'f':4, 'players':[{'id':3,'cxy':[5.,2.]}]},
        {'f':30, 'players':[{'id':3,'cxy':[1.,2.]}]},
    ]
    recompute_player_speeds(entries,30)
    assert [e['pspeed'] for e in entries] == [0.,3.,0.,0.,0.]


def test_serializer_does_not_promote_track_id_to_player_id():
    from app.cv.pass2 import _unidentified_player
    from app.cv.players import PlayerObs
    o = PlayerObs(track_id=3, box=(1.,1.,8.,20.), foot_xy=(4.,20.), court_xy=(1.,2.), team='far')
    o.identity_ambiguous = True
    payload = _unidentified_player(o)
    assert payload['id'] is None and payload['num'] is None
    assert payload['track_id'] == 3 and payload['cxy'] == [1.,2.]


def test_stage_reidentifies_a_real_decodable_clip_without_writing_live_db(tmp_path, monkeypatch):
    import cv2
    import numpy as np
    from app.identity_repair import stage
    source = tmp_path / 'live.db'
    monkeypatch.setattr(db, 'DB_PATH', source)
    db.init_db()
    clip = tmp_path / 'synthetic.avi'
    writer = cv2.VideoWriter(str(clip), cv2.VideoWriter_fourcc(*'MJPG'),30.,(200,100))
    if not writer.isOpened():
        pytest.skip('MJPG codec unavailable')
    boxes = [(10,20,40,90),(55,20,85,90),(100,20,130,90),(145,20,175,90)]
    image = np.zeros((100,200,3),dtype=np.uint8)
    for box, color in zip(boxes,[(0,0,200),(0,180,0),(200,0,0),(0,200,200)]):
        x1,y1,x2,y2=box
        image[y1:y2,x1:x2]=color
    for _ in range(5):
        writer.write(image)
    writer.release()
    anchor = {'reference_frame':0,'match_type':'doubles', 'players':[
        {'player_id':i+1,'box':[v/(200 if j%2==0 else 100) for j,v in enumerate(box)]}
        for i,box in enumerate(boxes)]}
    # The stored P3/P4 mapping is wrong; the reference names the actual bodies.
    players = [{'id':(4 if i==2 else 3 if i==3 else i+1),'num':(4 if i==2 else 3 if i==3 else i+1),
                'track_id':i+1,'box':box,'cxy':[float(i),2.],'team':'near' if i<2 else 'far'}
               for i,box in enumerate(boxes)]
    with db.connect() as con:
        con.execute("INSERT INTO videos(id,filename,path,fps,width,height,frame_count,uploaded_at,match_type)"
                    " VALUES('clip','synthetic.avi',?,30,200,100,5,0,'doubles')", (str(clip),))
        con.execute("INSERT INTO overlays VALUES('clip','pass2',0,?)",
                    (db.dumps([{'f':f,'players':players,'ball':[40,40,3]} for f in range(5)]),))
        original=fingerprint(con,'clip')
    directory=tmp_path/'repair'
    result=stage('clip',anchor,directory,progress=lambda _:None)
    assert result['frames']==5 and result['duplicate_ids']==0
    assert db.DB_PATH==source
    with db.connect() as con:
        assert fingerprint(con,'clip')==original
    publish(source,directory/'staged.db','clip',original)
    with db.connect() as con:
        entries=db.loads(con.execute('SELECT payload FROM overlays').fetchone()[0],[])
        assert [p['num'] for p in entries[0]['players']]==[1,2,3,4]
        assert entries[0]['ball']==[40,40,3]
