"""Cross-view matching may use an unread kit, never the other team's.

A labelled replay player matched onto the other live kit puts the wrong person
into the replay camera solve.
"""

from var_cv.crossview import team_ok


def test_an_unread_replay_kit_may_match_any_live_team():
    assert team_ok(None, "A")
    assert team_ok(None, "B")
    assert team_ok(None, None)
    assert team_ok(None, "ref")


def test_a_labelled_replay_kit_matches_only_the_same_live_team():
    assert team_ok("A", "A")
    assert team_ok("B", "B")
    assert not team_ok("A", "B")
    assert not team_ok("B", "A")
    assert not team_ok("A", None)
    assert not team_ok("A", "ref")
