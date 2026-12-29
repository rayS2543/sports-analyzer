"""Contact distance is to the struck segment, not to an infinite line.

A foot past the end of a shin must measure to the nearer joint. A zero-length
segment (a single-point part) must measure to that point.
"""

from var_cv.fouls import seg_dist


def test_distance_is_to_the_segment_and_clamps_past_either_end():
    dist, s = seg_dist((5.0, 1.0), (0.0, 0.0), (10.0, 0.0))
    assert dist == 1.0 and s == 0.5

    past_end, s_end = seg_dist((12.0, 0.0), (0.0, 0.0), (10.0, 0.0))
    assert past_end == 2.0 and s_end == 1.0

    past_start, s_start = seg_dist((-3.0, 4.0), (0.0, 0.0), (10.0, 0.0))
    assert past_start == 5.0 and s_start == 0.0


def test_a_zero_length_segment_measures_to_that_point():
    dist, s = seg_dist((3.0, 4.0), (0.0, 0.0), (0.0, 0.0))
    assert dist == 5.0 and s == 0.0
