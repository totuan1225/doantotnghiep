"""X.37: automatic start is repeatable and never impersonates confirmation."""
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pytest

from app import auto_player_profiles as profiles, db, pipeline, player_identities, results_export
from app.jobs import JobRunner
from app.cv.players import PlayerObs
from app.tests.test_player_identities import client, headers, payload, VIDEO


@pytest.fixture
def runner(client, monkeypatch):
    runner = JobRunner()  # Reserve jobs without running CV in contract tests.
    monkeypatch.setattr(pipeline, 'runner', runner)
    from app.api import media
    monkeypatch.setattr(media, 'RUN_PROCESSING', True)
    return runner


def pending():
    with db.connect() as con:
        con.execute("INSERT INTO player_identity_confirmations(video_id,status,updated_at) VALUES(?,'pending',1)", (VIDEO,))


def test_pending_resume_keeps_history_and_creates_one_job(client, runner):
    pending()
    path = f'/api/videos/{VIDEO}/start-automatic'
    first = client.post(path, headers=headers())
    assert first.status_code == 200
    assert client.post(path, headers=headers()).json()['job_id'] == first.json()['job_id']
    assert player_identities.get_confirmation(VIDEO)['status'] == 'pending'
    assert profiles.get(VIDEO)['status'] == 'collecting'
    player_identities.require_confirmation(VIDEO)
    assert runner._q.qsize() == 1
    assert client.post(path, headers=headers('other')).status_code == 404


def test_confirmed_resume_preserves_saved_anchor(client, runner):
    assert client.put(f'/api/videos/{VIDEO}/player-identities', headers=headers(), json=payload('singles')).status_code == 200
    before = player_identities.get_confirmation(VIDEO)
    assert client.post(f'/api/videos/{VIDEO}/start-automatic', headers=headers()).status_code == 200
    assert player_identities.get_confirmation(VIDEO) == before


def test_simultaneous_resume_reserves_only_one_job(client, runner):
    pending()
    with ThreadPoolExecutor(max_workers=6) as pool:
        ids = list(pool.map(lambda _: pipeline.start_processing(VIDEO, first_only=True, automatic=True)['job_id'], range(12)))
    assert len(set(ids)) == 1
    assert runner._q.qsize() == 1


def test_resume_refuses_to_overwrite_existing_results(client, runner):
    pending()
    with db.connect() as con:
        con.execute('INSERT INTO overlays(video_id,source,chunk_index,payload) VALUES(?,?,0,?)', (VIDEO,'pass2','[{"f":3}]'))
    assert client.post(f'/api/videos/{VIDEO}/start-automatic', headers=headers()).status_code == 409
    assert profiles.get(VIDEO) is None
    assert runner._q.empty()
    with db.connect() as con:
        assert con.execute('SELECT payload FROM overlays WHERE video_id=?',(VIDEO,)).fetchone()[0] == '[{"f":3}]'


@pytest.mark.parametrize('match_type',['auto','singles','doubles'])
def test_automatic_upload_starts_without_manual_gate(client, runner, tmp_path, monkeypatch, match_type):
    from app.api import media
    monkeypatch.setattr(media, 'VIDEO_DIR', tmp_path/'uploads')
    with db.connect() as con:
        path = con.execute('SELECT path FROM videos WHERE id=?',(VIDEO,)).fetchone()[0]
    with open(path,'rb') as clip:
        response = client.post('/api/videos', headers=headers(), data={'match_type':match_type,'automatic_players':'true'}, files={'file':('auto.mp4',clip,'video/mp4')})
    assert response.status_code == 200, response.text
    video = response.json()
    assert video['job_id']
    assert player_identities.get_confirmation(video['id']) is None
    assert profiles.get(video['id'])['status'] == 'collecting'
    assert profiles.get(video['id'])['match_type'] == match_type


def samples():
    image = np.zeros((200,400,3), np.uint8)
    roster = []
    for i, color in enumerate(((0,0,255),(0,255,0),(255,0,0),(0,255,255))):
        x = 10+i*90
        image[20:180,x:x+45] = color
        roster.append(PlayerObs(i+1,(x,20,x+45,180),(x+20,180),(i*1.5,8 if i<2 else 2),team='near' if i<2 else 'far',detection_confidence=.9))
    return [(image.copy(),list(roster)) for _ in range(3)]


def test_clear_roster_validated_across_three_frames():
    data = samples()
    assert len(profiles.stable_sequence(data,'doubles')) == 4
    assert profiles.stable_sequence(data[:2],'doubles') is None


@pytest.mark.parametrize('defect', ['missing','low_confidence','overlap','wrong_side','invalid_position'])
def test_uncertain_roster_does_not_create_reference(defect):
    data = samples()
    roster = data[1][1]
    if defect == 'missing': roster.pop()
    elif defect == 'low_confidence': roster[0].detection_confidence = .2
    elif defect == 'overlap': roster[0].box = roster[1].box
    elif defect == 'wrong_side': roster[0].team = 'far'
    else: roster[0].court_xy = (float('nan'),2)
    assert profiles.stable_sequence(data,'doubles') is None


def test_bootstrap_persists_and_reuses_reference(client, monkeypatch):
    from app.cv import players, video_io, overlays
    data = samples()
    with db.connect() as con:
        profiles.begin(VIDEO,'doubles',con=con)
        video = dict(con.execute('SELECT * FROM videos WHERE id=?',(VIDEO,)).fetchone())
    monkeypatch.setattr(overlays,'read_range',lambda *_:[{'f':5,'players':[{}]*4}])
    monkeypatch.setattr(video_io,'iter_frames',lambda *a,**kw: iter((5+i,s[0]) for i,s in enumerate(data)))
    class Detector:
        def __init__(self,*a,**kw): self.index=0
        def update(self,image):
            result=data[self.index][1]; self.index+=1; return result
    monkeypatch.setattr(players,'PoseTracker',Detector)
    profile = profiles.ensure(video,np.eye(3),[(5,10,5,10)],{})
    assert profile['status'] == 'ready'
    assert profile['reference_frame'] == 5
    assert profile['source'] == 'automatic'
    assert profile['quality']['validated_frames'] == 3
    assert player_identities.get_confirmation(VIDEO) is None
    monkeypatch.setattr(players,'PoseTracker',lambda *a,**kw: pytest.fail('ready reference was recalculated'))
    assert profiles.ensure(video,np.eye(3),[(5,10,5,10)],{}) == profile
    exported = results_export.export_video_results(VIDEO)
    with db.connect() as con: con.execute('DELETE FROM player_identity_profiles WHERE video_id=?',(VIDEO,))
    results_export.merge_video_results(VIDEO,exported)
    assert profiles.get(VIDEO) == profile
    legacy = {k:v for k,v in exported.items() if k!='automatic_player_profile'}
    results_export.merge_video_results(VIDEO,legacy)
    assert profiles.get(VIDEO) == profile
    assert client.patch(f'/api/videos/{VIDEO}',headers=headers(),json={'match_type':'singles'}).status_code == 409


def test_failed_detection_continues_without_a_manual_gate(client, monkeypatch):
    from app.cv import overlays, players
    pending()
    with db.connect() as con:
        profiles.begin(VIDEO,'auto',con=con)
        video=dict(con.execute('SELECT * FROM videos WHERE id=?',(VIDEO,)).fetchone())
    monkeypatch.setattr(overlays,'read_range',lambda *_:[])
    monkeypatch.setattr(players,'PoseTracker',lambda *a,**kw: (_ for _ in ()).throw(RuntimeError('unavailable')))
    assert profiles.ensure(video,np.eye(3),[(0,10,0,10)],{})['status']=='uncertain'
    player_identities.require_confirmation(VIDEO)


def test_incomplete_cloud_profile_is_rejected_before_any_write(client):
    with db.connect() as con:
        con.execute("INSERT INTO rally_labels(id,video_id,source,start_frame,end_frame) VALUES('before',?,'pass1',1,9)",(VIDEO,))
    body = results_export.export_video_results(VIDEO)
    body['automatic_player_profile'] = {'status':'collecting'}
    body['rally_labels'][0]['start_frame']=5
    with pytest.raises(ValueError,match='Incomplete'):
        results_export.merge_video_results(VIDEO,body)
    with db.connect() as con:
        assert con.execute("SELECT start_frame FROM rally_labels WHERE id='before'").fetchone()[0]==1


def test_singles_names_initial_near_then_far():
    image,roster=samples()[0]
    near,far=roster[1],roster[3]
    assert profiles.ordered_observations([far,near],'singles')==[near,far]


def test_automatic_format_waits_for_enough_evidence_and_pins_ready(client):
    from app.cv.pass1 import _auto_detect_match_type
    with db.connect() as con:
        con.execute("UPDATE videos SET match_type='auto' WHERE id=?",(VIDEO,))
        profiles.begin(VIDEO,'auto',con=con)
    assert _auto_detect_match_type(VIDEO,[(1,0,1)]*12) is None
    assert _auto_detect_match_type(VIDEO,[(1,1,2)]*6)=='singles'
    with db.connect() as con:
        con.execute("UPDATE player_identity_profiles SET status='ready' WHERE video_id=?",(VIDEO,))
    assert _auto_detect_match_type(VIDEO,[(2,2,4)]*6)=='singles'


def test_cloud_automatic_ids_cannot_override_owner_confirmation(client):
    assert client.put(f'/api/videos/{VIDEO}/player-identities',headers=headers(),json=payload('singles')).status_code==200
    body=results_export.export_video_results(VIDEO)
    body['automatic_player_profile']={'status':'ready','reference_frame':5,'match_type':'doubles',
        'players_json':db.dumps(payload()['players']),'quality_json':'{}','algorithm_version':profiles.VERSION,'updated_at':1}
    with pytest.raises(ValueError,match='conflict'):
        results_export.merge_video_results(VIDEO,body)
    assert player_identities.get_confirmation(VIDEO)['reference_frame']==3
    assert profiles.get(VIDEO) is None
