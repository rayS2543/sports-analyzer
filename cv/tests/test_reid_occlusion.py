"""Occlusion decides which crops may vote on identity.

A mixed shirt from two overlapping players would swap or link the wrong people.
"""

import numpy as np

from var_cv import reid


def _player(tid, box):
    return {"track_id": tid, "bbox": box}


def test_boxes_that_share_exactly_thirty_percent_are_not_an_occlusion():
    a = [0, 0, 10, 10]
    on = [7, 0, 17, 10]  # 30 px of the 100 px box
    past = [7 - 1e-9, 0, 17, 10]

    assert reid._overlap(a, on) == 0.3
    assert reid._occluded([_player(1, a), _player(2, on)]) == set()
    assert reid._overlap(a, past) > reid.OVERLAP
    assert reid._occluded([_player(1, a), _player(2, past)]) == {0, 1}
    assert reid._overlap(a, [10, 0, 20, 10]) == 0.0  # shared edge only


def test_an_occlusion_stays_one_event_across_a_two_frame_hole_and_splits_after_three():
    box_a, box_b, apart = [0, 0, 10, 20], [6, 0, 16, 20], [40, 0, 50, 20]

    def frames(overlap_at):
        return [{"players": [_player(1, box_a), _player(2, box_b if k in overlap_at else apart)]}
                for k in range(6)]

    held = reid._events(frames({0, 1, 3, 4}))  # missing frame 2: gap of 2
    split = reid._events(frames({0, 1, 4, 5}))  # missing frames 2 and 3: gap of 3

    assert [(e[0], e[1], e[2], e[3]) for e in held] == [(1, 2, 0, 4)]
    assert [(e[0], e[1], e[2], e[3]) for e in split] == [(1, 2, 0, 1), (1, 2, 4, 5)]


def test_appearance_noise_needs_three_clean_crops_and_never_falls_below_the_floor():
    same = np.full((4, 24), 1.0 / 24)
    frames = [{"shot": 0, "players": [{"track_id": 1}]} for _ in range(3)]
    two = {(0, 0): same, (1, 0): same}
    three = {**two, (2, 0): same}

    assert reid._sigma(frames[:2], two, {(0, 0), (1, 0)}) == 0.05
    assert reid._sigma(frames, three, {(0, 0), (1, 0), (2, 0)}) == 0.02
    assert reid._sigma([], {}, set()) == 0.05
