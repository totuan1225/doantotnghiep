import numpy as np
import pytest

from ..phase_geometry import net_faults, measure_net
from .synth import blank


def fault_scene(fps=30):
    td = blank(3, fps=fps, f0=100)
    td.net_geometry = dict(width=1920, x0=500, x1=1500, slope=0,
                           intercept=330, ground_offset=72)
    td.observed_px = np.full((td.n, 2), np.nan)
    # Observed shot rises to the near face of the tape, then falls back.
    for seconds, y in ((.5,500),(.6,460),(.7,410),(.8,370),(.9,347),
                       (1.,334),(1.2,360),(1.3,390),(1.4,412),(1.5,420)):
        td.observed_px[round(seconds*fps)] = [980,y]
    return td


@pytest.mark.parametrize('fps',[25,30,60])
def test_observed_same_side_net_failure_has_terminal(fps):
    td=fault_scene(fps)
    result=net_faults(td)
    assert len(result)==1
    assert result[0]['frame']==100+round(1.4*fps)
    assert result[0]['source']=='image_net_fault_v1'


@pytest.mark.parametrize('case',['unknown_geometry','missing_tail','clearance','opponent','later_return','only_predictions'])
def test_ambiguous_or_continuing_flight_cannot_end_point(case):
    td=fault_scene()
    if case=='unknown_geometry':td.net_geometry=None
    elif case=='missing_tail':td.observed_px[31:]=np.nan
    elif case=='clearance':td.observed_px[30]=[980,310]
    elif case=='later_return':td.observed_px[48:50]=[980,300]
    elif case=='only_predictions':
        td.ball_px=td.observed_px.copy();td.observed_px[:]=np.nan
    else:
        td.players[1]=np.tile([3,3.],(td.n,1))
        td.player_box[1]=np.tile([950,280,1020,420.],(td.n,1))
        td.player_kp[1]=np.tile([980.,350.],(td.n,17,1))
    assert net_faults(td)==[]


def test_painted_line_without_mesh_is_not_a_net():
    image=np.zeros((1080,1920,3),np.uint8)
    image[330:334]=255
    assert measure_net(image,np.eye(3)) is None
