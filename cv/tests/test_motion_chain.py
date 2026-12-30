"""Camera-motion segments used to carry a replay homography.

A chain that crosses a missing motion, or that applies the pan in the wrong direction,
puts later replay feet on the wrong pixels and calibrates the camera to the wrong people.
"""

import numpy as np
import pytest

from var_cv import crossview


def _shift(dx, dy=0.0):
    return np.array([[1.0, 0.0, dx], [0.0, 1.0, dy], [0.0, 0.0, 1.0]])


def test_a_missing_camera_motion_starts_a_new_segment():
    motions = [None, _shift(4.0), _shift(3.0), None, _shift(2.0)]
    assert crossview.segments(motions) == [0, 0, 0, 1, 1]


def test_the_motion_chain_stops_at_a_break_and_undoes_the_pan():
    motions = [None, _shift(10.0, -4.0), _shift(6.0, 2.0), None, _shift(8.0)]
    chained = crossview.chain(motions, 1)

    assert np.allclose(chained[1], np.eye(3))
    # Frame 2 moved 6 px right and 2 px down from frame 1, so a point on frame 2 maps back.
    mapped = chained[2] @ np.array([20.0, 10.0, 1.0])
    assert mapped[:2] == pytest.approx([14.0, 8.0])
    # Frame 0 is reached by applying frame 1's motion: +10 px, -4 px.
    back = chained[0] @ np.array([20.0, 10.0, 1.0])
    assert back[:2] == pytest.approx([30.0, 6.0])
    assert chained[3] is None and chained[4] is None

    later = crossview.chain(motions, 4)
    assert later[0] is None and later[3] is not None
    assert np.allclose(later[4], np.eye(3))
