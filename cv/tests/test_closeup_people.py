"""Close-up foul review finds people with the pose model, not the wide-shot tracker.

A short background figure, a body whose feet sit in the stands, or a ball from another
moment would put the wrong person or the wrong ball into the challenge.
"""

import cv2
import numpy as np

from var_cv import fouls, teams

W, H = 320, 240
GRASS = (40, 140, 40)
WHITE, RED = (235, 235, 235), (40, 40, 200)


class _Tensor:
    def __init__(self, array):
        self._array = np.asarray(array)

    def cpu(self):
        return self

    def numpy(self):
        return self._array


class _Boxes:
    def __init__(self, xyxy):
        self.xyxy = _Tensor(xyxy)

    def __len__(self):
        return len(self.xyxy._array)


class _Keypoints:
    def __init__(self, data):
        self.data = _Tensor(data)


class _Pose:
    """Returns the same boxes on every frame: two kits, a short figure, a stand, a clipped body."""

    def predict(self, frame, **_kwargs):
        boxes = np.array([
            [40, 80, 90, 180],     # 100 px, white kit
            [180, 90, 240, 200],   # red kit
            [120, 100, 150, 159],  # 59 px: background
            [250, 110, 290, 170],  # 60 px: kept
            [100, 8, 140, 72],     # feet on 0.3 * height: stands
            [100, 8, 140, 73],     # one pixel lower: on the pitch
            [0, 90, 50, 190],      # left edge clipped
        ], float)
        kps = np.zeros((len(boxes), 17, 3))
        for i, box in enumerate(boxes):
            kps[i, 5] = [box[0] + 8, box[1] + 18, 0.9]
            kps[i, 6] = [box[2] - 8, box[1] + 18, 0.9]
            kps[i, 11] = [box[0] + 8, box[1] + 48, 0.9]
            kps[i, 12] = [box[2] - 8, box[1] + 48, 0.9]
            kps[i, 15] = [box[0] + 10, box[3] - 2, 0.8]
            kps[i, 16] = [box[2] - 10, box[3] - 2, 0.7]
        result = type("Result", (), {})()
        result.boxes = _Boxes(boxes)
        result.keypoints = _Keypoints(kps)
        return [result]


def _video(path, n, fps):
    writer = cv2.VideoWriter(str(path), cv2.VideoWriter_fourcc(*"mp4v"), fps, (W, H))
    frame = np.full((H, W, 3), GRASS, np.uint8)
    frame[80:180, 40:90] = WHITE
    frame[90:200, 180:240] = RED
    for _ in range(n):
        writer.write(frame)
    writer.release()


def _kit_model():
    frame = np.full((H, W, 3), GRASS, np.uint8)
    frame[80:180, 40:90] = WHITE
    frame[90:200, 180:240] = RED
    feats = [teams.kit_feature(frame, box) for box in ([40, 80, 90, 180], [180, 90, 240, 200]) for _ in range(4)]
    model = teams.fit(feats)
    assert model is not None
    return model


def test_closeup_keeps_pitch_people_and_drops_background_and_stands(tmp_path):
    video = tmp_path / "clip.mp4"
    _video(video, n=3, fps=10.0)
    analysis = {
        "shots": [{"id": 1, "start": 0.0, "end": 0.2}],
        "frames": [{"t": 0.0, "shot": 1, "ball": None}, {"t": 0.1, "shot": 1, "ball": None}],
    }
    cap = cv2.VideoCapture(str(video))
    out = fouls.closeup_analysis(analysis, analysis["shots"], cap, 10.0, _Pose(), "cpu", clip_model=_kit_model())
    cap.release()

    assert [f["t"] for f in out["frames"]] == [0.0, 0.1]
    players = out["frames"][0]["players"]
    boxes = [tuple(p["bbox"]) for p in players]
    assert (120.0, 100.0, 150.0, 159.0) not in boxes  # 59 px
    assert (100.0, 8.0, 140.0, 72.0) not in boxes     # feet at 0.3 of the frame
    assert (250.0, 110.0, 290.0, 170.0) in boxes      # 60 px
    assert (100.0, 8.0, 140.0, 73.0) in boxes
    assert all(p["track_id"] >= fouls.CLOSEUP_ID_BASE for p in players)
    assert all(p["x"] is None and p["y"] is None and p["source"] == "closeup_pose" for p in players)
    by_box = {tuple(p["bbox"]): p for p in players}
    assert by_box[(40.0, 80.0, 90.0, 180.0)]["team"] == "A"
    assert by_box[(180.0, 90.0, 240.0, 200.0)]["team"] == "B"
    assert by_box[(0.0, 90.0, 50.0, 190.0)]["clipped"] is True
    assert by_box[(40.0, 80.0, 90.0, 180.0)]["clipped"] is False
    assert [p["track_id"] for p in out["frames"][1]["players"]] == [p["track_id"] for p in players]


def test_closeup_copies_a_ball_only_within_six_hundredths(tmp_path):
    video = tmp_path / "clip.mp4"
    fps = 50.0
    _video(video, n=11, fps=fps)
    ball = {"image": [10.0, 20.0]}
    analysis = {
        "shots": [{"id": 1, "start": 0.14, "end": 0.20}],
        "frames": [
            {"t": 0.14, "shot": 1, "ball": ball},
            {"t": 0.20, "shot": 1, "ball": None},
        ],
    }
    cap = cv2.VideoCapture(str(video))
    copied = fouls.closeup_analysis(analysis, analysis["shots"], cap, fps, _Pose(), "cpu", clip_model=_kit_model())
    cap.release()
    by_t = {f["t"]: f["ball"] for f in copied["frames"]}
    assert by_t[0.14] == ball
    assert by_t[0.20] is None  # 0.06 s away is not this moment

    analysis["frames"][0]["t"] = 0.141
    cap = cv2.VideoCapture(str(video))
    kept = fouls.closeup_analysis(analysis, analysis["shots"], cap, fps, _Pose(), "cpu", clip_model=_kit_model())
    cap.release()
    assert {f["t"]: f["ball"] for f in kept["frames"]}[0.20] == ball
