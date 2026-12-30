"""Pose assignment, body height, and the body part chosen when two contacts are equally close.

A pose matched to the wrong box, a clipped box used as the body height, or a shin kept
over an equally close head changes who is measured and which Law 12 ground is judged.
"""

import math

import numpy as np
import pytest

from var_cv import fouls


def kps(points, conf=0.9):
    out = np.zeros((17, 3))
    for name, (x, y) in points.items():
        out[fouls.K[name]] = (x, y, conf)
    return out


def test_a_pose_is_kept_at_a_quarter_overlap_and_dropped_just_below():
    target = [0.0, 0.0, 10.0, 10.0]
    on = [6.0, 0.0, 16.0, 10.0]  # 40 px of a 100 px box: IoU 0.25
    past = [6.0 + 1e-6, 0.0, 16.0 + 1e-6, 10.0]

    assert fouls.iou(on, target) == pytest.approx(0.25)
    assert fouls._match([on], [target]) == [0]
    assert fouls.iou(past, target) < 0.25
    assert fouls._match([past], [target]) == [None]


def test_one_pose_cannot_claim_both_players_and_the_closer_box_wins():
    left, right = [0.0, 0.0, 10.0, 20.0], [8.0, 0.0, 18.0, 20.0]
    shared = [1.0, 0.0, 11.0, 20.0]  # overlaps the left box more than the right
    other = [9.0, 0.0, 19.0, 20.0]

    assert fouls._match([shared], [left, right]) == [0, None]
    assert fouls._match([shared, other], [left, right]) == [0, 1]
    # The leftover box is not reused for the other player when it does not overlap them.
    assert fouls._match([other, shared], [left, right]) == [1, 0]


def test_body_height_uses_the_pose_when_the_box_is_clipped():
    box = [0.0, 40.0, 20.0, 140.0]  # 100 px
    pose = kps({"nose": (10.0, 20.0), "rank": (12.0, 180.0)})
    assert fouls.body_height_px(pose, box) == pytest.approx(160.0)

    tall = [0.0, 10.0, 20.0, 190.0]
    assert fouls.body_height_px(pose, tall) == pytest.approx(180.0)

    faint = pose.copy()
    faint[:, 2] = 0.49
    assert fouls.body_height_px(faint, box) == pytest.approx(100.0)
    one = kps({"nose": (10.0, 20.0)})
    assert fouls.body_height_px(one, box) == pytest.approx(100.0)
    assert fouls.body_height_px(None, [0.0, 5.0, 10.0, 5.0]) == 1.0


def test_an_equally_close_head_is_the_contact_not_the_shin():
    # Head keypoints sit inside a 6% skull. At y=299.4 the foot is 60.6 px from that skull
    # and 60.6 px from the top of the shin, so the more serious part is the one reported.
    victim = kps({"nose": (500.0, 228.0), "rkne": (512.0, 360.0), "rank": (512.0, 395.0)})
    challenger = kps({"rank": (500.0, 299.4)})
    contact = fouls.nearest_contact(challenger, victim, 180.0)

    assert contact["part"] == "head"
    assert contact["striker"] == "rank"
    head_d = max(0.0, math.hypot(0.0, 299.4 - 228.0) - 0.06 * 180.0) / 180.0
    shin_d = (360.0 - 299.4) / 180.0
    assert contact["d"] == pytest.approx(head_d)
    assert head_d == pytest.approx(shin_d)

    closer_shin = challenger.copy()
    closer_shin[fouls.K["rank"], 1] = 300.0
    assert fouls.nearest_contact(closer_shin, victim, 180.0)["part"] == "shin"


def test_the_reported_team_is_the_track_majority_not_the_middle_sample():
    def row(team):
        return (0.0, {"track_id": 4, "team": team, "role": "player", "global_id": 11}, None)

    flickered = [row("A"), row("B"), row("A")]
    other = [(0.0, {"track_id": 9, "team": "B", "role": "player"}, None)]
    named = fouls._players({}, flickered, other, 0)

    assert named["challenger"]["team"] == "A"
    assert named["victim"]["team"] == "B"
    assert named["challenger"]["global_id"] == 11
    unknown = fouls._players({}, flickered, other, None)
    assert unknown["challenger"] is None and unknown["victim"] is None
    assert [p["track_id"] for p in unknown["involved"]] == [4, 9]
