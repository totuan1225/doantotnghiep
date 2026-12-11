from ..match_type_preview import classify_samples


def test_doubles_survive_a_missing_fourth_player():
    assert classify_samples([(2,1)]*6+[(1,1)]*6)=='doubles'


def test_singles_need_repeated_both_side_observations():
    assert classify_samples([(1,1)]*12)=='singles'
    assert classify_samples([(1,0)]*12) is None
    assert classify_samples([(0,0)]*12) is None
    assert classify_samples([(1,1)]*4+[(0,0)]*8) is None


def test_one_spectator_like_blip_or_too_few_samples_cannot_decide_format():
    assert classify_samples([(2,1)]+[(1,1)]*11) is None
    assert classify_samples([(1,1)]*2) is None
