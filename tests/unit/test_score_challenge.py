"""score_challenge.py: every entry is the squad after its transfers, scored by its best possible lineup."""
import score
import score_challenge
from tests.helpers.squads import rating, rules


def challenge():
    def p(name, role, price):
        return {"name": name, "role": role, "club": "ALP", "price": price}
    return {"matchday": 17,
            "squad": {"credits": 5, "players": [p("Gk One", "P", 10), p("Def One", "D", 8), p("Mid One", "C", 20),
                                                p("Fwd One", "A", 30), p("Fwd Two", "A", 4)]},
            "pool": [p("Fwd Star", "A", 36), p("Fwd Cheap", "A", 3)]}


def ratings():
    # Every rating is 6 (no captain bonus); fanta scores differ. Fewer than 11 players: no fair play bonus.
    fanta = {"Gk One": 6, "Def One": 6, "Mid One": 6, "Fwd One": 9, "Fwd Two": 4, "Fwd Star": 12, "Fwd Cheap": 5}
    return score.Ratings({"ratings": {name: rating(6, fanta=f) for name, f in fanta.items()}})


def plan(*transfers):
    return {"transfers": [{"out": o, "in": i} for o, i in transfers]}


def test_an_entry_scores_the_best_lineup_of_its_squad_after_the_transfers():
    # Gk 6 + Def 6 + Mid 6 + Fwd One 9 + Fwd Star 12 = 39
    assert score_challenge.points(rules(), challenge(), plan(("Fwd Two", "Fwd Star"))["transfers"], ratings()) == 39


def test_claude_and_the_voters_are_ranked_together_by_points():
    votes = [{"nick": "Keeper", "transfers": []},                                   # 6+6+6+9+4 = 31
             {"nick": "Bold", "transfers": [{"out": "Fwd One", "in": "Fwd Star"}]}]  # 6+6+6+4+12 = 34
    picks = {"claude": plan(("Fwd Two", "Fwd Star")), "manager": plan(("Fwd Two", "Fwd Cheap"))}  # 39 and 32

    result = score_challenge.score_matchday(rules(), challenge(), picks, votes, ratings())

    assert result["ranking"] == [{"rank": 1, "who": "Claude", "points": 39}, {"rank": 2, "who": "Bold", "points": 34},
                                 {"rank": 3, "who": "Manager", "points": 32}, {"rank": 4, "who": "Keeper", "points": 31}]
    assert (result["claude_rank"], result["voters_ahead_of_claude"], result["no_transfers"]) == (1, 0, 31)
    assert result["voters_median"] == 32.5


def test_equal_points_share_a_rank_and_the_next_rank_is_skipped():
    entries = [{"who": "b", "points": 30}, {"who": "a", "points": 30}, {"who": "c", "points": 20}]

    ranked = score_challenge.rank(entries)

    assert [(e["who"], e["rank"]) for e in ranked] == [("a", 1), ("b", 1), ("c", 3)]


def test_only_the_top_five_voters_are_published_but_claude_always_is():
    votes = [{"nick": f"V{i}", "transfers": [{"out": "Fwd One", "in": "Fwd Star"}]} for i in range(7)]
    picks = {"claude": plan(), "manager": None}

    result = score_challenge.score_matchday(rules(), challenge(), picks, votes, ratings())

    assert [r["who"] for r in result["ranking"]] == ["V0", "V1", "V2", "V3", "V4", "Claude"]
    assert result["claude_rank"] == 8
    assert result["voters_ahead_of_claude"] == 7
