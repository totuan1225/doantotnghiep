from copy import deepcopy

import numpy as np
import pytest

from ..temporal_players import TemporalPlayerReconciler


def image(color=(50,140,210)):
    frame=np.zeros((130,170,3),np.uint8);frame[20:110,20:110]=color
    return frame


def observation(pid=4):
    return {'id':pid,'num':pid,'tg':1 if pid else None,'team':'far','track_id':4,
            'box':[40,30,65,95],'kp':[[48,40]],'kp_conf':[.9],
            'detection_confidence':.9,'cxy':[2,3]}


def test_short_observed_gap_uses_both_stable_ends_and_preserves_measurements():
    r=TemporalPlayerReconciler();entries=[]
    unknown=observation(None);original=deepcopy(unknown)
    for f in range(5):
        e={'f':f,'players':[] if f==2 else [observation()],
           'unidentified_players':[unknown] if f==2 else []}
        r.observe(image(),e);entries.append(e)
    p=entries[2]['players'][0]
    assert p['id']==4 and p['identity_source']=='temporal_bracket'
    for key in ('box','kp','kp_conf','detection_confidence','cxy','track_id'):
        assert p[key]==original[key]
    assert r.restored==1 and unknown==original


@pytest.mark.parametrize('defect',['different_body','overlap','missing_detection','wrong_team','wrong_position','source_gap'])
def test_reconciliation_does_not_invent_or_transfer_a_body(defect):
    r=TemporalPlayerReconciler();entries=[]
    for f in range(5):
        unknown=observation(None)
        e={'f':f+(10 if defect=='source_gap' and f>2 else 0),'players':[] if f==2 else [observation()],
           'unidentified_players':[unknown] if f==2 else []}
        if f==2:
            if defect=='overlap':e['players']=[observation(3)]
            elif defect=='missing_detection':e['unidentified_players']=[]
            elif defect=='wrong_team':unknown['team']='near'
            elif defect=='wrong_position':unknown['box']=[110,30,135,95]
        r.observe(image((220,0,0)) if f==2 and defect=='different_body' else image(),e)
        entries.append(e)
    assert not any(p['id']==4 for p in entries[2]['players'])
    assert r.restored==0


def test_long_or_unbracketed_loss_stays_unknown():
    r=TemporalPlayerReconciler();middle=[]
    for f in range(14):
        unknown=2<=f<=11
        e={'f':f,'players':[] if unknown else [observation()],
           'unidentified_players':[observation(None)] if unknown else []}
        r.observe(image(),e)
        if unknown:middle.append(e)
    assert r.restored==0 and all(not e['players'] for e in middle)


def test_intermittent_single_frame_labels_do_not_break_a_short_bracket():
    r=TemporalPlayerReconciler();entries=[]
    for f in range(8):
        missing=f in (2,4,5)
        e={'f':f,'players':[] if missing else [observation()],
           'unidentified_players':[observation(None)] if missing else []}
        r.observe(image(),e);entries.append(e)
    assert all(e['players'][0]['id']==4 for e in entries)


def test_reconciled_labels_cannot_seed_an_unbounded_chain():
    r=TemporalPlayerReconciler();middle=[]
    for f in range(5):
        p=observation()
        if f<2:p['identity_source']='temporal_bracket'
        e={'f':f,'players':[] if f==2 else [p],'unidentified_players':[observation(None)] if f==2 else []}
        r.observe(image(),e);middle.append(e)
    assert not middle[2]['players']
