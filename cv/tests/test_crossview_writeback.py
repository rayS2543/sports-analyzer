"""Which replay shot is calibrated from the live camera, and what that calibration writes back.

A wrong shot, a homography left on a failed frame, or a usable flag on a one-frame fit
would put the offside and foul reviews on the wrong camera.
"""

import numpy as np
import pytest

from test_geometry import camera
from var_cv import crossview, pitch


def _shots():
    replay = {"shots": [
        {"id": 0, "start": 1.0, "end": 7.0, "calibrated_ratio": 0.9},
        {"id": 1, "start": 23.0, "end": 28.0, "calibrated_ratio": 0.1},
        {"id": 2, "start": 40.0, "end": 48.0, "calibrated_ratio": 0.49},
        {"id": 3, "start": 50.0, "end": 54.0, "calibrated_ratio": 0.5},
    ]}
    live = {"shots": [
        {"id": 0, "start": 1.0, "end": 4.0, "calibrated_ratio": 0.4},
        {"id": 1, "start": 4.1, "end": 7.0, "calibrated_ratio": 0.95},
    ]}
    return replay, live


def test_the_contact_picks_the_replay_shot_and_the_live_shot_that_contains_it():
    replay, live = _shots()
    anchors = [{"replay_t": 23.2, "live_t": 3.3}, {"replay_t": 23.4, "live_t": 3.4}]

    assert crossview.pick_shots(replay, live, anchors) == (1, 0)

    # 0.05 s of slack still belongs to the shot; the next float does not.
    assert crossview.pick_shots(replay, live, [{"replay_t": 22.95, "live_t": 4.05}])[0] == 1
    assert crossview.pick_shots(replay, live, [{"replay_t": np.nextafter(22.95, 0.0), "live_t": 3.3}])[0] != 1


def test_without_a_contact_the_longest_uncalibrated_replay_and_the_best_live_shot_are_used():
    replay, live = _shots()

    # Shot 3 is half calibrated, so it is not a candidate even though it is unusable as a wide view.
    assert crossview.pick_shots(replay, live, []) == (2, 1)

    replay["shots"][2]["calibrated_ratio"] = 0.5
    assert crossview.pick_shots(replay, live, []) == (1, 1)

    for shot in replay["shots"]:
        shot["calibrated_ratio"] = 0.5
    assert crossview.pick_shots(replay, live, [])[0] is None

    assert crossview.pick_shots(replay, live, [], shot_id=0) == (0, 1)


def _frame(t, foot, ball_uv):
    return {
        "t": t, "shot": 1, "live_t": 9.0,
        "calibration": {"ok": True, "homography": [[1, 0, 0], [0, 1, 0], [0, 0, 1]], "source": "detected"},
        "ball": {"image_bottom": list(ball_uv), "image": list(ball_uv), "z": 1.2, "airborne": True,
                 "height_uncertainty_m": 0.2, "height_model": "ballistic", "ground_x": 1.0, "ground_y": 2.0},
        "players": [{"track_id": 7, "team": "A", "role": "player", "bbox": [100, 100, 140, 200],
                     "foot": list(foot), "x": 1.0, "y": 2.0, "raw_x": 1.0, "raw_y": 2.0}],
    }


def _report(results, speed=0.4, source="cross_view"):
    return {
        "speed": speed, "offset_s": 0.02, "sync_sigma_s": 0.01, "camera_centre": [50.0, -20.0, -12.0],
        "matched": [{"replay_track": 7, "live_gid": 3, "team": "A", "frames": 4, "extra": 1}],
        "fixed_centre_residual_px": 0.4, "source": source, "frame_results": results,
    }


def _write(monkeypatch, frames, results, speed=0.4, source="cross_view"):
    monkeypatch.setattr(crossview.ball3d, "apply", lambda analysis: None)
    monkeypatch.setattr(crossview.reid, "apply", lambda analysis, video: None)
    replay = {
        "video": {"width": 1280, "height": 720},
        "shots": [{"id": 1, "start": frames[0]["t"], "end": frames[-1]["t"], "playback_speed": 1.0}],
        "frames": frames, "events": [],
    }
    recs = [{"frame": frame, "closeup_people": None} for frame in frames]
    report = _report(results, speed=speed, source=source)
    crossview.write_back(replay, 1, recs, report, {"speed": speed}, {"shot": 0}, "video.mp4")
    return replay


def test_a_failed_cross_view_frame_publishes_no_homography(monkeypatch):
    G = camera()
    foot = pitch.project(G, [[52.5, 34.0]])[0]
    frames = [_frame(23.0, foot, foot), _frame(23.1, foot, foot)]
    results = [
        {"ok": True, "G": G, "live_t": 3.2714, "p90_m": 0.23456, "line_support": 0.8,
         "sigma": lambda pts: np.array([0.41]), "point_residual_px": 1.2},
        {"ok": False, "G": G, "live_t": 3.31, "failure": "underdetermined", "p90_m": 9.0},
    ]

    replay = _write(monkeypatch, frames, results)
    kept, failed = replay["frames"]

    assert kept["calibration"]["ok"] is True and kept["calibration"]["source"] == "cross_view"
    assert kept["calibration"]["homography"][2][2] == pytest.approx(G[2, 2])
    assert kept["live_t"] == 3.271
    assert kept["players"][0]["x"] == pytest.approx(52.5, abs=0.05)
    assert kept["players"][0]["y"] == pytest.approx(34.0, abs=0.05)
    assert kept["ball"]["x"] == pytest.approx(52.5, abs=0.05)
    assert "z" not in kept["ball"] and "airborne" not in kept["ball"]

    assert failed["calibration"]["ok"] is False
    assert failed["calibration"]["homography"] is None
    assert failed["calibration"]["source"] is None
    assert failed["calibration"]["failure"] == "underdetermined"
    assert failed["players"][0]["x"] is None and failed["ball"]["x"] is None
    # Speed is known, so the failed frame still records the synced live time.
    assert failed["live_t"] == 3.31


def test_usable_needs_half_the_frames_and_at_least_two(monkeypatch):
    G = np.eye(3)
    ok = {"ok": True, "G": G, "live_t": 3.0, "p90_m": 0.2, "sigma": lambda pts: np.array([0.3])}
    bad = {"ok": False, "failure": "no camera"}

    one_of_two = _write(monkeypatch, [_frame(1.0, (52.5, 34.0), (52.5, 34.0)), _frame(1.1, (52.5, 34.0), (52.5, 34.0))],
                        [ok, bad])
    assert one_of_two["shots"][0]["calibrated_ratio"] == 0.5
    assert one_of_two["shots"][0]["usable"] is False

    two_of_four = _write(
        monkeypatch,
        [_frame(t, (52.5, 34.0), (52.5, 34.0)) for t in (1.0, 1.1, 1.2, 1.3)],
        [ok, ok, bad, bad],
    )
    assert two_of_four["shots"][0]["usable"] is True
    assert two_of_four["shots"][0]["playback_speed"] == 0.4

    two_of_five = _write(
        monkeypatch,
        [_frame(t, (52.5, 34.0), (52.5, 34.0)) for t in (1.0, 1.1, 1.2, 1.3, 1.4)],
        [ok, ok, bad, bad, bad],
    )
    assert two_of_five["shots"][0]["calibrated_ratio"] == 0.4
    assert two_of_five["shots"][0]["usable"] is False


def test_painted_line_replay_marks_speed_unobserved_and_drops_a_point_past_the_margin(monkeypatch):
    G = np.eye(3)
    on_line = _frame(1.0, (-5.0, 34.0), (-5.0, 34.0))
    past = _frame(1.1, (-5.01, 34.0), (52.5, 34.0))
    ok = {"ok": True, "G": G, "live_t": 3.0, "p90_m": 0.2, "sigma": lambda pts: np.array([0.3])}

    replay = _write(monkeypatch, [on_line, past], [ok, ok], speed=None, source="painted_lines")
    shot = replay["shots"][0]

    assert shot["speed_unobserved"] is True
    assert shot["playback_speed"] == 1.0
    assert replay["frames"][0]["calibration"]["source"] == "painted_lines"
    assert replay["frames"][0]["calibration"]["cross_view"] is None
    assert replay["frames"][0]["live_t"] is None
    assert replay["frames"][0]["players"][0]["x"] == -5.0
    assert replay["frames"][1]["players"][0]["x"] is None
