"""Incident-level lean aggregation. A lean is never a verdict, but the reading shown
for the incident has to follow the grounds: one red lean wins, and a split that is
not unanimously away from red stays no_lean.
"""

import var_fouls


def lean(reading, lo, hi, basis):
    return {
        "reading": reading,
        "p_red": [lo, hi],
        "probability": None if reading == "no_lean" else (lo if reading == "red" else 1 - hi),
        "basis": basis,
        "settle": [],
        "decisive": False,
        "note": "n",
    }


def test_one_ground_leaning_red_is_the_incident_lean():
    got = var_fouls.lean_of({
        "serious_foul_play": lean("red", 0.8, 0.9, "sfp"),
        "violent_conduct": lean("not_red", 0.1, 0.2, "vc"),
        "dogso": lean("no_lean", 0.4, 0.6, "dogso"),
    })
    assert got["reading"] == "red" and got["ground"] == "serious_foul_play"
    assert got["decisive"] is False and got["basis"] == "sfp"


def test_the_incident_leans_not_red_only_when_every_ground_does():
    all_away = {
        "serious_foul_play": lean("not_red", 0.1, 0.2, "sfp"),
        "violent_conduct": lean("not_red", 0.05, 0.15, "vc"),
        "dogso": lean("not_red", 0.2, 0.3, "dogso"),
    }
    got = var_fouls.lean_of(all_away)
    assert got["reading"] == "not_red" and got["ground"] == "dogso"

    split = dict(all_away)
    split["violent_conduct"] = lean("no_lean", 0.4, 0.6, "vc")
    got = var_fouls.lean_of(split)
    assert got["reading"] == "no_lean" and got["probability"] is None
    assert got["ground"] == "violent_conduct"
