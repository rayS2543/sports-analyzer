"""Full-rate foul frames borrow a same-shot homography and refuse to invent a pose."""

import cv2
import numpy as np

from test_geometry import H_IMG, W, camera
from test_temporal import textured
from var_cv import fouls, pitch


def _homography(G):
    return [[float(v) for v in row] for row in G]


def test_a_foul_frame_borrows_only_a_nearby_sample_from_the_same_shot():
    G = camera()
    analysis = {"frames": [
        {"t": 1.0, "shot": 0, "calibration": {"ok": True, "homography": _homography(G)}},
        {"t": 1.2, "shot": 0, "calibration": {"ok": True, "homography": _homography(G)}},
        {"t": 1.1, "shot": 1, "calibration": {"ok": True, "homography": _homography(G)}},
        {"t": 1.26, "shot": 0, "calibration": {"ok": True, "homography": _homography(G)}},
        {"t": 1.05, "shot": 0, "calibration": {"ok": False}},
    ]}
    homs = fouls.Homographies(analysis, None, None)

    assert [f["t"] for f in homs.near(0, 1.0)] == [1.0, 1.2]
    near = [f["t"] for f in homs.near(0, 1.1)]
    assert near[0] == 1.2
    assert set(near) == {1.0, 1.2, 1.26}
    assert [f["t"] for f in homs.near(1, 1.1)] == [1.1]
    assert [f["t"] for f in homs.near(0, 1.0 + fouls.NEAR_SAMPLE_S)] == [1.26, 1.2, 1.0]
    assert 1.0 not in [f["t"] for f in homs.near(0, np.nextafter(1.0 + fouls.NEAR_SAMPLE_S, 2.0))]


def test_a_panned_foul_frame_moves_the_borrowed_homography_with_the_camera(tmp_path):
    G = camera()
    frame = textured(G)
    pan = np.array([[1.0, 0.0, 12.0], [0.0, 1.0, -4.0], [0.0, 0.0, 1.0]])
    moved = cv2.warpPerspective(frame, pan, (W, H_IMG))
    path = tmp_path / "span.mp4"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (W, H_IMG))
    writer.write(frame)
    writer.write(moved)
    writer.release()

    cap = cv2.VideoCapture(str(path))
    analysis = {"frames": [{"t": 0.0, "shot": 0, "calibration": {"ok": True, "homography": _homography(G)}}]}
    recs = fouls.decode_span(cap, 10.0, 0.0, 0.1, lambda _t: [None, None], fouls.Homographies(analysis, None, None), 0)
    cap.release()

    assert len(recs) == 2 and recs[0]["G"] is not None and recs[1]["G"] is not None
    before = pitch.project(recs[0]["G"], [[52.5, 34.0]])[0]
    after = pitch.project(recs[1]["G"], [[52.5, 34.0]])[0]
    assert np.allclose(after - before, [12.0, -4.0], atol=1.0)


def test_a_challenge_with_no_pose_stays_unobservable(tmp_path, monkeypatch):
    G = camera()
    frame = textured(G)
    path = tmp_path / "foul.mp4"
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), 10, (W, H_IMG))
    for _ in range(15):
        writer.write(frame)
    writer.release()

    frames = []
    for t in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5):
        frames.append({
            "t": t, "shot": 0,
            "calibration": {"ok": True, "homography": _homography(G)},
            "players": [
                {"track_id": 1, "team": "A", "role": "player", "bbox": [100, 100, 140, 200], "x": 50.0, "y": 30.0},
                {"track_id": 2, "team": "B", "role": "player", "bbox": [150, 100, 190, 200], "x": 51.0, "y": 30.2},
            ],
        })
    analysis = {"shots": [{"id": 0, "start": 0.0, "end": 1.4}], "frames": frames}
    monkeypatch.setattr(fouls, "run_pose", lambda recs, models: None)
    cap = cv2.VideoCapture(str(path))
    out = fouls.measure(
        {"shot": 0, "t0": 0.2, "t1": 0.3, "hits": 2, "calibrated": True, "track_ids": [1, 2]},
        analysis, fouls._tracks(analysis), cap, 10.0, (W, H_IMG), None, fouls.Homographies(analysis, None, None),
    )
    cap.release()

    assert len(out) == 1
    assert out[0]["frames_with_both_poses"] == 0
    assert out[0]["indicators"]["contact"]["observable"] is False
    assert "Pose not recovered" in out[0]["indicators"]["contact"]["detail"]
