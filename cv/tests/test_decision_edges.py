"""Inclusive edges of the decisions that accept a calibration, a speed, a pass, or a foul.

These gates sit on measured numbers. A comparison that flips at the stated value accepts a
tracking glitch or drops a legal event, and the checks below are the values themselves.
"""

import math
from types import SimpleNamespace

import numpy as np
import pytest

from var_cv import crossview, fouls, pitch, temporal


def _calibration(**over):
    row = {"H": np.eye(3), "sigma": 1.0, "support": pitch.MIN_SUPPORT, "worst": pitch.MIN_LINE_SUPPORT,
           "error_m": pitch.MAX_ERROR_M, "uncertainty_m": pitch.MAX_POSITION_ERROR_M}
    row.update(over)
    return row


def test_a_calibration_on_every_line_check_boundary_is_accepted():
    assert pitch.passes(_calibration())
    assert not pitch.passes(_calibration(H=None))
    assert not pitch.passes(_calibration(sigma=None))
    assert not pitch.passes(_calibration(support=math.nextafter(pitch.MIN_SUPPORT, 0.0)))
    assert not pitch.passes(_calibration(worst=math.nextafter(pitch.MIN_LINE_SUPPORT, 0.0)))
    assert not pitch.passes(_calibration(error_m=math.nextafter(pitch.MAX_ERROR_M, math.inf)))
    assert not pitch.passes(_calibration(uncertainty_m=math.nextafter(pitch.MAX_POSITION_ERROR_M, math.inf)))


def _ends(t0, t1, x0, x1):
    return [(t0, {"x": x0, "y": 0.0}, None), (t1, {"x": x1, "y": 0.0}, None)]


def test_a_sprint_at_the_cap_is_a_speed_and_a_slow_motion_glitch_is_not():
    # Finite difference, not the stored vx/vy. The cap is what stops a track swap becoming force.
    cap = fouls.MAX_SPEED_MPS
    t0, t1, query = 0.0, 0.5, 0.25
    dist = cap * (t1 - t0)
    kept, how = fouls._velocity(_ends(t0, t1, 0.0, dist), query)
    assert how.startswith("finite") and kept == pytest.approx((cap, 0.0))
    over = math.nextafter(dist, math.inf)
    assert fouls._velocity(_ends(t0, t1, 0.0, over), query) == (None, None)

    # Half-speed tape: the same 10.5 m/s is 2.625 m of picture. Forgetting to restore real time
    # would report 5.25 m/s, and a 12 m/s jump would look like a legal 6 m/s.
    tape = cap * (t1 - t0) * 0.5
    half, _ = fouls._velocity(_ends(t0, t1, 0.0, tape), query, speed=0.5)
    assert half == pytest.approx((cap, 0.0))
    full, _ = fouls._velocity(_ends(t0, t1, 0.0, tape), query, speed=1.0)
    assert full == pytest.approx((cap * 0.5, 0.0))
    assert fouls._velocity(_ends(t0, t1, 0.0, 3.0), query, speed=0.5) == (None, None)
    real, _ = fouls._velocity(_ends(t0, t1, 0.0, 3.0), query, speed=1.0)
    assert real == pytest.approx((6.0, 0.0))


def test_a_speed_needs_a_span_of_0_15s_inside_the_0_3s_window():
    moving = lambda t1: fouls._velocity([(0.0, {"x": 0.0, "y": 0.0}, None), (t1, {"x": 1.0, "y": 0.0}, None)], 0.075)
    assert moving(0.15)[0] is not None
    assert moving(math.nextafter(0.15, 0.0))[0] is None
    # 0.4 s either side of the query is outside the window, so the two samples are not a speed.
    assert fouls._velocity([(0.0, {"x": 0.0, "y": 0.0}, None), (0.8, {"x": 1.0, "y": 0.0}, None)], 0.4)[0] is None


def test_a_stored_velocity_is_trusted_for_a_fifth_of_a_second():
    sample = (1.0, {"x": 0.0, "y": 0.0, "vx": 4.0, "vy": 0.0}, None)
    assert fouls._velocity([sample], 1.2)[0] == (4.0, 0.0)
    assert fouls._velocity([sample], 1.21) == (None, None)
    # On that sample the analysis velocity wins over a position jump that would be a glitch.
    jumped = [sample, (1.2, {"x": 10.0, "y": 0.0}, None)]
    assert fouls._velocity(jumped, 1.0)[0] == (4.0, 0.0)


def test_above_the_ankle_is_the_top_of_the_shin_from_either_end():
    # shin parameter runs knee (0) -> ankle (1). The lowest 15% is the ankle, so the boundary is not above it.
    assert not fouls.above_ankle("shin", fouls.ABOVE_ANKLE_S, ("rkne", "rank"))
    assert fouls.above_ankle("shin", math.nextafter(fouls.ABOVE_ANKLE_S, 0.0), ("rkne", "rank"))
    # The same band when the segment is stored ankle -> knee. Measuring from the stored start would invert it.
    at_ankle = 1.0 - fouls.ABOVE_ANKLE_S
    assert not fouls.above_ankle("shin", at_ankle, ("rank", "rkne"))
    assert not fouls.above_ankle("shin", 0.0, ("rank", "rkne"))
    assert fouls.above_ankle("shin", 0.5, ("rank", "rkne"))


class _Kit:
    def __init__(self, margin, odd=False):
        self._margin, self._odd = margin, odd

    def margin(self, feature):
        return self._margin

    def odd(self, feature):
        return self._odd

    def predict(self, feature):
        return "A"


def test_a_kit_reading_at_the_margin_is_not_a_team():
    # clear_kit: margin <= 0.3 is ambiguous, as is an odd kit. Just past 0.3 is a team.
    assert fouls.clear_kit(_Kit(0.3), "shirt") is None
    assert fouls.clear_kit(_Kit(math.nextafter(0.3, 1.0)), "shirt") == "A"
    assert fouls.clear_kit(_Kit(1.0, odd=True), "shirt") is None
    assert fouls.clear_kit(None, "shirt") is None
    assert fouls.clear_kit(_Kit(1.0), None) is None


def _frames(n, ok=False, shot=0, calibration=True):
    row = {"shot": shot, "players": [{}] * n}
    if calibration:
        row["calibration"] = {"ok": ok}
    return row


def test_a_close_up_is_an_uncalibrated_shot_averaging_under_six_players():
    shot = {"id": 0}
    assert fouls._is_closeup({"frames": [_frames(5)]}, shot)
    assert fouls._is_closeup({"frames": [_frames(5), _frames(6)]}, shot)  # mean 5.5
    assert not fouls._is_closeup({"frames": [_frames(6)]}, shot)
    assert not fouls._is_closeup({"frames": [_frames(5), _frames(7)]}, shot)  # mean 6
    assert not fouls._is_closeup({"frames": [_frames(2, ok=True), _frames(2)]}, shot)
    assert fouls._is_closeup({"frames": [_frames(2, calibration=False)]}, shot)
    assert not fouls._is_closeup({"frames": [_frames(2, shot=1)]}, shot)
    assert not fouls._is_closeup({"frames": []}, shot)


def test_a_replay_player_on_the_two_metre_line_confirms_the_camera():
    # Painted-line calibration cannot tell the two ends of the pitch apart. A replay person counts
    # as standing on a live player at exactly MATCH_M, and two live players are not enough to say so.
    shot = SimpleNamespace(t=np.array([10.0]))
    anchor = {"live_t": 0.0, "replay_t": 10.0}
    d = crossview.MATCH_M
    live = lambda tau: np.array([[0.0, 0.0], [10.0, 0.0], [0.0, 10.0]])
    on = {0: np.array([[d, 0.0], [10.0, d], [0.0, 10.0 + d]])}
    soft, near, people = crossview._match_frames(shot, anchor, on, live, 1.0, 0.0)
    assert people == 3 and near == 3 and soft > 0
    past = d + 1e-3
    off = {0: np.array([[past, 0.0], [10.0, past], [0.0, 10.0 + past]])}
    assert crossview._match_frames(shot, anchor, off, live, 1.0, 0.0)[1] == 0
    two = lambda tau: np.array([[0.0, 0.0], [0.0, 0.0]])
    coincident = {0: np.array([[0.0, 0.0], [0.0, 0.0], [0.0, 0.0]])}
    assert crossview._match_frames(shot, anchor, coincident, two, 1.0, 0.0) == (0, 0, 3)


def _pass(samples, receiver):
    frames = []
    for t, x in samples:
        frames.append({"t": t, "shot": 0, "calibration": {"ok": True, "source": "detected"},
                       "ball": {"x": x, "y": 30.0, "confidence": 0.8},
                       "players": [{"track_id": 1, "role": "player", "team": "A", "x": 30.5, "y": 30.0},
                                   {"track_id": 2, "role": "player", "team": "A", "x": receiver, "y": 30.0}]})
    return temporal.detect_passes(frames)


def test_a_pass_includes_four_and_forty_metres_per_second_and_five_metres():
    # Times are exact in binary so the measured speed is the boundary, not a 0.1 s rounding.
    hold = [(-0.5, 32.0), (-0.25, 32.0), (0.0, 32.0)]
    at_four = hold + [(0.5, 34.0), (1.0, 36.0), (1.5, 38.0), (2.0, 40.0), (2.5, 40.0)]
    under = hold + [(0.5, 34.0), (1.0, 36.0), (1.5, 38.0), (2.0, 39.98), (2.5, 39.98)]
    assert _pass(at_four, 40.0)[0]["ball_speed_mps"] == 4.0
    assert _pass(under, 39.98) == []

    at_forty = [(-0.25, 32.0), (0.0, 32.0), (0.125, 37.0), (0.25, 42.0), (0.375, 42.0)]
    over_forty = [(-0.25, 32.0), (0.0, 32.0), (0.125, 37.0), (0.25, 42.1), (0.375, 42.1)]
    assert _pass(at_forty, 42.0)[0]["ball_speed_mps"] == 40.0
    assert _pass(over_forty, 42.1) == []

    assert _pass([(0.0, 32.0), (0.5, 37.0), (1.0, 37.0)], 37.0)[0]["ball_speed_mps"] == 10.0
    assert _pass([(0.0, 32.0), (0.5, 36.99), (1.0, 36.99)], 36.99) == []
