"""Close-up kit reads the posed shirt, not the detector box.

A close-up box is often cut by the frame, so the box torso band can be shorts or sky.
Reading that band as the kit swaps the two players in the challenge.
"""

import numpy as np

from var_cv import fouls, teams

GRASS = (40, 140, 40)
WRONG = (200, 40, 40)  # the colour sitting in the detector-box torso band
SHIRT = (235, 235, 235)
BOX = [20, 10, 180, 190]


def _pose(conf=0.9):
    kps = np.zeros((17, 3))
    for name, xy in {"lsho": (70, 90), "rsho": (130, 90), "lhip": (75, 140), "rhip": (125, 140)}.items():
        kps[fouls.K[name]] = [*xy, conf]
    return kps


def _frame():
    """Detector-box torso is WRONG; the posed shirt rectangle is SHIRT."""
    frame = np.full((200, 200, 3), GRASS, np.uint8)
    x1, y1, x2, y2 = BOX
    w, h = x2 - x1, y2 - y1
    frame[int(y1 + 0.15 * h):int(y1 + 0.5 * h), int(x1 + 0.25 * w):int(x2 - 0.25 * w)] = WRONG
    # Same rectangle torso_kit builds from the four torso keypoints above.
    frame[95:130, 79:121] = SHIRT
    return frame


def test_posed_shirt_is_read_instead_of_the_box_torso_band():
    frame = _frame()
    posed = fouls.torso_kit(frame, _pose(), BOX)
    boxed = teams.kit_feature(frame, BOX)
    assert posed is not None and boxed is not None
    assert tuple(posed[1]) == SHIRT
    assert tuple(boxed[1]) == WRONG
    assert not np.allclose(posed[0], boxed[0])


def test_too_few_or_faint_torso_keypoints_fall_back_to_the_box():
    frame = _frame()
    boxed = teams.kit_feature(frame, BOX)

    assert fouls.torso_kit(frame, None, BOX)[1].tolist() == boxed[1].tolist()

    two = _pose()
    two[fouls.K["lhip"], 2] = 0.4
    two[fouls.K["rhip"], 2] = 0.4
    assert fouls.torso_kit(frame, two, BOX)[1].tolist() == boxed[1].tolist()

    faint = _pose(conf=0.49)
    assert fouls.torso_kit(frame, faint, BOX)[1].tolist() == boxed[1].tolist()

    visible = _pose(conf=0.5)
    assert tuple(fouls.torso_kit(frame, visible, BOX)[1]) == SHIRT
