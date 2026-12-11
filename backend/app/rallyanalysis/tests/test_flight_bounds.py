import pytest

from ..flight_bounds import observed_flight_end


def flight(start=20, end=28, *, source='motion_component_v3', speed=12):
    return [dict(f=f,ball_visual=dict(status='observed',source=source,
                                     x=300+(f-start)*speed,y=200+(f-start)*3))
            for f in range(start,end+1)]


@pytest.mark.parametrize('fps',[25,30,60])
def test_lost_world_does_not_cut_a_measured_flight_before_terminal(fps):
    entries=flight()
    assert observed_flight_end(entries,0,50,10,fps,terminal=30)==30
    assert all('world' not in e and 'ball' not in e for e in entries)


def test_airborne_court_exit_keeps_image_observations_without_extending_playback():
    entries=flight(end=40)
    assert observed_flight_end(entries,0,35,10)==35
    assert observed_flight_end(entries,0,50,10)==40


@pytest.mark.parametrize('defect',['stationary','two_points','uncertain','predicted','gap','turn'])
def test_missing_predictions_stationary_retrieval_and_ambiguous_tracks_cannot_extend(defect):
    entries=flight()
    if defect=='stationary':entries=flight(speed=0)
    elif defect=='two_points':entries=entries[:2]
    elif defect=='uncertain':
        for e in entries:e['ball_visual']['status']='uncertain'
    elif defect=='predicted':
        for e in entries:e['ball_visual']['source']='kalman_prediction'
    elif defect=='gap':entries=entries[::8]
    elif defect=='turn':
        for i,e in enumerate(entries):e['ball_visual']['x']=300+(i%2)*30
    assert observed_flight_end(entries,0,50,10)==10


def test_dead_out_bounce_blocks_later_rebound_and_pickup_even_with_rejected_world():
    out=dict(f=9,evt=dict(kind='bounce',**{'in':False},terminal_evidence=dict(valid=False)))
    assert observed_flight_end([out]+flight(),0,50,10)==10
    assert observed_flight_end(flight(),0,50,10,terminal=9)==10


def test_late_terminal_does_not_invent_a_long_missing_flight_to_the_landing():
    assert observed_flight_end(flight(),0,80,10,terminal=60)==28
