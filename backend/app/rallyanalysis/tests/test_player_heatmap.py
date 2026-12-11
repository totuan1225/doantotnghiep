import copy
import json

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app import db, security
from app.api import annotate, authz
from app.rallyanalysis import player_heatmap as hm


def point(f, pid=1, xy=(2, 10), **extra):
    return dict(f=f, players=[dict(id=pid, cxy=list(xy) if xy is not None else None, **extra)])


@pytest.mark.parametrize('fps', [25, 30, 60])
def test_dwell_uses_real_frames_not_gaps_or_overlapping_ranges(fps):
    entries = [point(0), point(1), point(10), point(99)]
    before = copy.deepcopy(entries)
    result = hm.aggregate(entries + [point(1)], [(0, 10), (5, 10)], fps)
    assert result['expectedSeconds'] == pytest.approx(11/fps, abs=1e-6)
    p = result['players'][0]
    assert p['observedSeconds'] == pytest.approx(3/fps, abs=1e-6)
    assert p['coverage'] == pytest.approx(3/11, abs=1e-6)
    assert sum(b[2] for b in p['bins']) == pytest.approx(3/fps, abs=1e-6)
    assert entries == before


@pytest.mark.parametrize('bad', [dict(id_ambiguous=True), dict(observation_source='mil'),
                                dict(detection_confidence=.1), dict(detection_confidence=float('nan'))])
def test_uncertain_or_display_only_never_counts(bad):
    e = point(0, **bad)
    e['visual_players'] = [dict(id=2, cxy=[2, 10])]
    e['unidentified_players'] = [dict(id=3, cxy=[2, 10])]
    d = hm.aggregate([e], [(0, 0)], 30)
    assert d['status'] == 'no_data'
    assert all(p['observedSeconds'] == 0 for p in d['players'])


@pytest.mark.parametrize('xy', [None, [None, 2], [float('inf'), 2], [True, 2], [999, 2]])
def test_invalid_coordinates_are_not_clamped(xy):
    d = hm.aggregate([point(0, xy=xy)], [(0, 0)], 30)
    assert not d['players'][0]['bins']


def test_runoff_measured_player_and_zones_on_both_ends():
    d = hm.aggregate([point(0, xy=(-.2, 10)), point(10, xy=(2, 6)),
                      point(20, xy=(2, 7)), point(30, xy=(2, 3)), point(40, xy=(2, 12))], [(0, 40)], 1)
    p = d['players'][0]
    assert p['zoneSeconds'] == dict(kitchen=2, midcourt=1, backcourt=1, outside=1)
    assert p['observedSeconds'] == 5
    assert p['bins'][0][0] < int((2+hm.BUFFER)/hm.BIN)


def test_position_leap_not_counted_but_no_filter_across_gap_or_rally():
    entries = [point(0), point(1, xy=(5, 10)), point(10, xy=(1, 10)), point(11, xy=(1, 10))]
    d = hm.aggregate(entries, [(0, 1), (10, 11)], 30)
    assert d['players'][0]['observedSeconds'] == .1
    assert d['players'][0]['excludedCounts']['position_jump'] == 1


def test_singles_slots_and_zero_samples():
    d = hm.aggregate([point(0, pid=3)], [(0, 10)], 30, 2)
    assert [p['playerId'] for p in d['players']] == [1, 2]
    assert d['status'] == 'no_data'
    assert hm.aggregate([], [], 30)['expectedSeconds'] == 0


def test_live_bounds_do_not_use_display_or_player_cutoffs(monkeypatch):
    from app.rallyanalysis import active_play
    monkeypatch.setattr(active_play, 'trim_active_play_spans_with_ball_end', lambda *args: [(0, 20, 15)])
    monkeypatch.setattr(active_play, 'is_supported_rally_span', lambda *args: True)
    records = [dict(verdict='rally', pass1_window_id='a', refined_start_frame=0,
                    refined_end_frame=20, trajectory_end_frame=3, player_end_frame=19)]
    assert hm.intervals_for(records, [], [], 30) == [(0, 15)]


def test_incomplete_legacy_record_does_not_crash_or_resurrect_pass1():
    records = [dict(verdict='rally', pass1_window_id='a', refined_start_frame=0, refined_end_frame=None)]
    assert hm.intervals_for(records, [], [], 30) == []


@pytest.mark.parametrize('missing_frame', [None, 110])
def test_external_review_uses_same_snapshot_coverage_as_heatmap(missing_frame):
    record=dict(verdict='rally',pass1_window_id='r',pass1_start_frame=0,
                pass1_end_frame=90,refined_start_frame=0,refined_end_frame=100)
    review=dict(version=1,source='agent_video_review',evidence=['source frames'],
                edits=[dict(source_spans=[[0,100]],context_span=[0,120],reason='audit',
                            segments=[dict(start_frame=30,end_frame=120,ball_end_frame=120,player_end_frame=120)])])
    row=dict(id='r',source='pass1',start_frame=0,end_frame=90,meta=db.dumps(dict(analysis_review=review)))
    entries=[point(f) for f in range(121) if f!=missing_frame]
    assert hm.intervals_for([record],[row],entries,30)==([(30,120)] if missing_frame is None else [(0,100)])


@pytest.fixture
def source(tmp_path, monkeypatch):
    monkeypatch.setattr(db, 'DB_PATH', tmp_path/'heatmap.db')
    db.init_db()
    from app.refine import refine, config
    monkeypatch.setattr(refine, 'resolve_path', lambda path: tmp_path)
    monkeypatch.setattr(config, 'load_config', lambda *args: type('Config', (), {'out_dir': '.'})())
    with db.connect() as con:
        for uid in ['owner', 'other']:
            con.execute('INSERT INTO users(id,name,email,password_hash,role,status,created_at) VALUES(?,?,?,?,?,?,?)',
                        (uid, uid, uid+'@example.test', 'unused', 'LEARNER', 'active', 1))
        con.execute('INSERT INTO videos(id,filename,path,fps,frame_count,uploaded_at,user_id,match_type) VALUES(?,?,?,?,?,?,?,?)',
                    ('v', 'test.mp4', 'test.mp4', 30, 100, 1, 'owner', 'singles'))
        con.execute("INSERT INTO rally_labels(id,video_id,source,start_frame,end_frame) VALUES('r','v','human',0,10)")
        con.execute("INSERT INTO overlays VALUES('v','pass2',0,?)", (db.dumps([point(0)]),))
    hm._cache.clear()
    return tmp_path


def test_content_revision_invalidates_cache_without_mutating_data(source):
    d = hm.get_heatmap('v')
    assert len(d['players']) == 2
    assert hm.get_heatmap('v') is d
    with db.connect() as con:
        con.execute("UPDATE overlays SET payload=? WHERE video_id='v'", (db.dumps([point(0), point(1)]),))
    newer = hm.get_heatmap('v')
    assert newer['sourceRevision'] != d['sourceRevision']
    assert newer['players'][0]['observedSeconds'] > d['players'][0]['observedSeconds']
    (source/'v.json').write_text(json.dumps({'partial': True}), encoding='utf-8')
    assert hm.get_heatmap('v')['status'] == 'processing'


def test_cached_ranges_are_separate_and_buffer_is_bounded(source):
    for i in range(12):
        hm.get_heatmap('v', i, i+1)
    assert len(hm._cache) == 8
    assert hm.get_heatmap('v', 5, 6)['players'][0]['observedSeconds'] == 0


def test_endpoint_ownership_and_range_validation(source):
    app = FastAPI()
    app.middleware('http')(authz.authenticate_request)
    app.include_router(annotate.router, prefix='/api')
    token = lambda uid: {'Authorization': 'Bearer '+security.create_access_token({'id': uid, 'role': 'LEARNER', 'auth_version': 0})}
    with TestClient(app) as client:
        assert client.get('/api/videos/v/player-heatmap').status_code == 401
        assert client.get('/api/videos/v/player-heatmap', headers=token('other')).status_code == 404
        assert client.get('/api/videos/missing/player-heatmap', headers=token('owner')).status_code == 404
        for query in ['?start_frame=1', '?start_frame=-1&end_frame=3', '?start_frame=9&end_frame=2', '?start_frame=0&end_frame=999999999', '?start_frame=nan&end_frame=4']:
            assert client.get('/api/videos/v/player-heatmap'+query, headers=token('owner')).status_code == 422
        response = client.get('/api/videos/v/player-heatmap?start_frame=0&end_frame=10', headers=token('owner'))
        assert response.status_code == 200, response.text
        assert response.json()['expectedSeconds'] == pytest.approx(11/30, abs=1e-6)
