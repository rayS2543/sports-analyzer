"""Identity distance needs a shirt reading; other missing bands may stay unused.

Matching two people whose shirts were never seen would chain the wrong tracks
across a cut. A missing sock band must not throw the comparison away.
"""

import numpy as np
import pytest

from var_cv import reid


def _app(shirt=0, socks=0):
    feat = np.zeros((len(reid.BANDS), int(np.prod(reid.BINS))))
    feat[0, 0] = 1.0
    feat[1, shirt] = 1.0
    feat[2, 0] = 1.0
    feat[3, socks] = 1.0
    return feat


def test_identical_shirts_have_zero_distance_and_a_missing_shirt_is_incomparable():
    same = _app()
    assert reid.dist(same, same) == 0.0
    assert np.isnan(reid.dist(same, None))
    assert np.isnan(reid.dist(None, same))

    no_shirt = same.copy()
    no_shirt[1] = np.nan
    assert np.isnan(reid.dist(same, no_shirt))
    assert np.isnan(reid.dist(no_shirt, no_shirt))


def test_a_missing_sock_band_still_compares_the_shirt():
    left, right = _app(socks=0), _app(socks=3)
    right[3] = np.nan
    assert reid.dist(left, right) == pytest.approx(0.0)

    other_shirt = _app(shirt=4)
    assert reid.dist(left, other_shirt) > 0.0


def test_mean_appearance_skips_unread_crops_and_is_empty_when_none_remain():
    a, b = _app(shirt=0), _app(shirt=0)
    b[3] = np.nan
    mean = reid.mean_app([None, a, b])
    assert mean is not None
    assert mean[1, 0] == pytest.approx(1.0)
    # nanmean keeps the sock band from the crop that still had one
    assert mean[3, 0] == pytest.approx(1.0)
    assert reid.mean_app([None, None]) is None
    assert reid.mean_app([]) is None
