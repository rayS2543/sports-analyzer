"""Identity-swap repair around an occlusion.

A swap that is repaired on weak appearance evidence, or left in place when the kits
clearly crossed, puts the wrong person on every later frame of the shot.
"""

import numpy as np

from var_cv import reid


def _hist(weight_a):
    feat = np.zeros((4, 24))
    feat[:, 0] = weight_a
    feat[:, 1] = 1.0 - weight_a
    return feat


def _crossing(after_left, after_right, drop_before=False):
    frames, emb, clean = [], {}, set()
    before_a, before_b = _hist(1.0), _hist(0.0)
    for k in range(20):
        if k < 8:
            boxes = [([10, 10, 30, 70], 1, before_a), ([80, 10, 100, 70], 2, before_b)]
        elif k <= 12:
            boxes = [([40, 10, 60, 70], 1, before_a), ([45, 10, 65, 70], 2, before_b)]
        else:
            boxes = [([10, 10, 30, 70], 1, after_left), ([80, 10, 100, 70], 2, after_right)]
        players = []
        for i, (box, tid, app) in enumerate(boxes):
            players.append({"track_id": tid, "bbox": box, "foot": [(box[0] + box[2]) / 2.0, float(box[3])]})
            emb[(k, i)] = app
            if not (8 <= k <= 12) and not (drop_before and k < 6):
                clean.add((k, i))
        frames.append({"t": k / 10.0, "players": players})
    return frames, emb, clean


def test_a_clear_kit_swap_is_repaired_and_the_same_kits_are_left():
    swapped, emb, clean = _crossing(_hist(0.0), _hist(1.0))
    fixed = reid.fix_swaps(swapped, emb, clean, 0.05)
    assert fixed and fixed[0][1:] == (1, 2)
    assert [p["track_id"] for p in swapped[0]["players"]] == [1, 2]
    assert [p["track_id"] for p in swapped[-1]["players"]] == [2, 1]

    kept, emb, clean = _crossing(_hist(1.0), _hist(0.0))
    assert reid.fix_swaps(kept, emb, clean, 0.05) == []
    assert [p["track_id"] for p in kept[-1]["players"]] == [1, 2]


def test_a_swap_needs_appearance_on_both_sides_and_a_lead_past_the_noise():
    missing, emb, clean = _crossing(_hist(0.0), _hist(1.0), drop_before=True)
    assert reid.fix_swaps(missing, emb, clean, 0.05) == []
    assert [p["track_id"] for p in missing[-1]["players"]] == [1, 2]

    after_left, after_right = _hist(0.35), _hist(0.65)
    keep = reid.dist(_hist(1.0), after_left) + reid.dist(_hist(0.0), after_right)
    swap = reid.dist(_hist(1.0), after_right) + reid.dist(_hist(0.0), after_left)
    sigma = (keep - swap) / reid.SWAP_SIGMAS
    on_bar, emb, clean = _crossing(after_left, after_right)
    assert reid.fix_swaps(on_bar, emb, clean, sigma) == []
    past, emb, clean = _crossing(after_left, after_right)
    assert reid.fix_swaps(past, emb, clean, float(np.nextafter(sigma, 0.0)))

    # The 25% floor still refuses a swap when the appearance lead is smaller than that share.
    weak_left, weak_right = _hist(0.4), _hist(0.6)
    weak, emb, clean = _crossing(weak_left, weak_right)
    keep = reid.dist(_hist(1.0), weak_left) + reid.dist(_hist(0.0), weak_right)
    swap = reid.dist(_hist(1.0), weak_right) + reid.dist(_hist(0.0), weak_left)
    assert keep - swap < 0.25 * keep
    assert reid.fix_swaps(weak, emb, clean, 0.01) == []
