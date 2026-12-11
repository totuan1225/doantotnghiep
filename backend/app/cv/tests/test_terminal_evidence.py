import copy

from app.cv.terminal_evidence import annotate_terminal_evidence
from app.rallyanalysis.active_play import trim_active_play_spans_with_ball_end, player_end_frame


def flight():
    points=[]
    for f in range(10,121):
        y=2+(f-10)*.08
        points.append(dict(f=f,ball=[300,100+y*20,None,.9],world=[3,y],obs=True))
    return points


def test_predicted_double_bounce_does_not_end_play_and_legacy_remains_readable():
    entries=flight()
    entries[30]['evt']={'kind':'bounce','in':True,'side':'far'}
    entries[40]['evt']={'kind':'bounce','in':True,'side':'far'}
    entries[30]['obs']=False
    legacy=copy.deepcopy(entries)
    assert annotate_terminal_evidence(entries,30)==1
    assert entries[40]['evt']['terminal_evidence']['valid'] is False
    assert trim_active_play_spans_with_ball_end(entries,0,150)[-1][1]==150
    assert player_end_frame(entries,0,150,30)==150
    assert 'terminal_evidence' not in legacy[40]['evt']


def test_observed_return_contradicts_alleged_terminal_pair():
    entries=flight()
    for entry in entries:
        if entry['f']>=60:
            entry['world'][1]=8+(entry['f']-60)*.05
            entry['ball'][1]=100+entry['world'][1]*20
    entries[30]['evt']={'kind':'bounce','in':True,'side':'far'}
    entries[40]['evt']={'kind':'bounce','in':True,'side':'far'}
    assert annotate_terminal_evidence(entries,30)==1
    assert entries[40]['evt']['terminal_evidence']['reason']=='observed_return_after_double_bounce'


def test_real_double_bounce_without_a_return_still_ends_play():
    entries=flight()[:50]
    entries[30]['evt']={'kind':'bounce','in':True,'side':'far'}
    entries[40]['evt']={'kind':'bounce','in':True,'side':'far'}
    assert annotate_terminal_evidence(entries,30)==0
    assert trim_active_play_spans_with_ball_end(entries,0,90)[-1][1]<90


def test_manual_event_is_not_overridden():
    entries=flight()
    entries[30]['evt']={'kind':'bounce','in':True,'side':'far'}
    entries[40]['evt']={'kind':'bounce','in':True,'side':'far','source':'manual'}
    entries[30]['obs']=False
    assert annotate_terminal_evidence(entries,30)==0
