"""Painted-line camera candidates and the calibration recovery paths."""

import numpy as np

from test_geometry import H_IMG, W, camera, render
from var_cv import paintcam, pitch


def _line_from_pitch(G, p0, p1, n=160):
    a, b = pitch.project(G, [p0, p1])
    direction = b - a
    normal = np.array([-direction[1], direction[0]], float)
    normal /= np.linalg.norm(normal)
    pts = a + np.linspace(0, 1, n)[:, None] * direction
    pts = pts[(pts[:, 0] > 2) & (pts[:, 0] < W - 2) & (pts[:, 1] > 2) & (pts[:, 1] < H_IMG - 2)]
    return {"n": normal, "rho": float(normal @ a), "p0": pts[0], "p1": pts[-1],
            "px": len(pts), "pts": pts[:: max(1, len(pts) // 80)]}


def _visible_keypoints(G):
    kps = np.zeros((32, 3))
    img = pitch.project(G, pitch.VERTICES)
    for i, (x, y) in enumerate(img):
        if 8 < x < W - 8 and 8 < y < H_IMG - 8 and np.isfinite(x):
            kps[i] = [x, y, 0.9]
    return kps


def test_four_painted_lines_recover_the_camera_and_its_half_turn():
    G = camera()
    frame = render(G)
    masks = pitch.line_mask(frame)
    cy = pitch.WIDTH / 2
    lines = [
        _line_from_pitch(G, [pitch.LENGTH / 2, 2], [pitch.LENGTH / 2, 66]),
        _line_from_pitch(G, [pitch.BOX_L, cy - pitch.BOX_W / 2], [pitch.BOX_L, cy + pitch.BOX_W / 2]),
        _line_from_pitch(G, [5, 0], [100, 0]),
        _line_from_pitch(G, [pitch.BOX_L, cy - pitch.BOX_W / 2], [0.5, cy - pitch.BOX_W / 2]),
    ]
    cands = paintcam.candidates(lines, (W, H_IMG))
    dmap = pitch._dist_map(*masks, 20.0)
    cloud = np.vstack([line["pts"] for line in lines])
    ranked = sorted(
        ((paintcam.score(G_cand, masks, dmap, cloud), i) for i, (G_cand, _) in enumerate(cands)),
        key=lambda row: (np.inf if not np.isfinite(row[0]) else row[0], row[1]),
    )
    none = np.zeros((0, 2))
    probe = np.array([[640.0, 400.0], [300.0, 600.0], [900.0, 500.0]])
    truth = pitch.project(np.linalg.inv(G), probe)
    rot = np.array([[-1.0, 0, pitch.LENGTH], [0, -1.0, pitch.WIDTH], [0, 0, 1.0]])
    turned = pitch.project(np.linalg.inv(G @ rot), probe)

    ends = set()
    for score, index in ranked[:4]:
        if not np.isfinite(score):
            continue
        refined = pitch.refine(np.linalg.inv(cands[index][0]), masks, none, none)
        if not pitch.passes(refined):
            continue
        to_true = np.nanmax(np.linalg.norm(pitch.project(refined["H"], probe) - truth, axis=1))
        to_turned = np.nanmax(np.linalg.norm(pitch.project(refined["H"], probe) - turned, axis=1))
        if min(to_true, to_turned) < 0.5:
            ends.add("true" if to_true < to_turned else "turned")

    assert ends == {"true", "turned"}
    assert paintcam.fit_frame(pitch.line_mask(np.full_like(frame, (40, 140, 40))), (W, H_IMG)) == []


def test_icp_and_the_centre_circle_pull_a_slipped_homography_back():
    G = camera()
    masks = pitch.line_mask(render(G))
    truth = np.linalg.inv(G)
    slipped = truth @ np.array([[1, 0, 20], [0, 1, -10], [0, 0, 1.0]])
    probe = np.array([[640.0, 400.0]])
    expected = pitch.project(truth, probe)

    pulled = pitch.icp_init(slipped, masks)
    circled = pitch.circle_pose(truth @ np.array([[1, 0, 8], [0, 1, -4], [0, 0, 1.0]]), masks)

    assert pulled is not None and circled is not None
    assert np.linalg.norm(pitch.project(pulled, probe) - expected) < 1.0
    assert np.linalg.norm(pitch.project(circled, probe) - expected) < 0.2
    refined = pitch.refine(circled, masks, np.zeros((0, 2)), np.zeros((0, 2)))
    assert pitch.passes(refined)


def test_keypoints_that_leave_the_painted_lines_do_not_calibrate():
    G = camera()
    frame = render(G)
    masks = pitch.line_mask(frame)
    good = _visible_keypoints(G)
    assert pitch.calibrate_frame(frame, good, masks)["ok"]

    shifted = good.copy()
    shifted[shifted[:, 2] > 0, 0] += 120
    failed = pitch.calibrate_frame(frame, shifted, masks)
    assert not failed["ok"]
    assert "line check failed" in failed["failure"]

    blank = np.full_like(frame, (40, 140, 40))
    grass = pitch.calibrate_frame(blank, good)
    assert not grass["ok"]
    assert grass["failure"].startswith("line check failed")
    assert pitch.calibrate_frame(frame, None, masks)["failure"] == "no pitch keypoints detected"
