"""score_challenge.py: every entry is the squad after its transfers, scored by its best possible lineup."""
import score
import export_votes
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


def vote(nick, *transfers):
    return {"voter": f"voter-{nick}", "nick": nick, "transfers": plan(*transfers)["transfers"]}


def plan(*transfers):
    return {"transfers": [{"out": o, "in": i} for o, i in transfers]}


def test_an_entry_scores_the_best_lineup_of_its_squad_after_the_transfers():
    # Gk 6 + Def 6 + Mid 6 + Fwd One 9 + Fwd Star 12 = 39
    assert score_challenge.points(rules(), challenge(), plan(("Fwd Two", "Fwd Star"))["transfers"], ratings()) == 39


def test_claude_and_the_voters_are_ranked_together_by_points():
    votes = [vote("Keeper"),                                     # 6+6+6+9+4 = 31
             vote("Bold", ("Fwd One", "Fwd Star"))]              # 6+6+6+4+12 = 34
    picks = {"claude": plan(("Fwd Two", "Fwd Star")), "manager": plan(("Fwd Two", "Fwd Cheap"))}  # 39 and 32

    result = score_challenge.score_matchday(rules(), challenge(), picks, votes, ratings())

    assert [(r["rank"], r["who"], r["points"], r["award"]) for r in result["ranking"]] == [
        (1, "Claude", 39, 25), (2, "Bold", 34, 18), (3, "Manager", 32, 15), (4, "Keeper", 31, 12)]
    assert (result["claude_rank"], result["voters_ahead_of_claude"], result["no_transfers"]) == (1, 0, 31)
    assert result["voters_median"] == 32.5
    assert result["voters_behind_claude"] == 2


def test_equal_points_share_a_rank_and_the_next_rank_is_skipped():
    entries = [{"who": "b", "points": 30}, {"who": "a", "points": 30}, {"who": "c", "points": 20}]

    ranked = score_challenge.rank(entries)

    assert [(e["who"], e["rank"]) for e in ranked] == [("a", 1), ("b", 1), ("c", 3)]


def test_every_voter_is_published_under_a_hash_of_the_voter_id_never_the_id():
    votes = [vote(f"V{i}", ("Fwd One", "Fwd Star")) for i in range(7)]
    picks = {"claude": plan(), "manager": None}

    result = score_challenge.score_matchday(rules(), challenge(), picks, votes, ratings())

    assert [r["who"] for r in result["ranking"]] == [f"V{i}" for i in range(7)] + ["Claude"]
    assert result["claude_rank"] == 8
    assert all(r["id"].startswith("v") and "voter-" not in r["id"] for r in result["ranking"][:7])
    assert len({r["id"] for r in result["ranking"]}) == 8


def test_awards_follow_the_formula_one_table_and_stop_after_tenth():
    assert [score_challenge.award(r) for r in (1, 2, 3, 10, 11, 50)] == [25, 18, 15, 1, 0, 0]


def test_tied_entries_share_the_higher_award():
    votes = [vote("A", ("Fwd Two", "Fwd Star")), vote("B")]  # A 39 ties Claude, B 31
    picks = {"claude": plan(("Fwd Two", "Fwd Star")), "manager": None}

    result = score_challenge.score_matchday(rules(), challenge(), picks, votes, ratings())

    assert [(r["who"], r["rank"], r["award"]) for r in result["ranking"]] == [("A", 1, 25), ("Claude", 1, 25), ("B", 3, 15)]


def test_before_any_matchday_the_leaderboard_lists_claude_and_the_manager_at_zero():
    board = score_challenge.leaderboard([])

    assert [(e["who"], e["points"], e["rank"]) for e in board["standings"]] == [("Claude", 0, 1), ("Manager", 0, 1)]


def test_the_leaderboard_adds_awards_across_matchdays_under_the_latest_nickname():
    def row(rank, id_, who, award):
        return {"rank": rank, "id": id_, "who": who, "points": 0, "award": award}
    md17 = {"matchday": 17, "ranking": [row(1, "claude", "Claude", 25), row(2, "va", "Ann", 18), row(3, "manager", "Manager", 15)]}
    md18 = {"matchday": 18, "ranking": [row(1, "va", "Annie", 25), row(2, "claude", "Claude", 18), row(3, "vb", "Bob", 15)]}

    standings = score_challenge.standings([md18, md17])

    assert [(e["rank"], e["who"], e["points"], e["played"], e["wins"]) for e in standings] == [
        (1, "Annie", 43, 2, 1), (1, "Claude", 43, 2, 1), (3, "Bob", 15, 1, 0), (3, "Manager", 15, 1, 0)]


def test_exported_votes_carry_their_voter_id():
    flat = ["id-1", '{"nick": "Ann", "transfers": []}', "id-2", '{"nick": "Bob", "transfers": []}']

    assert export_votes.parse(flat) == [{"nick": "Ann", "transfers": [], "voter": "id-1"},
                                        {"nick": "Bob", "transfers": [], "voter": "id-2"}]
