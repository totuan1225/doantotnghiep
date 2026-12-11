import copy
import cv2
import numpy as np
import pytest

from ...cv.court import COURT_W, COURT_L
from ..metric_evidence import (observed_centre, terminal_winner, line_alignment,
                               compute_evidence_summary, calibration_quality)


def test_export_never_fills_missing_metrics_or_counts_pose_peaks_as_shots(tmp_path,monkeypatch):
    from ... import db,match_export
    monkeypatch.setattr(db,'DB_PATH',tmp_path/'metrics.db')
    db.init_db()
    with db.connect() as con:
        con.execute('INSERT INTO videos(id,filename,path,fps,uploaded_at) VALUES(?,?,?,?,?)',
                    ('v','v.mp4','/no/media.mp4',30,0))
    monkeypatch.setattr(match_export,'get_analyzable_rallies',lambda *_:[])
    monkeypatch.setattr(match_export,'get_match_summary',lambda *_:dict(status='needs_review',
        total_shots=None,forward_pressure_pct=None,finishing_ability_pct=None,
        metric_quality=dict(version=1,calibration=dict(status='unknown'))))
    exported=match_export.build_isports_match_json('v')
    assert exported['version']=='2.1'
    assert exported['matchSummary']['totalShots'] is None
    assert exported['matchSummary']['tacticalHighlights']['forwardPressurePct'] is None
    assert exported['matchSummary']['tacticalHighlights']['finishingAbilityPct'] is None
    assert exported['matchSummary']['playerMetrics']['P1']['distanceCoveredMeters'] is None
    assert exported['court']['calibrationStatus']=='unknown'
    assert exported['video']['status']=='needs_review'


def test_export_preserves_real_zero_instead_of_inventing_defaults(tmp_path,monkeypatch):
    from ... import db,match_export
    monkeypatch.setattr(db,'DB_PATH',tmp_path/'zero.db');db.init_db()
    with db.connect() as con:
        con.execute('INSERT INTO videos(id,filename,path,fps,uploaded_at) VALUES(?,?,?,?,?)',
                    ('v','v.mp4','/no/media.mp4',30,0))
    monkeypatch.setattr(match_export,'get_analyzable_rallies',lambda *_:[])
    monkeypatch.setattr(match_export,'get_match_summary',lambda *_:dict(
        total_shots=0,forward_pressure_pct=0,finishing_ability_pct=0,player_distances_m=dict(P1=0)))
    got=match_export.build_isports_match_json('v')['matchSummary']
    assert got['totalShots']==0
    assert got['tacticalHighlights']==dict(forwardPressurePct=0,finishingAbilityPct=0)
    assert got['playerMetrics']['P1']['distanceCoveredMeters']==0


def test_selected_but_unprocessed_rallies_remain_in_detected_total(tmp_path,monkeypatch):
    from ... import db
    from .. import match_summary as module
    from .. import metric_evidence
    monkeypatch.setattr(db,'DB_PATH',tmp_path/'partial.db');db.init_db()
    with db.connect() as con:
        con.execute('INSERT INTO videos(id,filename,path,fps,uploaded_at) VALUES(?,?,?,?,?)',
                    ('v','v.mp4','/no/media.mp4',30,0))
    selected=[dict(id='a',start_frame=0,end_frame=60),dict(id='b',start_frame=90,end_frame=150)]
    monkeypatch.setattr(module,'get_analyzable_rallies',lambda *a,**k:selected[:1])
    monkeypatch.setattr(module,'_get_rallies',lambda *a,**k:selected)
    monkeypatch.setattr(metric_evidence,'canonical_context',lambda *a,**k:({'a':60,'b':150},[]))
    got=module.get_match_summary('v')
    assert got['total_rallies']==2 and got['processed_rallies']==1
    assert len(got['rally_metrics'])==2
    assert got['rally_metrics'][1]['outcome_status']=='unknown'
    assert got['total_shots'] is None
    from ...refine import io_loaders
    def malformed(*_):raise ValueError('invalid saved matrix')
    monkeypatch.setattr(io_loaders,'load_homography',malformed)
    assert module.get_match_summary('v')['metric_quality']['calibration']['status']=='unknown'


def test_predicted_ball_cannot_confirm_terminal():
    event=dict(version=1,source='image_net_fault_v1',impact_frame=20,frame=30)
    entries=[dict(f=f,ball=[100,200,3,.99],obs=False,interp=True) for f in (20,30)]
    assert terminal_winner(entries,0,40,[event])[0] is None
    for e in entries:e['obs']=True;e['interp']=False
    assert terminal_winner(entries,0,40,[event])==('far',30,'image_net_fault_v1')
    assert terminal_winner(entries,0,29,[event])[0] is None


@pytest.mark.parametrize('bad',[None,dict(status='occluded'),dict(status='observed',x=float('nan'),y=2)])
def test_missing_or_nonfinite_visual_is_unknown(bad):
    assert observed_centre(dict(ball_visual=bad)) is None


def test_visual_measurement_can_support_terminal_when_raw_was_missing():
    entries=[dict(f=f,ball_visual=dict(status='observed',x=900,y=330+f)) for f in (20,30)]
    proof=dict(version=1,source='image_net_fault_v1',impact_frame=20,frame=30)
    assert terminal_winner(entries,0,40,[proof])[0]=='far'
    proof['source']='prediction'
    assert terminal_winner(entries,0,40,[proof])[0] is None


def court_image():
    image=np.full((800,900,3),(160,90,40),np.uint8)
    H=np.array([[COURT_W/600,0,-100*COURT_W/600],[0,COURT_L/600,-100*COURT_L/600],[0,0,1.]])
    from ...cv.court import NET_Y,KITCHEN
    for y in (0,NET_Y-KITCHEN,NET_Y+KITCHEN,COURT_L):
        iy=round(100+y*600/COURT_L)
        cv2.line(image,(100,iy),(700,iy),(255,255,255),3)
    for x in (100,700):cv2.line(image,(x,100),(x,700),(255,255,255),3)
    return image,H


def test_calibration_compares_paint_and_rejects_shift_or_singular_matrix():
    image,H=court_image()
    assert min(line_alignment(image,H))>.9
    shifted=H.copy();shifted[1,2]+=.9
    assert min(line_alignment(image,shifted))<.3
    assert line_alignment(image,np.zeros((3,3))) is None
    assert calibration_quality(dict(path='/nonexistent/video.mp4'),H)['status']=='unknown'


def players(swap=False):
    return [dict(id=i,team=('far' if (i<3)==swap else 'near'),
                 cxy=[2,2 if (i<3)==swap else 11],observation_source='full_frame') for i in (1,2,3,4)]


def test_partial_outcomes_use_rosters_after_side_switch_and_keep_unknown_totals():
    rallies=[dict(id='a',start_frame=0,end_frame=40),dict(id='b',start_frame=60,end_frame=100),
             dict(id='c',start_frame=120,end_frame=160)]
    overlay={}
    for r,swap in zip(rallies,(False,True,True)):
        overlay[r['id']]=[dict(f=f,players=players(swap),world=[3,4],
            ball_visual=dict(status='observed',x=900,y=330+f)) for f in range(r['start_frame'],r['end_frame']+1)]
    terminals=[dict(version=1,source='image_net_fault_v1',impact_frame=a,frame=b) for a,b in ((20,30),(80,90))]
    source=copy.deepcopy(overlay)
    got=compute_evidence_summary(dict(id='v',fps=30,frame_count=180),rallies,overlay,
                                 dict(a=30,b=90,c=160),terminals,dict(status='rejected',reason='court_lines_misaligned'))
    assert got['team_a']['score']==got['team_b']['score']==1
    assert got['determined_rallies']==2 and got['unknown_rallies']==1
    assert got['switched_sides']
    assert got['total_shots'] is None and got['primary_player_distance_m'] is None
    assert got['forward_pressure_pct'] is None and got['finishing_ability_pct'] is None
    assert got['rally_metrics'][0]['ball_end_frame']==30
    assert got['rally_metrics'][2]['outcome_status']=='unknown'
    assert source==overlay


def test_last_ball_point_and_empty_clip_never_create_a_win_or_zero_shot_total():
    r=dict(id='a',start_frame=0,end_frame=40)
    e=[dict(f=10,world=[3,4],players=players())]
    got=compute_evidence_summary(dict(id='v',fps=30),[r],dict(a=e),dict(a=40),[],dict(status='unknown'))
    assert got['team_a']['score'] is None and got['determined_rallies']==0
    assert got['total_shots'] is None


def test_measured_movement_is_estimated_only_with_alignment_and_pose_coverage():
    r=dict(id='a',start_frame=0,end_frame=60)
    entries=[]
    for f in range(61):
        ps=players()
        for p in ps:p['cxy'][0]=2+f/60
        entries.append(dict(f=f,players=ps))
    got=compute_evidence_summary(dict(id='v',fps=30),[r],dict(a=entries),dict(a=60),[],dict(status='passed'))
    assert all(.9<d<1.1 for d in got['player_distances_m'].values())
    assert got['metric_quality']['distance']['status']=='estimated'
    for e in entries[:30]:e['players']=[]
    got=compute_evidence_summary(dict(id='v',fps=30),[r],dict(a=entries),dict(a=60),[],dict(status='passed'))
    assert got['player_distances_m']=={}
