import copy
import json

import pytest

from ..refined_bounds import record_frame_limits
from ..refined_bounds import adjust_record_spans, terminal_frame
from ...api import annotate
from .. import readiness
from .test_waiting_segments import stored_candidates


def records(fps=30):
    result=[{'pass1_window_id':'window','pass1_start_frame':0,'pass1_end_frame':20*fps,
             'refined_start_frame':int(a*fps),'refined_end_frame':int(b*fps),'verdict':'rally',
             'diagnostics':{'raw_segment':[a,b-1]}} for a,b in ((0,10.5),(10,20))]
    result[1]['diagnostics'].update(anchor_source='serve_contact',anchor_t=10.5,
        serve_gate_components={'pre_serve':.7,'contact':.6,'flight':1.,'landing':0.})
    return result


@pytest.mark.parametrize('fps',[30,60])
def test_valid_new_serve_separates_only_overlapping_padding(fps):
    data=records(fps);original=copy.deepcopy(data)
    limits=record_frame_limits(data,fps)
    assert limits=={0:(0,10*fps-1),1:(10*fps,20*fps)}
    assert data==original


@pytest.mark.parametrize('defect',['missing','rising_edge','weak_formation','no_flight','inside_previous_rally','live_into_preroll','late_anchor','large_overlap','different_window','nonoverlap'])
def test_uncertain_or_continuing_play_is_not_split_by_padding_rule(defect):
    data=records()
    if defect=='missing':data[1]['diagnostics']={}
    elif defect=='rising_edge':data[1]['diagnostics']['anchor_source']='rising_edge'
    elif defect=='weak_formation':data[1]['diagnostics']['serve_gate_components']['pre_serve']=.3
    elif defect=='no_flight':data[1]['diagnostics']['serve_gate_components']['flight']=.8
    elif defect=='inside_previous_rally':data[0]['diagnostics']['raw_segment'][1]=11
    elif defect=='live_into_preroll':data[0]['diagnostics']['raw_segment'][1]=10.2
    elif defect=='late_anchor':data[1]['diagnostics']['anchor_t']=12.5
    elif defect=='large_overlap':data[0]['refined_end_frame']=450
    elif defect=='different_window':data[1]['pass1_window_id']='other'
    else:data[0]['refined_end_frame']=290
    assert record_frame_limits(data,30)[0][1]==data[0]['refined_end_frame']


def test_manual_windows_keep_their_requested_ranges():
    data=records()
    assert record_frame_limits(data,30,{'window'})[0][1]==315


def test_new_policy_retains_serve_and_confirmed_terminal_only():
    rec={'refined_start_frame':100,'diagnostics':{
        'phase_policy_version':2,'phase_anchor_start_frame':110,
        'phase_terminal':{'version':1,'source':'image_net_fault_v1','frame':200}}}
    assert adjust_record_spans(rec,[(120,211,210)],30)==[(110,211,200)]
    assert terminal_frame(rec,110,211)==200
    assert adjust_record_spans(rec,[(180,211,210)],30)==[(180,211,200)]
    rec['diagnostics']['phase_policy_version']=1
    assert adjust_record_spans(rec,[(120,211,210)],30)==[(120,211,210)]


def test_api_and_readiness_share_nonoverlapping_limits_and_keep_ids(stored_candidates):
    _,path=stored_candidates
    data=records()
    path.write_text(json.dumps({'records':data}),encoding='utf-8')
    # No ball beyond the fixture's sparse samples: preserve the record's
    # boundary except for positive, independent evidence of the next serve.
    from ...cv import overlays
    overlays.clear('wait-test','pass2')
    api=annotate.get_refined('wait-test')['rallies']
    ready=readiness._get_rallies('wait-test')
    assert [(r['start_frame'],r['end_frame']) for r in api]==[(0,299),(300,600)]
    assert [(r['start_frame'],r['end_frame']) for r in ready]==[(0,299),(300,600)]
    assert [r['id'] for r in ready]==['window_s0','window_s1']
