"""score.py: points of a lineup with the real ratings, following the example rulebook."""
import pytest

import score
from tests.helpers.squads import lineup_343, rating, rules, squad

STARTERS = lineup_343()["starters"]


def all_starters_rated(value=6.0, **per_player):
    """Every starter gets `value`; per_player overrides single entries (None = no rating)."""
    ratings = {name: rating(value) for name in STARTERS}
    ratings.update(per_player)
    return score.Ratings({"ratings": ratings})


@pytest.mark.parametrize("points, goals", [(65.5, 0), (66, 1), (69.5, 1), (70, 2), (74, 3), (93.5, 7)])
def test_goals_start_at_66_points_and_add_one_every_4(points, goals):
    assert score.goals(rules(), points) == goals


@pytest.mark.parametrize("value, bonus", [(4.0, -1.5), (4.5, -1.5), (5.0, -1.0), (5.5, -0.5), (6.0, 0.0),
                                          (6.5, 0.5), (7.0, 1.0), (7.5, 1.5), (9.0, 1.5)])
def test_captain_bonus_follows_the_rating_table_of_the_rulebook(value, bonus):
    assert score.captain_bonus(rules(), value) == bonus


def test_eleven_clean_starters_score_their_fanta_scores_plus_captain_and_fair_play():
    ratings = all_starters_rated(6.0, C1=rating(7.5, fanta=10.5))

    result = score.score(rules(), squad(), lineup_343(), ratings)

    # 10 x 6 + 10.5 = 70.5, captain C1 rated 7.5 -> +1.5, no cards -> +1
    assert result["total"] == 73.0
    assert result["goals"] == 2
    assert (result["captain"], result["captain_bonus"], result["fair_play"]) == ("C1", 1.5, 1)


def test_a_starter_without_rating_is_replaced_by_the_first_rated_bench_player_of_the_same_role():
    ratings = all_starters_rated(6.0, D2=None, D4=None, D5=rating(7.0), C5=rating(9.0))

    result = score.score(rules(), squad(), lineup_343(), ratings)

    # D4 is first on the bench but unrated, so D5 comes in; C5 must not replace a defender
    assert result["on_pitch"] == 11
    assert result["substitutions"] == 1
    assert result["fanta_scores"] == 10 * 6.0 + 7.0


def test_no_more_than_five_substitutions_are_made():
    # Six unrated starters, each with a rated same-role bench player: only five may come in
    lineup = lineup_343(starters=STARTERS, bench=["D4", "D5", "D6", "C5", "C6", "C7"])
    unrated = {n: None for n in ["D1", "D2", "D3", "C1", "C2", "C3"]}
    ratings = all_starters_rated(6.0, **unrated, **{n: rating(6) for n in ["D4", "D5", "D6", "C5", "C6", "C7"]})

    result = score.score(rules(), squad(), lineup, ratings)

    assert result["substitutions"] == 5
    assert result["on_pitch"] == 10


def test_the_vice_captain_counts_when_the_captain_gets_no_rating():
    ratings = all_starters_rated(6.0, C1=None, A1=rating(5.0))

    result = score.score(rules(), squad(), lineup_343(bench=[]), ratings)

    assert (result["captain"], result["captain_bonus"]) == ("A1", -1.0)


def test_one_booking_cancels_the_fair_play_bonus():
    ratings = all_starters_rated(6.0, A3=rating(6.0, yellow=True))

    result = score.score(rules(), squad(), lineup_343(), ratings)

    assert result["fair_play"] == 0


def test_playing_with_ten_cancels_the_fair_play_bonus():
    ratings = all_starters_rated(6.0, A3=None)

    result = score.score(rules(), squad(), lineup_343(bench=[]), ratings)

    assert result["on_pitch"] == 10
    assert result["fair_play"] == 0


def test_the_best_lineup_in_hindsight_scores_at_least_as_much_as_any_real_lineup():
    sq = squad()
    ratings = score.Ratings({"ratings": {p["name"]: rating(5.0 + (i % 7) * 0.5, fanta=4.0 + (i * 37 % 11))
                                         for i, p in enumerate(sq["players"])}})

    best_lineup, best = score.best_in_hindsight(rules(), sq, ratings)
    fielded = score.score(rules(), sq, lineup_343(), ratings)

    assert best["total"] >= fielded["total"]
    assert best_lineup["formation"] in rules()["lineup"]["formations"]
