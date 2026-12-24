"""What the pipeline writes for offside and foul review, and what it refuses to invent.

A failed calibration must not publish a homography. The ball's ground point is the
bottom of its box. A pass must not pick up a receiver from the next shot. A hook
that crashes must not throw away the tracked frames.
"""

import sys
from types import SimpleNamespace

import numpy as np

from var_cv import analyze, teams, temporal


def _pass_frames(shot_of):
    path = [(30.3, 30.0)] * 5 + [(30.3 + 2.0 * k, 30.0) for k in range(1, 10)] + [(49.8, 30.0)] * 4
    frames = []
    for i, (bx, by) in enumerate(path):
        frames.append({
            "t": round(i * 0.1, 3),
            "shot": shot_of(i),
            "calibration": {"ok": True, "source": "detected"},
            "ball": {"x": bx, "y": by, "confidence": 0.8},
            "players": [
                {"track_id": 1, "role": "player", "team": "A", "x": 30.0, "y": 30.0},
                {"track_id": 2, "role": "player", "team": "A", "x": 50.0, "y": 30.0},
            ],
        })
    return frames


def test_a_pass_does_not_cross_a_shot_cut():
    same = temporal.detect_passes(_pass_frames(lambda _i: 0))
    assert len(same) == 1 and same[0]["receiver_track_id"] == 2

    # The ball leaves in shot 0 and the receiver is only seen after the cut.
    split = temporal.detect_passes(_pass_frames(lambda i: 0 if i <= 4 else 1))
    assert split == []

    # The flight stays in shot 0, but the arrival is in the next shot: no receiver from that shot.
    late = temporal.detect_passes(_pass_frames(lambda i: 0 if i < 14 else 1))
    assert len(late) == 1
    assert late[0]["shot"] == 0 and late[0]["receiver_track_id"] is None


def test_failed_calibration_publishes_no_homography():
    failed = analyze.calibration_json(
        {"ok": False, "keypoints": 2, "support": 0.1234, "loo_m": None, "failure": "no lines", "source": "detected"},
        (10, 10),
    )
    assert failed["ok"] is False and failed["homography"] is None and failed["source"] is None
    assert failed["failure"] == "no lines"

    cal = {
        "ok": True, "H": np.eye(3), "source": "detected", "keypoints": 8, "support": 0.8,
        "loo_m": 0.2, "error_m": 0.3, "sigma": lambda pts: np.array([0.4]),
        "masks_region": np.ones((20, 20), np.uint8),
    }
    kept = analyze.calibration_json(cal, (20, 20))
    assert kept["ok"] is True and kept["source"] == "detected" and kept["failure"] is None
    assert kept["homography"] == [[1.0, 0.0, 0.0], [0.0, 1.0, 0.0], [0.0, 0.0, 1.0]]


def test_the_ball_is_placed_at_the_bottom_of_its_box():
    cal = {
        "ok": True, "H": np.eye(3), "source": "detected", "keypoints": 8, "support": 0.8,
        "loo_m": 0.2, "error_m": 0.3, "sigma": lambda pts: np.array([0.4]),
        "masks_region": np.ones((20, 20), np.uint8),
    }
    rec = {
        "t": 1.23456,
        "cal": cal,
        "masks": (np.zeros((4, 4), np.uint8),),
        "ball": {"xyxy": [10, 20, 14, 30], "confidence": 0.87654},
        "people": SimpleNamespace(xyxy=np.array([[0, 0, 8, 20]], float), confidence=np.array([0.9])),
    }
    out = analyze.frame_json(rec, 0, [(0, 1)], {1: "player"}, {1: "A"}, {1: 1.0})
    # Centre of the box is y=25. Using that would put a rolling ball half a box into the air.
    assert out["ball"]["x"] == 12.0 and out["ball"]["y"] == 30.0
    assert out["ball"]["image"] == [12.0, 25.0] and out["ball"]["image_bottom"] == [12.0, 30.0]
    assert out["players"][0]["x"] == 4.0 and out["players"][0]["y"] == 20.0


def test_a_crop_with_too_few_shirt_pixels_is_not_a_kit():
    grass = np.zeros((40, 40, 3), np.uint8)
    grass[:] = (40, 140, 40)
    assert teams.kit_feature(grass, (0, 0, 4, 4)) is None
    assert teams.kit_feature(grass, (5, 5, 35, 35)) is None

    shirt = grass.copy()
    shirt[10:25, 12:28] = (235, 235, 235)
    feature = teams.kit_feature(shirt, (5, 5, 35, 35))
    assert feature is not None and feature[0].sum() > 0


def test_a_failing_hook_does_not_drop_the_base_analysis(monkeypatch):
    class Boom:
        @staticmethod
        def apply(*_args, **_kwargs):
            raise RuntimeError("hook failed")

    class Ok:
        @staticmethod
        def apply(*_args, **_kwargs):
            return None

    monkeypatch.setitem(sys.modules, "var_cv.ball3d", Boom)
    monkeypatch.setitem(sys.modules, "var_cv.reid", Ok)
    status = analyze.run_hooks({"frames": []}, "video.mp4")
    assert status["ball3d"].startswith("error: RuntimeError: hook failed")
    assert status["reid"] == "applied"
