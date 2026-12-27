"""People and cameras that a replay calibration is allowed to see.

A referee used as a foot, a close-up solved from partial wide-shot boxes, or a
body height taken from a cut-off player would put the replay camera on the wrong
people.
"""

import cv2
import numpy as np
import pytest

from test_geometry import H_IMG, W, camera
from var_cv import crossview, pitch


def _video(path, n=3, fps=10.0):
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H_IMG))
    frame = np.full((H_IMG, W, 3), (40, 140, 40), np.uint8)
    for _ in range(n):
        writer.write(frame)
    writer.release()


def _person(track, box, role="player", team="A", ankles=None):
    body = {"track_id": track, "role": role, "team": team, "bbox": box}
    if ankles is not None:
        body["ankles"] = ankles
    return body


def test_load_shot_prefers_closeup_pose_people_and_drops_the_referee(tmp_path):
    video = tmp_path / "clip.mp4"
    _video(video)
    upright = [100, 80, 140, 200]  # 40 x 120, fully inside the 3 px border
    cut_off = [200, 2, 240, 90]
    squat = [300, 80, 340, 140]  # taller than wide, but short of the 1.8 height ratio
    replay = {
        "video": {"fps": 10.0, "width": W, "height": H_IMG},
        "frames": [
            {"t": 0.0, "shot": 1, "players": [
                _person(1, upright),
                _person(9, [400, 80, 440, 200], role="referee"),
            ]},
            {"t": 0.1, "shot": 1, "players": [_person(1, upright)]},
        ],
    }
    closeup = {"frames": [{"t": 0.0, "shot": 1, "players": [
        _person(11, upright, ankles=[[110, 190, 0.9], [130, 192, 0.9]]),
        _person(12, cut_off, ankles=[[210, 80, 0.9], [230, 82, 0.9]]),
        _person(13, squat, ankles=[[320, 130, 0.9], [360, 132, 0.9]]),
        _person(19, [500, 80, 540, 200], role="referee", ankles=[[510, 190, 0.9], [530, 192, 0.9]]),
    ]}]}

    recs, used = crossview.load_shot(replay, closeup, video, 1, (W, H_IMG), use_lines=False)

    assert used is True
    assert [p["track"] for p in recs[0]["people"]] == [11, 12, 13]
    assert recs[0]["people"][0]["h_ok"] is True
    assert recs[0]["people"][1]["h_ok"] is False  # box top is inside the 3 px border
    assert recs[0]["people"][2]["h_ok"] is False  # not an upright body
    assert recs[0]["closeup_people"][0]["track_id"] == 11
    # The second sampled frame has no close-up row, so nobody is invented for it.
    assert recs[1]["people"] == []


def test_load_shot_falls_back_to_the_analysis_detections(tmp_path):
    video = tmp_path / "clip.mp4"
    _video(video, n=2)
    box = [100, 80, 140, 200]
    replay = {
        "video": {"fps": 10.0, "width": W, "height": H_IMG},
        "frames": [{"t": 0.0, "shot": 0, "players": [
            _person(4, box),
            _person(8, [400, 80, 440, 200], role="referee"),
        ]}],
    }

    recs, used = crossview.load_shot(replay, None, video, 0, (W, H_IMG), use_lines=False)

    assert used is False
    assert [p["track"] for p in recs[0]["people"]] == [4]
    assert recs[0]["closeup_people"] is None
    assert recs[0]["people"][0]["h_ok"] is True


def test_write_back_replaces_wide_boxes_with_the_closeup_pose(monkeypatch):
    G = camera()
    foot = pitch.project(G, [[52.5, 34.0]])[0]
    box = [float(foot[0] - 20), float(foot[1] - 80), float(foot[0] + 20), float(foot[1])]
    frame = {
        "t": 23.0, "shot": 1, "live_t": 9.0,
        "calibration": {"ok": True, "homography": np.eye(3).tolist(), "source": "detected"},
        "ball": None,
        "players": [{"track_id": 1, "team": "A", "role": "player", "bbox": [10, 10, 30, 40],
                     "foot": [20.0, 40.0], "x": 1.0, "y": 2.0}],
    }
    closeup = [_person(7, box, team="B", ankles=[[foot[0] - 4, foot[1], 0.8],
                                                 [foot[0] + 4, foot[1], 0.6]])]
    replay = {
        "video": {"width": W, "height": H_IMG},
        "shots": [{"id": 1, "start": 23.0, "end": 23.0, "playback_speed": 1.0}],
        "frames": [frame], "events": [],
    }
    recs = [{"frame": frame, "closeup_people": closeup}]
    report = {
        "speed": 0.4, "offset_s": 0.0, "sync_sigma_s": 0.01, "camera_centre": [50.0, -20.0, -12.0],
        "matched": [], "fixed_centre_residual_px": 0.4, "source": "cross_view",
        "frame_results": [{"ok": True, "G": G, "live_t": 3.2, "p90_m": 0.2,
                           "sigma": lambda pts: np.array([0.3])}],
    }
    monkeypatch.setattr(crossview.ball3d, "apply", lambda analysis: None)
    monkeypatch.setattr(crossview.reid, "apply", lambda analysis, video: None)

    crossview.write_back(replay, 1, recs, report, {"speed": 0.4}, {"shot": 0}, "video.mp4")

    players = replay["frames"][0]["players"]
    assert [p["track_id"] for p in players] == [7]
    assert players[0]["source"] == "closeup_pose"
    assert players[0]["team"] == "B"
    assert players[0]["confidence"] == 0.7
    assert players[0]["x"] == pytest.approx(52.5, abs=0.05)
    assert players[0]["y"] == pytest.approx(34.0, abs=0.05)


def test_the_crossview_report_does_not_publish_the_solver_homography():
    report = {
        "status": "done", "failure": None, "source": "cross_view", "speed": 0.4004,
        "frame_results": [{"ok": True, "G": np.eye(3), "sigma": lambda pts: pts,
                           "p90_m": 0.23456, "live_t": 3.2714}],
    }
    out = crossview.report_json(report, 1, {"shot": 0})

    assert "G" not in out["frame_results"][0]
    assert "sigma" not in out["frame_results"][0]
    assert out["frame_results"][0]["p90_m"] == 0.235
    assert out["replay_shot"] == 1
    assert out["speed"] == 0.4004
