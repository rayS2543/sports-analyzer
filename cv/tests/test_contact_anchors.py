"""Contact geometry that decides who touched whom, and whether the ball was playable.

A smoothed foot, a box bottom used instead of a visible toe, or a keypoint kept
below the visibility cut moves the measured contact and the Law 12 indicators.
"""

import math

import numpy as np
import pytest

from var_cv import analyze, fouls


def kps(points, conf=0.9):
    k = np.zeros((17, 3))
    for name, (x, y) in points.items():
        k[fouls.K[name]] = (x, y, conf)
    return k


def standing(x):
    return kps({"nose": (x, 228), "leye": (x - 3, 225), "reye": (x + 3, 225), "lear": (x - 6, 228), "rear": (x + 6, 228),
                "lsho": (x - 20, 250), "rsho": (x + 20, 250), "lelb": (x - 25, 290), "relb": (x + 25, 290),
                "lwri": (x - 27, 320), "rwri": (x + 27, 320), "lhip": (x - 12, 320), "rhip": (x + 12, 320),
                "lkne": (x - 12, 360), "rkne": (x + 12, 360), "lank": (x - 12, 395), "rank": (x + 12, 395)})


def test_ground_position_uses_the_raw_foot_when_the_analysis_has_one():
    # Heights are measured against this frame's image, so the smoothed track must not pull the foot.
    raw = [(1.0, {"x": 10.0, "y": 20.0, "raw_x": 1.0, "raw_y": 2.0}, None),
           (1.2, {"x": 12.0, "y": 22.0, "raw_x": 3.0, "raw_y": 4.0}, None)]
    assert fouls._xy(raw, 1.1) == pytest.approx((2.0, 3.0))
    smoothed = [(1.0, {"x": 10.0, "y": 20.0}, None), (1.2, {"x": 12.0, "y": 22.0}, None)]
    assert fouls._xy(smoothed, 1.1) == pytest.approx((11.0, 21.0))
    assert fouls._xy(raw, 2.0) is None


def test_a_visible_toe_is_the_foot_and_a_hidden_one_falls_back_to_the_box():
    ankles = standing(500)
    box = [480, 220, 520, 400]
    wb = np.zeros((26, 3))
    wb[fouls.H26["lbt"]] = (492, 408, 0.9)  # left big toe past the box bottom
    feet = fouls._feet(ankles, box, wb)
    assert any(np.allclose(p, (492, 408)) for p in feet)
    hidden = wb.copy()
    hidden[fouls.H26["lbt"], 2] = math.nextafter(fouls.KP_CONF, 0.0)
    assert not any(np.allclose(p, (492, 408)) for p in fouls._feet(ankles, box, hidden))
    # No pose at all: the box bottom centre is the only foot the review can use.
    assert np.allclose(fouls._feet(None, box, None)[0], (500, 400))


def test_ball_reach_is_measured_to_the_nearest_visible_foot():
    ankles = standing(500)
    box = [480, 220, 520, 400]
    rec = {"kps": [ankles, ankles], "boxes": [box, box]}
    wb = np.zeros((26, 3))
    wb[fouls.H26["lbt"]] = (492, 408, 0.9)
    # The toe is on the ball; the ankle and the box bottom are not.
    assert fouls._foot_ball_m(rec, 0, (492, 408), wb) == pytest.approx(0.0)
    ankle_only = fouls._foot_ball_m(rec, 0, (492, 408), None)
    assert ankle_only > 0.1
    rec_none = {"kps": [None, None], "boxes": [box, box]}
    assert fouls._foot_ball_m(rec_none, 0, (500, 400), None) == pytest.approx(0.0)


def test_a_keypoint_at_half_confidence_is_visible_and_the_next_float_is_not():
    victim = standing(500)
    challenger = standing(560)
    challenger[fouls.K["rank"], :2] = (512, 370)
    for name in fouls.STRIKERS:
        challenger[fouls.K[name], 2] = 0.1
    challenger[fouls.K["rank"], 2] = fouls.KP_CONF
    kept = fouls.nearest_contact(challenger, victim, 180)
    assert kept is not None and kept["striker"] == "rank"
    challenger[fouls.K["rank"], 2] = math.nextafter(fouls.KP_CONF, 0.0)
    assert fouls.nearest_contact(challenger, victim, 180) is None


def test_a_contained_close_up_box_still_overlaps_enough_to_be_a_candidate():
    # Intersection over the smaller box is 1 when one player stands inside the other's box.
    # IoU of the same pair is far lower, so a candidate rule written on IoU would rank the tangle as distant.
    outer, inner = [0, 0, 100, 200], [10, 10, 40, 190]
    assert fouls.overlap(outer, inner) == pytest.approx(1.0)
    assert fouls.iou(outer, inner) < 0.3
    frames = [{"t": 1.0, "shot": 0, "calibration": {"ok": False}, "ball": None, "players": [
        {"track_id": 1, "team": "A", "role": "player", "x": None, "y": None, "bbox": outer},
        {"track_id": 2, "team": "B", "role": "player", "x": None, "y": None, "bbox": inner},
    ]}]
    cands, _ = fouls.find_candidates({"frames": frames})
    assert [c["track_ids"] for c in cands] == [[1, 2]]


def test_a_point_behind_the_horizon_has_no_pitch_position():
    behind = np.array([[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, -1.0]])
    assert analyze.to_pitch(behind, (10.0, 10.0)) == (None, None)
    assert analyze.to_pitch(np.eye(3), (10.126, 20.124)) == (10.13, 20.12)


def test_detect_drops_a_fragment_that_is_sixty_percent_inside_a_surer_box():
    person = np.array([0, 0, 100, 100], float)
    # 6 of 10 px of a 10x10 fragment sit inside the person: 60%, the cut used by detect().
    on = np.array([94, 0, 104, 10], float)
    under = np.array([94.1, 0, 104.1, 10], float)
    conf = np.array([0.9, 0.4])
    assert analyze.contained(np.vstack([person, on]), conf, frac=0.6).tolist() == [False, True]
    assert analyze.contained(np.vstack([person, under]), conf, frac=0.6).tolist() == [False, False]
    # The helper's default is stricter, so a 60% fragment would survive if detect used that default.
    assert not analyze.contained(np.vstack([person, on]), conf).any()
