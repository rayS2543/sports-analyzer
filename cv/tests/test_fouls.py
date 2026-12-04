"""Pure-geometry checks for var_cv.fouls on synthetic data (no weights, no video)."""

import math

import numpy as np
import pytest

from var_cv import fouls

W, H = 1280, 720


def look_at_camera(C, target, f=1400.0):
    """Pitch->image P (3x4) for a camera at C looking at target; pitch z points down (left-handed pitch frame)."""
    C, target = np.asarray(C, float), np.asarray(target, float)
    fwd = (target - C) / np.linalg.norm(target - C)
    down = np.array([0, 0, 1.0])  # +z is into the grass in this pitch frame
    right = np.cross(down, fwd)
    right /= np.linalg.norm(right)
    dn = np.cross(fwd, right)
    R = np.stack([right, dn, fwd])
    t = -R @ C
    K = np.array([[f, 0, W / 2], [0, f, H / 2], [0, 0, 1]])
    return K @ np.c_[R, t]


@pytest.fixture
def broadcast():
    # camera 18 m up (z = -18) behind the near touchline (y = 68 + 30), looking at the centre spot
    P = look_at_camera([52.5, 98.0, -18.0], [52.5, 34.0, 0.0])
    return P, P[:, [0, 1, 3]]


def test_camera_from_homography_recovers_heights(broadcast):
    P, G = broadcast
    cam = fouls.camera_from_homography(G, W, H)
    assert cam is not None
    assert abs(cam["f"] - 1400) < 1
    assert abs(abs(cam["C"][2]) - 18) < 0.05
    for X, Y, h in [(52.5, 34, 0.5), (40, 20, 1.2), (70, 50, 0.08)]:
        p = P @ np.array([X, Y, -h, 1.0])
        uv = p[:2] / p[2]
        assert abs(fouls.height_above_ground(cam, uv, X, Y) - h) < 1e-3
    assert fouls.height_above_ground(cam, fouls.project(G, (30, 30)), 30, 30) == pytest.approx(0, abs=1e-6)
    # depression-angle factor: 18 m up, ~64 m away -> tan ~ 0.28
    assert fouls.ray_tan(cam, 52.5, 34) == pytest.approx(18 / 64, rel=1e-3)


def test_grass_stays_at_zero_height_for_a_noisy_homography(broadcast):
    # A real (fitted) homography is not exactly K[r1 r2 t]: points on the grass must still come out at 0 m.
    _, G = broadcast
    noisy = G @ np.array([[1.01, 0.004, 0.3], [-0.003, 0.99, -0.2], [0, 0, 1.0]])
    cam = fouls.camera_from_homography(noisy, W, H)
    for X, Y in [(30, 20), (70, 55), (52.5, 34)]:
        assert fouls.height_above_ground(cam, fouls.project(noisy, (X, Y)), X, Y) == pytest.approx(0, abs=1e-6)


def test_camera_from_degenerate_homography_is_none():
    assert fouls.camera_from_homography(np.eye(3), W, H) is None


def kps(points, conf=0.9):
    k = np.zeros((17, 3))
    for name, (x, y) in points.items():
        k[fouls.K[name]] = (x, y, conf)
    return k


# An upright body 180 px tall, feet at y=400, centred at x.
def standing(x):
    return kps({"nose": (x, 228), "leye": (x - 3, 225), "reye": (x + 3, 225), "lear": (x - 6, 228), "rear": (x + 6, 228),
                "lsho": (x - 20, 250), "rsho": (x + 20, 250), "lelb": (x - 25, 290), "relb": (x + 25, 290),
                "lwri": (x - 27, 320), "rwri": (x + 27, 320), "lhip": (x - 12, 320), "rhip": (x + 12, 320),
                "lkne": (x - 12, 360), "rkne": (x + 12, 360), "lank": (x - 12, 395), "rank": (x + 12, 395)})


def test_contact_on_shin_above_ankle():
    victim = standing(500)
    challenger = standing(560)
    challenger[fouls.K["rank"], :2] = (512 + 2, 370)  # right foot planted into the victim's right shin
    c = fouls.nearest_contact(challenger, victim, 180)
    assert c["striker"] == "rank" and c["part"] == "shin" and c["d"] < fouls.TOUCH
    assert fouls.above_ankle(c["part"], c["s"], c["seg"])
    assert 0.2 < fouls.skeleton_height(victim, *c["seg"], c["s"]) < 0.4


def test_contact_at_ankle_is_not_above_ankle():
    assert not fouls.above_ankle("shin", 0.95, ("rkne", "rank"))
    assert fouls.above_ankle("shin", 0.5, ("rkne", "rank"))
    assert not fouls.above_ankle("foot/ankle", 0.0, ("rank", "rank"))
    assert fouls.above_ankle("thigh", 0.9, ("rhip", "rkne"))


def test_contact_frame_is_the_onset_not_the_later_tangle():
    victim = standing(500)
    apart = standing(620)
    touch = standing(560)
    touch[fouls.K["rank"], :2] = (514, 370)  # foot into the shin
    tangle = standing(505)  # later: bodies overlapping completely (distance 0 everywhere)
    rec = lambda t, c: {"t": t, "kps": [c, victim], "boxes": [[0, 220, 1, 400], [0, 220, 1, 400]]}
    r, j, c = fouls._onset([rec(1.0, apart), rec(1.1, touch), rec(1.2, tangle)])
    assert r["t"] == 1.1 and j == 0 and c["striker"] == "rank"
    r, _, c = fouls._onset([rec(1.0, apart)])  # never touching: the closest approach, reported as such
    assert r["t"] == 1.0 and c["d"] > fouls.TOUCH


def test_foot_strike_inside_a_continuous_arm_contact_is_its_own_episode():
    victim = standing(500)
    jostle = standing(560)
    jostle[fouls.K["lwri"], :2] = (521, 280)  # hand on the victim's arm, every frame
    kick = jostle.copy()
    kick[fouls.K["rank"], :2] = (514, 370)  # then the foot into the shin, arm still touching
    rec = lambda t, c: {"t": t, "kps": [c, victim], "boxes": [[0, 220, 1, 400], [0, 220, 1, 400]]}
    posed = [rec(1.0 + 0.1 * k, jostle) for k in range(3)] + [rec(1.3 + 0.1 * k, kick) for k in range(3)]
    eps = fouls._onsets(posed)
    assert [(r["t"], c["striker"]) for r, _, c in eps] == [(1.0, "lwri"), (1.3, "rank")]


def test_contact_episodes_split_only_past_0_3s_and_three_kicks_hide_an_arm():
    def foot(t):
        victim, chal = standing(500), standing(560)
        chal[fouls.K["rank"], :2] = (514, 370)  # foot into the shin
        return {"t": t, "kps": [chal, victim], "boxes": [[0, 220, 1, 400], [0, 220, 1, 400]]}

    def arm(t):
        victim, chal = standing(500), standing(560)
        chal[fouls.K["lwri"], :2] = (521, 280)  # hand on the arm, feet clear
        return {"t": t, "kps": [chal, victim], "boxes": [[0, 220, 1, 400], [0, 220, 1, 400]]}

    def episodes(posed):
        return [(r["t"], c["striker"]) for r, _, c in fouls._onsets(posed)]

    assert episodes([foot(0.0), foot(0.3)]) == [(0.0, "rank")]
    split = math.nextafter(0.3, 1.0)
    assert episodes([foot(0.0), foot(split)]) == [(0.0, "rank"), (split, "rank")]
    # The first three leg episodes fill the budget; a fourth kick, and an earlier arm, are dropped.
    assert episodes([foot(0.4 * i) for i in range(4)]) == [(0.0, "rank"), (0.4, "rank"), (0.8, "rank")]
    assert episodes([arm(0.0), foot(0.4), foot(0.8), foot(1.2)]) == [(0.4, "rank"), (0.8, "rank"), (1.2, "rank")]
    assert episodes([arm(0.0), foot(0.4), foot(0.8)]) == [(0.0, "lwri"), (0.4, "rank"), (0.8, "rank")]


def test_elbow_over_the_head_in_the_image_needs_depth():
    victim = standing(500)
    chal = standing(560)
    chal[fouls.K["relb"], :2] = victim[fouls.K["nose"], :2]
    posed = [{"t": 1.0, "kps": [chal, victim], "boxes": [[0, 220, 1, 400], [0, 220, 1, 400]]}]
    ball = {"observable": False, "value": None}
    near = fouls._arm_strike(posed, 0, 1, ball, ground_m=0.5)
    flat = fouls._arm_strike(posed, 0, 1, ball, ground_m=None)
    far = fouls._arm_strike(posed, 0, 1, ball, ground_m=4.0)
    assert near["value"] and flat["value"] and flat["confidence"] < near["confidence"]
    assert far["value"] is False and "depth illusion" in far["detail"]


def test_a_hand_reaches_the_head_out_to_the_skull_radius_and_only_a_square_hit_can_be_relied_on():
    # The head keypoint sits 6% of body height inside the skull. A strike within another TOUCH
    # (6%) still reaches the head. Confidence stays high enough to rely on (the 0.6 bar) only
    # inside the inner half of that band; out to NEAR the reading is unresolved.
    victim = standing(500)
    centre = np.mean([victim[fouls.K[n], :2] for n in ("nose", "leye", "reye", "lear", "rear")], axis=0)
    ball = {"observable": False, "value": None}
    vh = fouls.body_height_px(victim, [480, 220, 520, 400])

    def strike(px):
        chal = standing(560)
        chal[fouls.K["relb"], :2] = centre + (px, 0.0)
        posed = [{"t": 1.0, "kps": [chal, victim], "boxes": [[540, 220, 580, 400], [480, 220, 520, 400]]}]
        return fouls._arm_strike(posed, 0, 1, ball, ground_m=0.5)

    def largest(nominal, keep):
        px = nominal
        while not keep(strike(px)):
            px = math.nextafter(px, 0.0)
        nxt = math.nextafter(px, math.inf)
        while keep(strike(nxt)):
            px, nxt = nxt, math.nextafter(nxt, math.inf)
        return px

    reach = largest((0.06 + fouls.TOUCH) * vh, lambda s: s["value"] is True)
    clear = largest((0.06 + fouls.TOUCH / 2) * vh, lambda s: s["confidence"] >= 0.6)
    unresolved = largest((0.06 + fouls.NEAR) * vh, lambda s: s["confidence"] < 0.6)
    assert reach == pytest.approx((0.06 + fouls.TOUCH) * vh, abs=1e-9)
    assert clear == pytest.approx((0.06 + fouls.TOUCH / 2) * vh, abs=1e-9)
    assert unresolved == pytest.approx((0.06 + fouls.NEAR) * vh, abs=1e-9)
    assert strike(reach)["value"] is True and strike(math.nextafter(reach, math.inf))["value"] is False
    square, glancing = strike(clear), strike(math.nextafter(clear, math.inf))
    assert square["value"] is True and square["confidence"] == pytest.approx(0.81)
    assert glancing["value"] is True and glancing["confidence"] == pytest.approx(0.54)
    # Past NEAR a miss is reliable; one float closer is still the unresolved band, so not a "no".
    assert strike(unresolved)["value"] is False and strike(unresolved)["confidence"] == pytest.approx(0.54)
    beyond = strike(math.nextafter(unresolved, math.inf))
    assert beyond["value"] is False and beyond["confidence"] == pytest.approx(0.81)


def test_one_contact_found_through_two_tracks_is_reported_once():
    def inc(t, chal, victim, conf, part="right foot"):
        return {"t": t, "notes": [], "players": {"challenger": {"track_id": chal}, "victim": {"track_id": victim}},
                "indicators": {"contact": {"confidence": conf, "striking_part": part, "body_part": "shin"}}}
    out = fouls.dedupe([inc(2.0, 7, 5, 0.48), inc(1.0, 1, 2, 0.7), inc(2.0, 2, 5, 0.47), inc(2.0, 2, 5, 0.5, "right hand")])
    assert [(i["t"], i["players"]["challenger"]["track_id"]) for i in out] == [(1.0, 1), (2.0, 7), (2.0, 2)]
    assert "via track 2" in out[1]["notes"][0]


def test_one_contact_is_keyed_to_the_hundredth_of_a_second_and_the_body_part():
    def inc(t, chal, victim, conf, part="right foot", body="shin"):
        players = {"challenger": {"track_id": chal}}
        if victim is not None:
            players["victim"] = {"track_id": victim}
        return {"t": t, "notes": [], "players": players,
                "indicators": {"contact": {"confidence": conf, "striking_part": part, "body_part": body}}}

    # 2.004 s rounds to the same frame as 2.00; 2.006 s is the next hundredth and a separate strike.
    merged = fouls.dedupe([inc(2.0, 1, 9, 0.4), inc(2.004, 2, 9, 0.8), inc(2.006, 3, 9, 0.9)])
    assert [(i["t"], i["players"]["challenger"]["track_id"]) for i in merged] == [(2.004, 2), (2.006, 3)]
    assert "via track 1" in merged[0]["notes"][0]
    tied = fouls.dedupe([inc(1.0, 1, 9, 0.5), inc(1.0, 2, 9, 0.5)])
    assert len(tied) == 1 and tied[0]["players"]["challenger"]["track_id"] == 1
    assert "via track 2" in tied[0]["notes"][0]
    assert len(fouls.dedupe([inc(1.0, 1, 9, 0.8, part=None), inc(1.0, 2, 9, 0.9, part=None)])) == 2
    assert len(fouls.dedupe([inc(1.0, 1, 9, 0.8, body="shin"), inc(1.0, 2, 9, 0.9, body="head")])) == 2
    assert len(fouls.dedupe([inc(1.0, 1, None, 0.8), inc(1.0, 2, None, 0.9)])) == 2


def test_an_airborne_ball_is_not_reliable_evidence_the_player_was_playing_it():
    def sighting(t, airborne, ok=True, x=1.0):
        return {"shot": 0, "t": t, "ball": {"x": x, "y": 0.0, "airborne": airborne}, "calibration": {"ok": ok}}

    def dist(frames, xy=(0.0, 0.0)):
        return fouls._ball_ground_dist({"frames": frames}, 0, 0.0, xy)

    grass, air = dist([sighting(0.0, False)]), dist([sighting(0.0, True)])
    assert grass == (1.0, pytest.approx(0.7)) and grass[1] >= 0.6
    assert air[1] == pytest.approx(0.42) and air[1] < 0.6
    assert dist([sighting(0.0, None)])[1] == pytest.approx(0.42)  # unknown height is treated as airborne
    # The nearer sighting wins, so a ball in the air at the contact hides a later one on the grass.
    assert dist([sighting(0.2, False), sighting(0.0, True)])[1] == pytest.approx(0.42)
    assert dist([sighting(0.0, False, ok=False)]) is None
    assert dist([sighting(0.0, False)], xy=None) is None
    # A closer uncalibrated detection does not count; the calibrated one 0.2 s away does, below 0.6.
    kept = dist([sighting(0.0, False, ok=False, x=9.0), sighting(0.2, False)])
    assert kept[0] == 1.0 and kept[1] == pytest.approx(0.7 * (1 - 0.2 / 0.6)) and kept[1] < 0.6


def test_one_body_posed_twice_is_the_same_person_even_if_the_legs_split():
    a, b = standing(500), standing(501)
    for j in ("lkne", "rkne", "lank", "rank"):
        b[fouls.K[j], 0] += 60  # second estimate puts both legs elsewhere
    assert fouls._same_person(a, b)
    assert not fouls._same_person(standing(500), standing(530))


def test_lunge_needs_two_frames_and_rejects_impossible_heights():
    victim = standing(500)
    def jump(lift_px):
        k = standing(560)
        k[[fouls.K["lank"], fouls.K["rank"]], 1] -= lift_px
        return {"t": 1.0, "kps": [k, victim], "boxes": [[540, 220, 580, 400], [480, 220, 520, 400]], "G": None}
    track = [(1.0, {"x": None, "y": None}, None)]
    two = fouls._airborne([jump(0), jump(40), jump(45)], 0, 1, track, (1280, 720))  # 40 px of 175 px ~ 0.4 m
    assert two["value"] is True and 0.3 < two["lift_m"] < 0.5
    one = fouls._airborne([jump(0), jump(40)], 0, 1, track, (1280, 720))
    assert one["value"] is False
    silly = fouls._airborne([jump(150), jump(160)], 0, 1, track, (1280, 720))  # ankles 1.5 m up: pose error
    assert not silly["observable"] and "implausible" in silly["detail"]


def test_hidden_keypoints_are_not_used():
    victim = standing(500)
    victim[:, 2] = 0.1
    assert fouls.nearest_contact(standing(520), victim, 180) is None


def test_sole_facing_from_heel_and_toe():
    # shin horizontal (knee left, ankle at the origin), foot dorsiflexed: heel below, toe above -> sole faces right
    ankle, heel, toe = np.array([0.0, 0.0]), np.array([4.0, 8.0]), np.array([6.0, -18.0])
    assert fouls.sole_facing(ankle, heel, toe, (60, 0)) > 0.9       # studs straight at a target on the right
    assert fouls.sole_facing(ankle, heel, toe, (-60, 0)) < -0.9     # the target is behind the foot
    # standing foot: heel and toe on the grass below the ankle -> sole faces down, not at a player beside it
    assert abs(fouls.sole_facing(ankle, (-5, 10), (20, 10), (60, 0))) < 0.3
    assert fouls.sole_facing(ankle, (5, 5), (5, 5), (60, 0)) is None


def test_localisation_quality_uses_measured_error():
    q_small, err = fouls.loc_quality(60)  # far camera, error unknown: 3 px on a 60 px body = 9 cm
    assert err == pytest.approx(0.09) and q_small == pytest.approx(0.55)
    q_agree, _ = fouls.loc_quality(60, 0.5)  # two models agree to 0.5 px: floored at 1.5 px
    assert q_agree == pytest.approx(1 - 1.5 / 60 * 1.8 / 0.2)
    assert fouls.loc_quality(60, 10)[0] == 0.0  # 10 px disagreement on a small player: worthless geometry
    assert fouls.loc_quality(400, None)[0] > 0.9


def test_opencv_threads_are_capped():
    import os
    import subprocess
    import sys
    from pathlib import Path
    # a fresh interpreter: another test module may have imported analyze, whose setNumThreads(4) the GCD backend ignores
    env = {**os.environ, "PYTHONPATH": str(Path(fouls.__file__).parent.parent)}
    out = subprocess.run([sys.executable, "-c", "import cv2; from var_cv import fouls; print(cv2.getNumThreads())"],
                         capture_output=True, text=True, check=True, env=env)
    assert out.stdout.split()[-1] == "1"  # GCD backend: 0 is the only effective cap (see fouls.py)
    cap = fouls.open_video(__file__)  # not a video: must still build without raising
    assert not cap.isOpened()


def test_knee_angle_straight_and_bent():
    k = standing(500)
    assert fouls.knee_angle(k, "l") > 170
    k[fouls.K["lank"], :2] = (500 - 12 + 35, 360)  # shin swung forward horizontally
    assert fouls.knee_angle(k, "l") < 100


def frame(t, players, ok=True, shot=0, ball=None):
    return {"t": t, "shot": shot, "calibration": {"ok": ok}, "ball": ball, "players": players}


def player(tid, team, x, y, bbox, role="player"):
    return {"track_id": tid, "team": team, "role": role, "x": x, "y": y, "bbox": bbox}


def test_candidates_merge_runs_and_exclude_team_mates_and_referees():
    frames = []
    for i in range(10):
        t = 10 + 0.1 * i
        near = 0.8 if 3 <= i <= 6 else 5.0
        frames.append(frame(t, [player(1, "A", 50, 30, [0, 0, 10, 50]), player(2, "B", 50 + near, 30, [100, 0, 110, 50]),
                                player(3, "A", 50.5, 30, [0, 0, 10, 50]),  # team-mate of 1: never a candidate with 1
                                player(4, None, 50.2, 30.2, [0, 0, 10, 50], role="referee")]))
    cands, total = fouls.find_candidates({"frames": frames})
    pairs = sorted(tuple(c["track_ids"]) for c in cands)
    assert (1, 3) not in pairs and all(4 not in p for p in pairs)
    c12 = next(c for c in cands if c["track_ids"] == [1, 2])
    assert (c12["t0"], c12["t1"], c12["hits"]) == (pytest.approx(10.3), pytest.approx(10.6), 4)


def test_uncalibrated_candidates_need_overlap_at_similar_depth():
    a = player(1, "A", None, None, [100, 100, 140, 200])
    same_depth = player(2, "B", None, None, [120, 105, 160, 205])
    far_behind = player(3, "B", None, None, [120, 60, 150, 130])  # overlapping box, feet 70 px higher = further away
    cands, _ = fouls.find_candidates({"frames": [frame(1.0, [a, same_depth, far_behind], ok=False)]})
    assert [c["track_ids"] for c in cands] == [[1, 2]]


def test_people_cut_by_the_frame_edge_are_not_candidates():
    a = player(1, "A", None, None, [100, 100, 140, 200])
    cut = dict(player(2, "B", None, None, [120, 105, 160, 205]), clipped=True)
    cands, _ = fouls.find_candidates({"frames": [frame(1.0, [a, cut], ok=False)]})
    assert cands == []


def test_dogso_factors_count_defenders_in_corridor(broadcast):
    _, G = broadcast
    challenger = player(5, "B", 80, 34, None)
    victim = player(9, "A", 82, 34, None)
    f = frame(1.0, [challenger, victim,
                    player(6, "B", 95, 36, None),  # between attacker and goal
                    player(7, "B", 95, 5, None),   # wide: outside the corridor
                    player(8, "B", 104, 34, None, role="goalkeeper"),
                    player(10, "A", 90, 20, None)],
              ball={"x": 83, "y": 34.5, "confidence": 0.8, "airborne": False})
    out, tri = fouls.dogso_factors(f, G, (W, H), challenger, victim, (105.0, "keeper", 0.9), (6.0, 0.0))
    assert out["distance_to_goal"]["value"] == pytest.approx(23.0)
    assert out["direction_of_play"]["value"] == "towards_goal"
    assert out["control"]["value"] == pytest.approx(1.1)
    d = out["defenders_between"]
    assert d["value"] == 2 and d["outfield"] == 1 and d["goalkeepers"] == 1
    assert out["in_penalty_area"]["value"] is False
    assert out["attackers"]["value"] == 1


def test_dogso_not_observable_without_calibration():
    out, _ = fouls.dogso_factors(None, None, (W, H), None, None, (None, "", 0), None)
    assert all(not v["observable"] and v["value"] is None and v["confidence"] == 0 for v in out.values())


def test_interp_between_samples_and_gap_limit():
    track = [(1.0, {"bbox": [0, 0, 10, 10]}, None), (1.2, {"bbox": [10, 0, 20, 10]}, None)]
    assert fouls._interp(track, 1.1, "bbox") == pytest.approx([5, 0, 15, 10])
    assert fouls._interp(track, 2.0, "bbox") is None
    gap = [(1.0, {"x": 0}, None), (3.0, {"x": 10}, None)]
    assert fouls._interp(gap, 2.0, "x") is None  # never bridge a long gap


def test_a_track_box_is_not_held_far_past_its_first_or_last_sample():
    # before a track first appears its box is unknown: holding it for a quarter second puts it on whoever
    # stands there now (a referee beside the player)
    track = [(1.0, {"bbox": [0, 0, 10, 10]}, None), (1.1, {"bbox": [1, 0, 11, 10]}, None)]
    assert fouls._interp(track, 0.95, "bbox") == [0, 0, 10, 10]
    assert fouls._interp(track, 0.8, "bbox") is None and fouls._interp(track, 1.3, "bbox") is None


def test_indicator_not_observable_has_no_value():
    i = fouls.ind("X", True, 0.9, observable=False, detail="occluded")
    assert i["value"] is None and i["confidence"] == 0 and not i["observable"]
    assert math.isclose(fouls.ind("X", 1, 3.0)["confidence"], 1.0)


def _posed(frames):
    return [{"t": t, "kps": [a, b], "boxes": [[0, 220, 1, 400]] * 2} for t, a, b in frames]


def test_swing_is_a_limb_moving_relative_to_its_own_hips():
    still, kick = standing(500), standing(500)
    kick[fouls.K["rank"], :2] += (60, -15)  # the foot swings 62 px in 0.1 s: 3.4 body heights/s
    pan = lambda k: k + np.array([100, 0, 0])  # the camera pans: every keypoint moves 100 px
    posed = _posed([(1.0, still, still), (1.1, pan(kick), pan(still))])
    assert fouls._swing(posed, 1.1, 0, "rank") == pytest.approx(math.hypot(60, 15) / 0.1 / 180, rel=0.05)
    assert fouls._swing(posed, 1.1, 1, "rank") == pytest.approx(0, abs=1e-6)  # a pan alone is not a swing
    assert fouls._swing(posed[:1], 1.1, 0, "rank") is None  # one frame: no speed


def test_the_limb_that_swings_is_the_challenger_not_the_one_in_the_way():
    in_the_way, kicker = standing(500), standing(560)
    boot = kicker.copy()
    boot[fouls.K["rank"], :2] = (514, 375)  # the boot swung into the other player's shin
    posed = _posed([(1.0, in_the_way, kicker), (1.1, in_the_way, boot)])
    # distance alone read it the other way round: the standing player's knee against the kicker's shin
    j, c, sw = fouls._initiator(posed, 1.1, 0, {"striker": "lkne"}, {"striker": "rank"})
    assert j == 1 and c["striker"] == "rank" and sw[1] > fouls.SWING_RATIO * sw[0]
    # a boot that barely moves (below SWING_MIN) or a measurement that is missing changes nothing
    slow = kicker.copy()
    slow[fouls.K["rank"], :2] += (-10, -5)
    j, _, sw = fouls._initiator(_posed([(1.0, in_the_way, kicker), (1.1, in_the_way, slow)]), 1.1, 0, {"striker": "lkne"}, {"striker": "rank"})
    assert j == 0 and sw[1] < fouls.SWING_MIN
    j, _, sw = fouls._initiator(posed[1:], 1.1, 0, {"striker": "lkne"}, {"striker": "rank"})
    assert j == 0 and sw is None
    # both limbs swinging alike: no override
    both = in_the_way.copy()
    both[fouls.K["lkne"], :2] += (30, -20)
    j, _, _ = fouls._initiator(_posed([(1.0, in_the_way, kicker), (1.1, both, boot)]), 1.1, 0, {"striker": "lkne"}, {"striker": "rank"})
    assert j == 0


class _Kit:  # a kit model whose "features" are the team labels themselves
    margin = staticmethod(lambda f: 1.0)
    odd = staticmethod(lambda f: False)
    predict = staticmethod(lambda f: f)


def test_team_votes_discount_crowded_crops_and_leave_ambiguous_kits_unlabelled():
    lone, front, behind = [500, 0, 600, 300], [0, 0, 100, 300], [50, 0, 150, 300]
    # track 2 stands behind track 3: its crop shows 3's kit (B) in 6 frames and its own (A) only in the 2 where 3 is gone
    crowded = [(0.1 * k, [lone, front, behind], ["A", "B", "B"], None) for k in range(6)]
    clear = [(0.6 + 0.1 * k, [lone, front], ["A", "A"], None) for k in range(2)]
    ids = [[1, 2, 3]] * 6 + [[1, 2]] * 2
    assert fouls.team_votes(crowded + clear, ids, _Kit) == {1: "A", 3: "B"}  # 2: 2.0 A against 1.5 B is not decisive


def test_uncalibrated_overlap_never_reaches_the_reliance_bar():
    assert fouls.uncalibrated_contact_conf(0.9, True) == fouls.UNCALIBRATED_MAX_CONF < 0.6
    assert fouls.uncalibrated_contact_conf(0.3, True) == 0.3
    assert fouls.uncalibrated_contact_conf(0.9, False) == 0.9  # apart in the image is apart


def test_a_replay_with_unknown_playback_speed_has_no_metric_speed():
    analysis = {"shots": [{"id": 0}, {"id": 1, "speed_unobserved": True}]}
    assert not fouls._speed_unobserved(analysis, 0) and fouls._speed_unobserved(analysis, 1)
    assert not fouls._speed_unobserved({}, 0)
