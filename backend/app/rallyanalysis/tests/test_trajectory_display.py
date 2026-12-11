import copy

import pytest

from ..trajectory_display import trajectory_end_frame
from .test_waiting_segments import stored_candidates


def rolling(fps=30, width=1920):
    scale = width/1920
    points = [dict(f=f, ball=[scale*(400+15*(f/fps-2)), scale*350, None, .9],
                   world=[3, 10, None], obs=True)
              for f in range(2*fps, 3*fps+1)]
    points[0]['evt'] = {'kind': 'bounce', 'in': True, 'side': 'near'}
    return points


@pytest.mark.parametrize('fps',[25,30,60])
@pytest.mark.parametrize('width',[960,1920])
def test_observed_straight_slow_landing_tail_is_hidden_without_changing_data(fps,width):
    points=rolling(fps,width); before=copy.deepcopy(points)
    assert trajectory_end_frame(points,0,4*fps,3*fps,fps,width)==2*fps
    assert points==before


@pytest.mark.parametrize('defect',['no_landing','later_hit','sparse','predicted','curved','fast','rejected','low_conf','no_motion'])
def test_live_or_uncertain_motion_is_not_rolling(defect):
    points=rolling()
    if defect=='no_landing': points[0].pop('evt')
    elif defect=='later_hit': points[-1]['evt']={'kind':'hit'}
    elif defect=='sparse': points=points[::8]
    elif defect=='predicted':
        for p in points: p['interp']=True
    elif defect=='curved':
        for p in points: p['ball'][1]+=30*((p['f']-60)/30)**2
    elif defect=='fast':
        for p in points: p['ball'][0]+=200*(p['f']-60)/30
    elif defect=='rejected': points[0]['evt']['terminal_evidence']={'version':1,'valid':False}
    elif defect=='low_conf':
        for p in points: p['ball'][3]=.4
    elif defect=='no_motion':
        for p in points: p['ball'][0]=400
    assert trajectory_end_frame(points,0,120,90)==90


def test_terminal_out_cut_and_legacy_missing_data():
    points=rolling()
    points[0]['evt']['in']=False
    assert trajectory_end_frame(points,0,120,90)==60
    assert trajectory_end_frame([],0,120,90)==90
    assert trajectory_end_frame([{'f':60,'ball':[None,0,None,.9]}],0,120,90)==90


def test_observed_return_across_net_vetoes_a_slow_roll_estimate():
    points=rolling()
    points.extend(dict(f=f,ball=[410,150,None,.9],world=[3,2,None],obs=True)
                  for f in (94,95,96))
    assert trajectory_end_frame(points,0,120,110)==110


def test_second_measured_bounce_stops_flight_but_rejected_event_does_not():
    points=rolling()
    points[15]['evt']={'kind':'bounce','in':True,'side':'near'}
    # Suppress the independent slow-tail estimator to isolate event evidence.
    points[10]['ball'][1]+=20
    assert trajectory_end_frame(points,0,120,90)==75
    points[15]['evt']['terminal_evidence']={'version':1,'valid':False}
    assert trajectory_end_frame(points,0,120,90)==90


def test_weak_intervening_hit_vetoes_an_observed_only_double_bounce():
    points=rolling()
    points[15]['evt']={'kind':'bounce','in':True,'side':'near'}
    points[10].update(obs=False,interp=True,evt={'kind':'hit'})
    before=copy.deepcopy(points)
    assert trajectory_end_frame(points,0,120,90)==90
    assert points==before


@pytest.mark.parametrize('weak',['confidence','world_fit','interpolated'])
def test_later_weak_returns_cannot_be_dropped_to_prove_point_end(weak):
    points=rolling()
    points[15]['evt']={'kind':'bounce','in':True,'side':'near'}
    for frames,y,pixel_y in [((94,95,96),2,150),((100,101,102),10,350)]:
        for f in frames:
            e=dict(f=f,ball=[410,pixel_y,None,.9],world=[3,y,None],obs=True)
            if weak=='confidence': e['ball'][3]=.4
            elif weak=='world_fit': e['obs']=False
            else: e['interp']=True
            points.append(e)
    assert trajectory_end_frame(points,0,120,110)==110


def test_api_windows_and_rallies_share_display_bound_only(stored_candidates):
    from ...api import annotate
    result=annotate.get_refined('wait-test')
    rallies=result['rallies']
    segments=[s for w in result['windows'] for s in w['segments']]
    assert rallies
    assert [(r['start_frame'],r['end_frame'],r['trajectory_end_frame']) for r in rallies] == [
        (s['start_frame'],s['end_frame'],s['trajectory_end_frame']) for s in segments]
    assert all(r['trajectory_end_frame'] <= r['ball_end_frame'] for r in rallies)
