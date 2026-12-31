"""Identity gates that decide whether two detections are the same person.

A kit share treated as a majority, or an appearance match that ignores role,
hands a replay identity to the wrong player.
"""

import numpy as np

from var_cv import reid, track


def appearance(hot):
    row = np.zeros(24)
    row[hot] = 1.0
    return np.stack([row] * 4)


SAME = appearance(0)
OTHER = appearance(1)


def unit(app, team="A", role="player", name="u"):
    return {"app": app, "team": team, "role": role, "name": name}


def test_a_track_kit_needs_seventy_percent_of_its_votes():
    assert track._track_team({}) is None
    assert track._track_team({"A": 1}) == "A"
    # Two votes against one is a majority, but not the 70% the tracker requires.
    assert track._track_team({"A": 2, "B": 1}) is None
    assert 7 / 10 == track.TEAM_SHARE
    assert track._track_team({"A": 7, "B": 3}) == "A"
    assert track._track_team({"A": 6, "B": 4}) is None


def test_appearance_match_keeps_role_and_refuses_a_tied_kit():
    player = unit(SAME, role="player", name="outfield")
    keeper = unit(SAME, role="goalkeeper", name="keeper")
    other_kit = unit(SAME, team="B", name="opponent")
    distinct = unit(OTHER, name="other")
    twin = unit(SAME, name="twin")

    matched = reid._appearance_match([player], [distinct, unit(SAME, name="same")], 0.3)
    assert len(matched) == 1 and matched[0][0] == 0 and matched[0][1]["name"] == "same"

    # Live linking may treat a keeper as compatible with an outfield player; appearance-only
    # matching across a replay still requires the same role.
    assert reid._compatible(player, keeper)
    assert reid._appearance_match([player], [keeper], 0.3) == []
    assert reid._appearance_match([player], [other_kit], 0.3) == []
    assert reid._appearance_match([player], [twin, unit(SAME, name="twin-2")], 0.3) == []

    # Distance 1.0 at sigma 1/3 is chi^2 9, the gate; a tighter sigma refuses the same pair.
    assert reid.dist(SAME, OTHER) == 1.0
    kept = reid._appearance_match([player], [distinct], 1 / 3)
    assert len(kept) == 1 and kept[0][1]["name"] == "other"
    assert reid._appearance_match([player], [distinct], 0.3) == []
    assert reid._appearance_match([], [player], 0.3) == []
    assert reid._appearance_match([player], [], 0.3) == []
