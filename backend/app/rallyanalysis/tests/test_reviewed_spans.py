import copy
import json

import pytest

from ... import db
from ...api import annotate
from ...cv import overlays
from .. import readiness
from ..reviewed_spans import apply_reviews
from .test_waiting_segments import stored_candidates


def segment(a, b):
    return dict(start_frame=a, end_frame=b, ball_end_frame=b-5, player_end_frame=b-5)


def label(edits):
    return dict(id='window', meta=json.dumps({'analysis_review': {
        'version': 1, 'source': 'agent_video_review', 'evidence': ['raw frames'], 'edits': edits}}))


def edit(sources, replacements):
    return dict(source_spans=sources, segments=replacements, reason='video_review')


def test_split_merge_exclude_preserves_unrelated_ids_and_does_not_mutate_inputs():
    spans = [dict(segment(a, b), id=f'window_s{i}', window_id='window')
             for i, (a, b) in enumerate(((0, 300), (330, 400), (410, 500), (530, 600), (630, 700)))]
    edits = [edit([[0, 300]], [segment(0, 100), segment(200, 300)]),
             edit([[330, 400], [410, 500]], [segment(350, 490)]), edit([[530, 600]], [])]
    original = copy.deepcopy(spans)
    excluded = []
    result = apply_reviews(spans, [label(edits)], excluded=excluded)
    assert [(s['start_frame'], s['end_frame']) for s in result] == [(0,100),(200,300),(350,490),(630,700)]
    assert [s['id'] for s in result] == ['window_s0','window_s0_review1','window_s1','window_s4']
    assert excluded == [dict(start_frame=a,end_frame=b,reason='video_review')
                        for a,b in ((101,199),(330,349),(491,500),(530,600))]
    assert spans == original


@pytest.mark.parametrize('defect', ['stale', 'overlap', 'outside', 'fractional', 'bad_cutoff',
                                     'missing_source', 'duplicate', 'unreviewed', 'manual'])
def test_invalid_or_stale_review_is_atomic_and_manual_windows_win(defect):
    spans = [dict(segment(a,b),window_id='window') for a,b in ((0,100),(200,300),(400,500))]
    edits = [edit([[0,100]],[segment(0,90)]),edit([[200,300]],[segment(210,290)])]
    if defect=='stale': edits[1]['source_spans']=[[201,300]]
    elif defect=='overlap': edits[1]['segments']=[segment(210,260),segment(250,290)]
    elif defect=='outside': edits[1]['segments']=[segment(190,290)]
    elif defect=='fractional': edits[1]['segments'][0]['start_frame']=210.5
    elif defect=='bad_cutoff': edits[1]['segments'][0]['player_end_frame']=301
    elif defect=='missing_source': edits[1]['source_spans']=[]
    elif defect=='duplicate': edits.append(edits[0])
    elif defect=='unreviewed': edits=[edit([[0,100],[400,500]],[segment(0,500)])]
    row=label(edits)
    if defect=='manual':
        meta=json.loads(row['meta']);meta['user_drawn']=True;row['meta']=json.dumps(meta)
    excluded=[]
    assert apply_reviews(spans,[row],excluded=excluded)==spans
    assert excluded==[]


def test_api_and_readiness_use_same_review_and_stable_sibling_ids(stored_candidates):
    _,path=stored_candidates
    records=[dict(pass1_window_id='window',pass1_start_frame=0,pass1_end_frame=900,
                  refined_start_frame=a,refined_end_frame=b,verdict='rally')
             for a,b in ((0,300),(330,400),(410,500),(530,600),(630,700))]
    path.write_text(json.dumps({'records':records}),encoding='utf8')
    overlays.clear('wait-test','pass2')
    edits=[edit([[0,300]],[segment(0,100),segment(200,300)]),
           edit([[330,400],[410,500]],[segment(350,490)]),edit([[530,600]],[])]
    with db.connect() as con:
        con.execute("UPDATE rally_labels SET meta=? WHERE id='window'",(label(edits)['meta'],))
    api=annotate.get_refined('wait-test')
    ready=readiness._get_rallies('wait-test')
    expected=[(0,100),(200,300),(350,490),(630,700)]
    assert [(r['start_frame'],r['end_frame']) for r in api['rallies']]==expected
    assert sorted((r['start_frame'],r['end_frame']) for w in api['windows'] for r in w['segments'])==expected
    assert [(r['start_frame'],r['end_frame']) for r in ready]==expected
    assert [r['id'] for r in ready]==['window_s0','window_s0_review1','window_s1','window_s4']
    assert api['excluded_rallies']==[dict(start_frame=a,end_frame=b,reason='video_review')
                                    for a,b in ((101,199),(330,349),(491,500),(530,600))]
    assert api['rallies'][0]['player_end_frame']==95


def test_audited_extension_can_restore_live_tail_only_inside_processed_window():
    spans=[dict(segment(100,150),window_id='window')]
    change=edit([[100,150]],[segment(100,210)])
    change['context_span']=[100,220]
    row=label([change]);row.update(start_frame=80,end_frame=250)
    excluded=[]
    assert apply_reviews(spans,[row],excluded=excluded)[0]['end_frame']==210
    assert excluded==[]
    row['end_frame']=180
    assert apply_reviews(spans,[row])==spans
    row['end_frame']=250
    other=dict(segment(200,230),window_id='other')
    assert apply_reviews(spans+[other],[row])==spans+[other]


def test_return_before_serve_is_excluded_without_shifting_source_frames_or_siblings():
    spans=[dict(segment(a,b),window_id='window',id=f'window_s{i}')
           for i,(a,b) in enumerate(((914,1257),(1543,2394)))]
    corrected=dict(start_frame=1050,end_frame=1257,ball_end_frame=1247,player_end_frame=1247)
    excluded=[]
    result=apply_reviews(spans,[label([edit([[914,1257]],[corrected])])],excluded=excluded)
    assert result[0]==dict(corrected,window_id='window',id='window_s0')
    assert result[1]==spans[1]
    assert excluded==[dict(start_frame=914,end_frame=1049,reason='video_review')]


@pytest.mark.parametrize('defect', [None, 'no_reader', 'gap', 'endpoints', 'overlap'])
def test_external_context_requires_dense_processed_frames_and_preserves_siblings(defect):
    spans = [dict(segment(100,150),window_id='window',id='window_s0'),
             dict(segment(250,300),window_id='other',id='other')]
    change = edit([[100,150]], [segment(120,210)])
    change['context_span'] = [100,210]
    row = label([change]);row.update(start_frame=80,end_frame=140)
    frames = list(range(100,211))
    if defect == 'gap':frames.remove(170)
    if defect == 'endpoints':frames=[100,210]
    if defect == 'overlap':
        change['context_span']=[100,260]
        change['segments']=[segment(120,260)]
        frames=list(range(100,261))
        row=label([change]);row.update(start_frame=80,end_frame=140)
    class Reader:
        def read_range(self,a,b):return [{'f':f} for f in frames if a<=f<=b]
    excluded=[]
    result=apply_reviews(spans,[row],excluded=excluded,
                         context_reader=None if defect=='no_reader' else Reader())
    if defect:
        assert result==spans and excluded==[]
    else:
        assert result==[dict(segment(120,210),window_id='window',id='window_s0'),spans[1]]
        assert excluded==[dict(start_frame=100,end_frame=119,reason='video_review')]


def test_api_and_readiness_restore_audited_tail_only_after_pass2_fills_gap(stored_candidates):
    _,path=stored_candidates
    path.write_text(json.dumps({'records':[
        dict(pass1_window_id='window',pass1_start_frame=0,pass1_end_frame=90,
             refined_start_frame=0,refined_end_frame=100,verdict='rally')]}),encoding='utf8')
    overlays.clear('wait-test','pass2')
    change=edit([[0,100]],[segment(30,120)]);change['context_span']=[0,120]
    with db.connect() as con:
        con.execute('UPDATE rally_labels SET end_frame=90,meta=? WHERE id=?',
                    (label([change])['meta'],'window'))
    # Missing frames must not be mistaken for a processed context.
    overlays.write_entries('wait-test','pass2',[{'f':f,'players':[]} for f in range(101)])
    assert [(r['start_frame'],r['end_frame']) for r in annotate.get_refined('wait-test')['rallies']]==[(0,100)]
    assert [(r['start_frame'],r['end_frame']) for r in readiness._get_rallies('wait-test')]==[(0,100)]
    overlays.write_entries('wait-test','pass2',[{'f':f,'players':[]} for f in range(101,121)])
    api=annotate.get_refined('wait-test');ready=readiness._get_rallies('wait-test')
    assert [(r['start_frame'],r['end_frame']) for r in api['rallies']]==[(30,120)]
    assert [(r['id'],r['start_frame'],r['end_frame']) for r in ready]==[('window',30,120)]
    assert api['excluded_rallies']==[dict(start_frame=0,end_frame=29,reason='video_review')]


def test_single_removed_frame_is_not_confused_with_an_empty_range():
    spans=[dict(segment(10,30),window_id='window')]
    excluded=[]
    apply_reviews(spans,[label([edit([[10,30]],[segment(11,29)])])],excluded=excluded)
    assert excluded==[dict(start_frame=f,end_frame=f,reason='video_review') for f in (10,30)]


def test_api_and_readiness_keep_corrected_serve_start_and_exclude_cached_prefix(stored_candidates):
    _,path=stored_candidates
    path.write_text(json.dumps({'records':[
        dict(pass1_window_id='window',pass1_start_frame=0,pass1_end_frame=300,
             refined_start_frame=0,refined_end_frame=90,verdict='rally')]}),encoding='utf8')
    overlays.clear('wait-test','pass2')
    with db.connect() as con:
        con.execute("UPDATE rally_labels SET meta=? WHERE id='window'",
                    (label([edit([[0,90]],[segment(30,90)])])['meta'],))
    api=annotate.get_refined('wait-test')
    ready=readiness._get_rallies('wait-test')
    assert [(r['start_frame'],r['end_frame']) for r in api['rallies']]==[(30,90)]
    assert [(r['id'],r['start_frame'],r['end_frame']) for r in ready]==[('window',30,90)]
    assert api['excluded_rallies']==[dict(start_frame=0,end_frame=29,reason='video_review')]


def test_split_new_serve_preserves_prior_start_review_and_sibling_ids(stored_candidates):
    _,path=stored_candidates
    ranges=((914,1257),(1543,2394),(2513,2906))
    path.write_text(json.dumps({'records':[
        dict(pass1_window_id='window',pass1_start_frame=864,pass1_end_frame=5070,
             refined_start_frame=a,refined_end_frame=b,verdict='rally')
        for a,b in ranges]}),encoding='utf8')
    overlays.clear('wait-test','pass2')
    prior=dict(start_frame=1050,end_frame=1257,ball_end_frame=1247,player_end_frame=1247)
    first=dict(start_frame=1543,end_frame=1776,ball_end_frame=1764,player_end_frame=1764)
    second=dict(start_frame=1980,end_frame=2295,ball_end_frame=2283,player_end_frame=2283)
    edits=[edit([[914,1257]],[prior]),edit([[1543,2394]],[first,second])]
    with db.connect() as con:
        con.execute("UPDATE rally_labels SET meta=? WHERE id='window'",(label(edits)['meta'],))
    api=annotate.get_refined('wait-test')
    ready=readiness._get_rallies('wait-test')
    assert [(r['start_frame'],r['end_frame']) for r in api['rallies']]==[
        (1050,1257),(1543,1776),(1980,2295),(2513,2906)]
    assert [(r['start_frame'],r['end_frame']) for r in ready]==[
        (r['start_frame'],r['end_frame']) for r in api['rallies']]
    assert [r['id'] for r in ready]==['window_s0','window_s1','window_s1_review1','window_s2']
    assert api['excluded_rallies']==[dict(start_frame=a,end_frame=b,reason='video_review')
                                    for a,b in ((914,1049),(1777,1979),(2296,2394))]
