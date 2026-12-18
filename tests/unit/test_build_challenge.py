"""build_challenge.py: the public data of a matchday from the squad, the pool and Claude's plan."""
import pytest

import build_challenge


def test_the_pool_file_reads_entries_split_by_semicolons_and_lines_and_skips_comments(tmp_path):
    pool = tmp_path / "pool.txt"
    pool.write_text("# source\nAlpha|A|ALP|12|90;Beta|C|BOR|7.5|60;\nGamma|D|CAS|3|55\n", encoding="utf-8")

    players = build_challenge.read_pool(pool)

    assert players == [{"name": "Alpha", "role": "A", "club": "ALP", "price": 12.0},
                       {"name": "Beta", "role": "C", "club": "BOR", "price": 7.5},
                       {"name": "Gamma", "role": "D", "club": "CAS", "price": 3.0}]


@pytest.mark.parametrize("league_name, pool_name, same", [
    ("Milinkovic-Savic", "Milinkovic-Savic V.", True),   # the pool adds an initial
    ("Martinez L.", "Martinez L.", True),
    ("Martinez", "Martinez Jo.", True),
    ("Paz", "Pazzini", False),                            # a longer name is someone else
])
def test_a_squad_player_matches_the_pool_name_with_an_extra_initial_only(league_name, pool_name, same):
    squad_player = {"name": league_name, "role": "P", "club": "NAP"}

    assert build_challenge.same_player(squad_player, {"name": pool_name, "role": "P", "club": "NAP"}) is same


def test_players_of_another_club_never_match():
    assert not build_challenge.same_player({"name": "Rossi", "role": "D", "club": "ALP"},
                                           {"name": "Rossi", "role": "D", "club": "BOR"})


def test_owned_players_leave_the_pool_and_take_its_name_and_claude_picks_are_hashed_not_published():
    squad = {"credits": 4, "players": [{"name": "Star", "role": "A", "club": "ALP", "price": 20},
                                       {"name": "Old", "role": "A", "club": "BOR", "price": 5, "status": "injured"}]}
    pool = [{"name": "Star K.", "role": "A", "club": "ALP", "price": 20.0},
            {"name": "New", "role": "A", "club": "CAS", "price": 6.0}]
    claude = {"transfers": [{"out": "Old", "in": {"name": "New", "role": "A"}, "why": "plays"}]}

    data, picks = build_challenge.build(squad, pool, claude, None, 17, "2027-01-02T12:30:00+01:00", None, "test",
                                        "2026-12-18T15:00:00+00:00")

    assert [p["name"] for p in data["squad"]["players"]] == ["Star K.", "Old"]
    assert data["squad"]["players"][1]["status"] == "injured"
    assert [p["name"] for p in data["pool"]] == ["New"]
    assert picks["claude"]["transfers"] == [{"out": "Old", "in": "New", "why": "plays"}]
    assert picks["manager"] is None
    assert "claude" not in data and len(data["claude_picks_sha256"]) == 64
