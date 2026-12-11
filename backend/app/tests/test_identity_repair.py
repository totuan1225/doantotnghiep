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


def test_review_metadata_publishes_with_results_and_rolls_back(databases, tmp_path):
    source, staged, _ = databases
    for path in (source, staged):
        with sqlite3.connect(path) as con:
            con.execute("INSERT INTO rally_labels VALUES('r','clip','pass1',0,100,'{}')")
    backup = tmp_path / 'review-before.db'
    snapshot(source, backup)
    with sqlite3.connect(source) as con:
        original = fingerprint(con, 'clip')
    with sqlite3.connect(staged) as con:
        con.execute("UPDATE rally_labels SET meta=? WHERE id='r'",
                    ('{"analysis_review":{"version":1}}',))
    publish(source, staged, 'clip', original, reviewed_labels=True)
    with sqlite3.connect(source) as con:
        assert 'analysis_review' in con.execute("SELECT meta FROM rally_labels WHERE id='r'").fetchone()[0]
        changed = fingerprint(con, 'clip')
    publish(source, backup, 'clip', changed, reviewed_labels=True)
    with sqlite3.connect(source) as con:
        assert fingerprint(con, 'clip') == original


@pytest.mark.parametrize('mutation', ["end_frame=90", "source='human'", "meta='{\"other\":1}'"])
def test_review_publish_rejects_unrelated_label_changes_atomically(databases, mutation):
    source, staged, _ = databases
    for path in (source, staged):
        with sqlite3.connect(path) as con:
            con.execute("INSERT INTO rally_labels VALUES('r','clip','pass1',0,100,'{}')")
    with sqlite3.connect(source) as con:
        original = fingerprint(con, 'clip')
    with sqlite3.connect(staged) as con:
        con.execute(f"UPDATE rally_labels SET {mutation} WHERE id='r'")
    with pytest.raises(ValueError, match='Review cannot'):
        publish(source, staged, 'clip', original, reviewed_labels=True)
    with sqlite3.connect(source) as con:
        assert fingerprint(con, 'clip') == original


def test_empty_migration_preserves_legacy_fingerprint(databases):
    source,_,original=databases
    with sqlite3.connect(source) as con:
        con.execute('DROP TABLE player_identity_profiles')
        assert fingerprint(con,'clip')==original


def test_automatic_profile_publishes_and_rolls_back_with_results(databases,tmp_path):
    source,staged,original=databases
    backup=tmp_path/'auto-before.db'
    snapshot(source,backup)
    with sqlite3.connect(staged) as con:
        con.execute("INSERT INTO player_identity_profiles(video_id,status,algorithm_version,updated_at) VALUES('clip','collecting','auto-anchor-v1',1)")
    publish(source,staged,'clip',original)
    with sqlite3.connect(source) as con:
        assert con.execute('SELECT COUNT(*) FROM player_identity_profiles').fetchone()[0]==1
        changed=fingerprint(con,'clip')
    publish(source,backup,'clip',changed)
    with sqlite3.connect(source) as con:
        assert con.execute('SELECT COUNT(*) FROM player_identity_profiles').fetchone()[0]==0
        assert fingerprint(con,'clip')==original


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


@pytest.mark.parametrize('restore', [False,True])
def test_stage_reidentifies_a_real_decodable_clip_without_writing_live_db(tmp_path, monkeypatch, restore):
    import cv2
    import numpy as np
    from app.identity_repair import stage
    from app.rallyanalysis import contact_detect
    from app.rallyanalysis.contracts import ContactEvent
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
        con.execute("INSERT INTO contact_events VALUES('stable-contact','clip','r0',1,?,1,'near',0,2,'right',100,.9,0)", (1/30,))
        original=fingerprint(con,'clip')
    pose_backup=tmp_path/'measured-poses.db'
    if restore:
        snapshot(source,pose_backup)
        with db.connect() as con:
            entries=db.loads(con.execute('SELECT payload FROM overlays').fetchone()[0],[])
            for e in entries:e['players']=e['players'][:2]+e['players'][3:]
            con.execute('UPDATE overlays SET payload=?',(db.dumps(entries),))
            original=fingerprint(con,'clip')
    monkeypatch.setattr(contact_detect, 'detect_contacts_for_video', lambda _: [
        ContactEvent('new-id', 'clip', 'r0', 1, 1/30, 1, 'near', 0., 2., 'right', 100., .9, False)])
    directory=tmp_path/'repair'
    result=stage('clip',anchor,directory,progress=lambda _:None,
                 observation_snapshot_path=pose_backup if restore else None)
    assert result['frames']==5 and result['duplicate_ids']==0
    assert result['retained_contact_ids']==1
    assert result['pose_recovery']['inference_frames']==0
    if restore:assert result['observation_restore']['frames']==5
    assert db.DB_PATH==source
    with db.connect() as con:
        assert fingerprint(con,'clip')==original
    publish(source,directory/'staged.db','clip',original)
    with db.connect() as con:
        entries=db.loads(con.execute('SELECT payload FROM overlays').fetchone()[0],[])
        assert [p['num'] for p in entries[0]['players']]==[1,2,3,4]
        assert entries[0]['ball']==[40,40,3]
        assert con.execute('SELECT contact_id FROM contact_events').fetchone()[0]=='stable-contact'


@pytest.mark.parametrize('change', ['video','calibration','ball','frames'])
def test_observation_restore_rejects_mismatched_source_geometry(databases,tmp_path,change):
    from app.identity_repair import _observations_from_snapshot
    source,_,_=databases
    cached=tmp_path/'observations.db';snapshot(source,cached)
    with sqlite3.connect(cached) as con:
        if change=='video':con.execute("UPDATE videos SET fps=60 WHERE id='clip'")
        elif change=='calibration':con.execute("INSERT INTO calibrations VALUES('c','global',NULL,'[]','[]',NULL,0)")
        else:con.execute("UPDATE overlays SET payload=? WHERE video_id='clip'",(
            '[{"f":1,"ball":[1,1,1]}]' if change=='ball' else '[{"f":2,"players":[]}]',))
    with pytest.raises(ValueError,match='does not match'):
        _observations_from_snapshot(source,cached,'clip')
