"""check.py: squad, transfers and lineup validation against the example rulebook."""
import pytest

import check
from tests.helpers.squads import lineup_343, player, rules, squad


def run_squad(sq):
    report = check.Report()
    check.check_squad(rules(), sq, report)
    return report


def run_transfers(sq, transfers, used=None):
    report = check.Report()
    plan = {"transfers": transfers}
    if used is not None:
        plan["transfers_used"] = used
    new_squad = check.check_transfers(rules(), sq, plan, report)
    return report, new_squad


def run_lineup(sq, lineup):
    report = check.Report()
    check.check_lineup(rules(), sq, lineup, report)
    return report


def swap(out, name, role, price):
    return {"out": out, "in": player(name, role, price)}


# Squad

def test_a_3_8_8_6_squad_is_valid():
    report = run_squad(squad())

    assert report.errors == []


def test_a_squad_with_a_missing_defender_names_the_role_and_the_count():
    sq = squad()
    sq["players"] = [p for p in sq["players"] if p["name"] != "D8"]

    report = run_squad(sq)

    assert report.errors == ["Role D: 7 players, 8 required."]


def test_a_player_listed_twice_is_an_error_even_with_different_spelling():
    sq = squad()
    sq["players"][-1] = player("p.1", "A")

    report = run_squad(sq)

    assert any("appears twice" in e for e in report.errors)


@pytest.mark.parametrize("status", ["injured", "suspended", "left_serie_a"])
def test_an_unavailable_player_is_flagged_as_a_dead_slot_but_the_squad_stays_valid(status):
    report = run_squad(squad(overrides={"D8": {"status": status}}))

    assert report.errors == []
    assert any(w.startswith("D8 (D, ALP): " + status) for w in report.warnings)


# Transfers

def test_credits_follow_each_sale_and_purchase_in_order():
    transfers = [swap("A1", "New A", "A", 6), swap("C1", "New C", "C", 13)]

    report, new_squad = run_transfers(squad(credits=2), transfers)

    # 2 + (10 - 6) = 6, then 6 + (10 - 13) = 3
    assert report.errors == []
    assert new_squad["credits"] == 3
    assert {"New A", "New C"} <= {p["name"] for p in new_squad["players"]}
    assert not {"A1", "C1"} & {p["name"] for p in new_squad["players"]}


def test_transfers_that_cost_more_than_the_credits_cannot_be_made_in_any_order():
    report, _ = run_transfers(squad(credits=1), [swap("A1", "Star", "A", 15)])

    assert "4 credits short: these transfers cannot be made in any order." in report.errors


@pytest.mark.parametrize("price, valid", [(12, True), (13, False)])
def test_credits_may_reach_zero_between_transfers_but_not_go_below(price, valid):
    # 2 + (10 - price) after the first transfer; the second one always brings credits back up
    transfers = [swap("A1", "Star", "A", price), swap("C1", "Cheap", "C", 5)]

    report, _ = run_transfers(squad(credits=2), transfers)

    assert (report.errors == []) is valid


def test_a_wrong_order_is_reported_when_the_total_is_affordable():
    transfers = [swap("A1", "Star", "A", 15), swap("C1", "Cheap", "C", 4)]

    report, new_squad = run_transfers(squad(credits=1), transfers)

    assert new_squad["credits"] == 2
    assert "Transfer 1: credits drop to -4 after this transfer." in report.errors
    assert not any("credits short" in e for e in report.errors)
    assert any("order is wrong" in line for line in report.info)


def test_a_transfer_must_stay_in_the_same_role():
    report, _ = run_transfers(squad(), [swap("A1", "Midfielder", "C", 10)])

    assert any(e.startswith("Transfer 1: A1 is A but Midfielder is C") for e in report.errors)


def test_the_transfer_limit_counts_transfers_already_made_in_the_window():
    report, _ = run_transfers(squad(), [swap("A1", "X", "A", 5), swap("A2", "Y", "A", 5)], used=2)

    assert "2 transfers proposed + 2 already made: the limit is 3 per window." in report.errors


def test_selling_a_player_not_in_the_squad_suggests_the_closest_name():
    report, _ = run_transfers(squad(), [swap("A11", "X", "A", 5)])

    assert any(e.startswith("Transfer 1: 'A11' is not in the squad. Did you mean:") and "A1" in e
               for e in report.errors)


def test_buying_a_player_already_in_the_squad_is_an_error():
    report, _ = run_transfers(squad(), [swap("A1", "A2", "A", 10)])

    assert "Transfer 1: A2 is already in the squad." in report.errors


# Lineup

def test_a_correct_343_with_captain_and_vice_is_valid():
    report = run_lineup(squad(), lineup_343())

    assert report.errors == []
    assert report.warnings == []


def test_a_formation_the_league_does_not_allow_is_an_error():
    lineup = lineup_343(formation="3-3-4", starters=["P1", "D1", "D2", "D3", "C1", "C2", "C3",
                                                     "A1", "A2", "A3", "A4"], bench=[])

    report = run_lineup(squad(), lineup)

    assert any(e.startswith("Formation 3-3-4 is not allowed") for e in report.errors)


def test_starters_must_match_the_formation_role_by_role():
    lineup = lineup_343(starters=["P1", "D1", "D2", "D3", "C1", "C2", "C3", "A4", "A1", "A2", "A3"])

    report = run_lineup(squad(), lineup)

    assert "A 3-4-3 needs 4 C starters, found 3." in report.errors
    assert "A 3-4-3 needs 3 A starters, found 4." in report.errors


@pytest.mark.parametrize("field, label", [("captain", "captain"), ("vice_captain", "vice captain")])
def test_captain_and_vice_must_be_starters(field, label):
    report = run_lineup(squad(), lineup_343(**{field: "C5"}))

    assert f"The {label} (C5) must be a starter." in report.errors


def test_captain_and_vice_cannot_be_the_same_player():
    report = run_lineup(squad(), lineup_343(vice_captain="C1"))

    assert "Captain and vice captain are the same player." in report.errors


def test_an_injured_starter_makes_the_lineup_invalid():
    report = run_lineup(squad(overrides={"A2": {"status": "injured"}}), lineup_343())

    assert "Starter A2 (A, ALP) is injured: no rating." in report.errors


def test_a_doubtful_starter_is_only_a_warning():
    report = run_lineup(squad(overrides={"A2": {"status": "doubtful"}}), lineup_343())

    assert report.errors == []
    assert any(w.startswith("Starter A2 (A, ALP) is doubtful") for w in report.warnings)


def test_a_role_without_a_usable_bench_player_is_warned_about():
    sq = squad(overrides={"A4": {"status": "injured"}, "A5": {"status": "left_serie_a"}})

    report = run_lineup(sq, lineup_343())

    assert report.errors == []
    assert "No usable A on the bench: if a A starter gets no rating, you play with 10." in report.warnings
    assert not any("No usable D" in w for w in report.warnings)
