"""Feet pixels and incident anchors that decide whether a replay can be synced to the live camera."""

import json

import numpy as np

from var_cv import crossview

SIZE = (1280, 720)


def person(**over):
    body = {"bbox": [100, 100, 140, 200]}
    body.update(over)
    return body


def test_foot_uses_confident_ankles_and_drops_a_lying_or_cut_off_body():
    assert np.allclose(crossview._foot(person(), SIZE), [120.0, 200.0])
    assert np.allclose(crossview._foot(person(ankles=[[110, 190, 0.5], [130, 192, 0.5]]), SIZE), [120.0, 191.0])
    # Weak ankles are not replaced by the box bottom: a guessed foot would drag the camera solve.
    assert crossview._foot(person(ankles=[[110, 190, 0.9], [130, 192, 0.49]]), SIZE) is None
    assert crossview._foot(person(bbox=[100, 100, 220, 140]), SIZE) is None  # wider than tall: on the ground
    assert crossview._foot(person(bbox=[100, 600, 140, 717]), SIZE) is None  # box bottom on the last 3 px
    assert np.allclose(crossview._foot(person(bbox=[100, 600, 140, 716]), SIZE), [120.0, 716.0])
    assert crossview._foot(person(bbox=[0, 100, 4, 200]), SIZE) is None  # foot x = 2, inside the 3 px border
    assert np.allclose(crossview._foot(person(bbox=[1, 100, 5, 200]), SIZE), [3.0, 200.0])


def _incident(t, conf, challenger="A", victim="B", contact=True, track=1, global_id=None):
    return {
        "t": t,
        "indicators": {"contact": {"value": contact, "confidence": conf}},
        "players": {
            "challenger": {"team": challenger, "track_id": track, "global_id": global_id},
            "victim": {"team": victim, "track_id": track + 1, "global_id": None if global_id is None else global_id + 1},
        },
    }


def test_anchors_pair_opposing_contacts_and_honour_a_given_sync_point(tmp_path):
    live, replay = tmp_path / "live", tmp_path / "replay"
    live.mkdir()
    replay.mkdir()
    (live / "fouls.json").write_text(json.dumps({"incidents": [
        _incident(2.0, 0.9, track=1, global_id=11),
        _incident(3.0, 0.4, track=3, global_id=13),
        _incident(4.0, 0.8, challenger="A", victim="A", track=5, global_id=15),
        _incident(5.0, 0.7, contact=False, track=7, global_id=17),
        _incident(6.0, 0.6, track=9, global_id=19),
        _incident(7.0, 0.5, track=11, global_id=21),
    ]}))
    (replay / "fouls.json").write_text(json.dumps({"incidents": [
        _incident(23.2, 0.95, track=101),
        _incident(24.0, 0.2, track=103),
        _incident(25.0, 0.5, track=105),
        _incident(26.0, 0.4, track=107),
        _incident(27.0, 0.3, track=109),
    ]}))

    paired = crossview.anchors_from(live, replay)
    assert [(a["live_t"], a["replay_t"]) for a in paired] == [
        (2.0, 23.2), (2.0, 25.0), (2.0, 26.0), (2.0, 27.0),
        (6.0, 23.2), (6.0, 25.0), (6.0, 26.0), (6.0, 27.0),
        (7.0, 23.2), (7.0, 25.0), (7.0, 26.0), (7.0, 27.0),
    ]
    assert paired[0]["live_pair"] == [11, 12] and paired[0]["replay_pair"] == [101, 102]
    # Same-team contact, a miss, and the 4th-most confident live hit never become anchors.
    assert all(a["live_t"] not in (3.0, 4.0, 5.0) for a in paired)
    assert all(a["replay_t"] != 24.0 for a in paired)

    close = crossview.anchors_from(live, replay, (2.2, 23.4))
    assert close == [{"live_t": 2.2, "replay_t": 23.4, "source": "--anchor", "live_pair": [11, 12], "replay_pair": [101, 102]}]
    far = crossview.anchors_from(live, replay, (2.31, 23.51))
    assert far[0]["live_pair"] is None and far[0]["replay_pair"] is None
    assert crossview.anchors_from(tmp_path / "missing", tmp_path / "gone") == []
