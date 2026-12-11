from types import SimpleNamespace

import numpy as np

from app.cv.ball_filter import BallFrameFilter
from app.cv.pass2 import _ball_player_key


def test_filter_persistence_does_not_merge_unknown_people_or_player_ids():
    observations=[SimpleNamespace(slot=None,track_id=1),SimpleNamespace(slot=None,track_id=2),SimpleNamespace(slot=1,track_id=3)]
    keys=[_ball_player_key(o) for o in observations]
    assert len(set(keys))==3
    filter=BallFrameFilter(np.eye(3),30,persist_frames=3)
    box=(0,0,100,100)
    candidate=SimpleNamespace(x=50,y=40)
    for frame in range(2):
        assert filter.filter(frame,[candidate],[(keys[0],box)])
    assert filter.filter(2,[candidate],[(keys[1],box)])
    assert filter.filter(2,[candidate],[(keys[2],box)])
    assert not filter.filter(2,[candidate],[(keys[0],box)])


def test_confirmed_person_key_survives_tracker_reset():
    assert _ball_player_key(SimpleNamespace(slot=4,track_id=1))==_ball_player_key(SimpleNamespace(slot=4,track_id=99))
