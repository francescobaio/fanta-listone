#!/usr/bin/env python3
"""Check that a squad, a set of transfers or a lineup follows the league rules.

It never chooses anything: it only says whether a proposal is valid, and why not.
Standard library only, so it runs anywhere (claude.ai, Claude Code, a terminal).

Usage:
  python check.py squad     --rules RULES.json --squad squad.json
  python check.py transfers --rules RULES.json --squad squad.json --transfers transfers.json [--save new_squad.json]
  python check.py lineup    --rules RULES.json --squad squad.json --lineup lineup.json

File formats: see examples/. Exits with code 1 when it finds errors.

When the rulebook requires verification, every incoming player and every starter needs a
verification card: current club, status, starting chance, whether he is one booking from a ban, and
at least N dated sources about the matchday of the proposal, the newest no older than the limit.
Without one the proposal is rejected: no player is recommended on memory. A proposal made before
that matchday's news is out can be marked "provisional": older news then gives warnings, not errors.
Roles use the Italian fantacalcio codes: P goalkeeper, D defender, C midfielder, A forward.
"""
import argparse
import copy
import difflib
import json
import sys
import unicodedata
from datetime import date

ROLES = ("P", "D", "C", "A")
UNAVAILABLE = {"injured", "suspended", "left_serie_a"}


def key(name):
    """Normalize a name so accents, dots, spaces and case do not matter."""
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return "".join(ch for ch in s.lower() if ch.isalnum())


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


class Report:
    def __init__(self):
        self.errors, self.warnings, self.info = [], [], []
        self.provisional = False

    def print(self):
        for line in self.info:
            print(line)
        for line in self.warnings:
            print(f"WARNING: {line}")
        for line in self.errors:
            print(f"ERROR: {line}")
        if self.errors:
            print(f"NOT VALID ({len(self.errors)} errors)")
        elif self.provisional:
            print("VALID (PROVISIONAL: check the cards again when this matchday's probable lineups are out)")
        else:
            print("VALID")
        return 0 if not self.errors else 1


def find(squad, name, report, context):
    k = key(name)
    for p in squad["players"]:
        if key(p["name"]) == k:
            return p
    close = difflib.get_close_matches(k, [key(p["name"]) for p in squad["players"]], n=3, cutoff=0.6)
    names = [p["name"] for p in squad["players"] if key(p["name"]) in close]
    hint = f" Did you mean: {', '.join(names)}?" if names else ""
    report.errors.append(f"{context}: '{name}' is not in the squad.{hint}")
    return None


def count_roles(players):
    counts = {r: 0 for r in ROLES}
    for p in players:
        counts[p["role"]] = counts.get(p["role"], 0) + 1
    return counts


def describe(p):
    return f"{p['name']} ({p['role']}, {p.get('club', '?')})"


def parse_day(value):
    return date.fromisoformat(str(value)[:10])


def read_context(rules, proposal, report):
    """The day the news was checked and the matchday the proposal is for; None if verification is off."""
    if not rules.get("verification", {}).get("required"):
        return None
    ctx = {"as_of": None, "matchday": None, "provisional": proposal.get("provisional") is True}
    report.provisional = ctx["provisional"]
    if not proposal.get("as_of"):
        report.errors.append("Missing 'as_of' (YYYY-MM-DD): the date the news was checked.")
    else:
        try:
            ctx["as_of"] = parse_day(proposal["as_of"])
        except ValueError:
            report.errors.append(f"'as_of' is not a date: {proposal['as_of']!r} (use YYYY-MM-DD).")
    matchday = proposal.get("matchday")
    if isinstance(matchday, int) and not isinstance(matchday, bool):
        ctx["matchday"] = matchday
    else:
        report.errors.append("Missing 'matchday': the Serie A matchday this proposal is for (a number).")
    return ctx


def check_card(rules, name, club, card, ctx, report, context):
    """Errors unless a player has fresh, sourced evidence, about this matchday, that he is available and will play."""
    v = rules.get("verification", {})
    if not v.get("required") or ctx is None:
        return
    if not card:
        report.errors.append(f"{context}: {name} has no verification card (club, status, starting, dated sources). "
                             "Check the news before recommending him.")
        return

    sources = card.get("sources", [])
    if len(sources) < v["min_sources"]:
        report.errors.append(f"{context}: {name} has {len(sources)} source(s), at least {v['min_sources']} required.")
    days = []
    for src in sources:
        try:
            days.append(parse_day(src.get("date", "")))
        except ValueError:
            report.errors.append(f"{context}: {name}: source '{src.get('site', '?')}' has no valid date (YYYY-MM-DD).")
    as_of, matchday = ctx["as_of"], ctx["matchday"]
    if matchday is not None:
        on_time, other = 0, []
        for src in sources:
            src_day = src.get("matchday")
            if not isinstance(src_day, int) or isinstance(src_day, bool):
                report.errors.append(f"{context}: {name}: source '{src.get('site', '?')}' does not say which "
                                     "matchday it is about (add \"matchday\").")
            elif src_day == matchday:
                on_time += 1
            else:
                other.append(f"{src.get('site', '?')} (matchday {src_day})")
        if on_time < v["min_sources"]:
            msg = (f"{context}: {name}: {on_time} source(s) about matchday {matchday}, at least "
                   f"{v['min_sources']} required" + (f"; about other matchdays: {', '.join(other)}" if other else ""))
            if ctx["provisional"]:
                report.warnings.append(msg + ".")
            else:
                report.errors.append(msg + ". If this matchday's news is not out yet, mark the proposal "
                                     "\"provisional\": true and check again later.")
    if as_of and days:
        newest = max(days)
        if newest > as_of:
            report.errors.append(f"{context}: {name}: a source is dated {newest}, after as_of {as_of}.")
        elif (as_of - newest).days > v["max_source_age_days"]:
            report.errors.append(f"{context}: {name}: the newest source is {(as_of - newest).days} days old "
                                 f"(max {v['max_source_age_days']}). Look for this matchday's news.")

    if card.get("club") and club and card["club"] != club:
        report.errors.append(f"{context}: {name}: the squad says {club} but the sources say {card['club']}. "
                             "Has he moved?")
    status = card.get("status")
    if status in UNAVAILABLE:
        report.errors.append(f"{context}: {name} is {status} according to the sources.")
    elif status == "doubtful":
        report.warnings.append(f"{context}: {name} is doubtful" + (f" ({card['news']})" if card.get("news") else "") + ".")
    elif status != "available":
        report.errors.append(f"{context}: {name}: status '{status}' is not one of available, doubtful, injured, "
                             "suspended, left_serie_a.")
    ban = card.get("one_booking_from_ban")
    if not isinstance(ban, bool):
        report.errors.append(f"{context}: {name}: say whether he is one booking from a ban (diffidato): "
                             "\"one_booking_from_ban\": true or false, from this matchday's list.")
    elif ban:
        after = f"matchday {matchday + 1}" if matchday is not None else "the next matchday"
        report.warnings.append(f"{context}: {name} is one booking from a ban (diffidato): a yellow card "
                               f"rules him out of {after}.")
    starting = card.get("starting")
    if starting == "doubtful":
        report.warnings.append(f"{context}: {name} may not start (starting: doubtful).")
    elif starting not in v["allowed_starting"]:
        report.errors.append(f"{context}: {name} is not expected to start (starting: {starting}); "
                             f"allowed: {', '.join(v['allowed_starting'])}.")


def check_squad(rules, squad, report):
    composition = rules["squad"]["composition"]
    players = squad["players"]
    for p in players:
        if p.get("role") not in ROLES:
            report.errors.append(f"{p.get('name')}: role '{p.get('role')}' is not valid (use P, D, C, A).")
    seen = set()
    for p in players:
        if key(p["name"]) in seen:
            report.errors.append(f"{p['name']} appears twice in the squad.")
        seen.add(key(p["name"]))
    counts = count_roles(players)
    for r in ROLES:
        if counts.get(r, 0) != composition[r]:
            report.errors.append(f"Role {r}: {counts.get(r, 0)} players, {composition[r]} required.")
    value = sum(p.get("price", 0) for p in players)
    credits = squad.get("credits", 0)
    report.info.append(f"Squad: {len(players)} players, {'-'.join(str(counts.get(r, 0)) for r in ROLES)}, "
                       f"value {value:g}, free credits {credits:g}, total wealth {value + credits:g}.")
    for p in players:
        status = p.get("status", "ok")
        if status in UNAVAILABLE:
            note = f" - {p['notes']}" if p.get("notes") else ""
            report.warnings.append(f"{describe(p)}: {status}{note}. This slot will probably give no rating.")


def check_transfers(rules, squad, plan, report):
    squad = copy.deepcopy(squad)
    limit = rules["market"]["transfers_per_window"]
    used = plan.get("transfers_used", squad.get("transfers_used", 0))
    transfers = plan["transfers"]
    if len(transfers) + used > limit:
        report.errors.append(f"{len(transfers)} transfers proposed + {used} already made: the limit is {limit} per window.")

    ctx = read_context(rules, plan, report)
    credits = squad.get("credits", 0)
    report.info.append(f"Starting credits: {credits:g}")
    sold = set()
    for i, t in enumerate(transfers, 1):
        out = find(squad, t["out"], report, f"Transfer {i}")
        new = t["in"]
        if key(new["name"]) in {key(p["name"]) for p in squad["players"]}:
            report.errors.append(f"Transfer {i}: {new['name']} is already in the squad.")
        if not out:
            continue
        if key(out["name"]) in sold:
            report.errors.append(f"Transfer {i}: {out['name']} was already sold in an earlier transfer.")
        if rules["market"].get("same_role", True) and out["role"] != new.get("role"):
            report.errors.append(f"Transfer {i}: {out['name']} is {out['role']} but {new['name']} is {new.get('role')}; "
                                 "a transfer must stay in the same role.")
        check_card(rules, new["name"], new.get("club"), new.get("verified"), ctx, report, f"Transfer {i}")
        if "price" not in new:
            report.errors.append(f"Transfer {i}: the current price of {new['name']} is missing.")
            continue
        gain, cost = out.get("price", 0), new["price"]
        credits += gain - cost
        report.info.append(f"Transfer {i}: out {describe(out)} +{gain:g} -> in {describe(new)} -{cost:g} "
                           f"= {gain - cost:+g} -> credits {credits:g}")
        if credits < 0:
            report.errors.append(f"Transfer {i}: credits drop to {credits:g} after this transfer.")
        sold.add(key(out["name"]))
        squad["players"] = [p for p in squad["players"] if p is not out] + [dict(new)]
    squad["credits"] = credits
    squad["transfers_used"] = used + len(transfers)

    if credits < 0:
        report.errors.append(f"{-credits:g} credits short: these transfers cannot be made in any order.")
    elif any("credits drop" in e for e in report.errors):
        report.info.append("There are enough credits but the order is wrong: make the transfers with a positive "
                           "balance first.")
    report.info.append(f"Final credits: {credits:g}")
    check_squad(rules, squad, report)
    return squad


def check_lineup(rules, squad, lineup, report):
    lineup_rules = rules["lineup"]
    formation = lineup["formation"]
    if formation not in lineup_rules["formations"]:
        report.errors.append(f"Formation {formation} is not allowed. Allowed: {', '.join(lineup_rules['formations'])}.")
    try:
        d, c, a = (int(x) for x in formation.split("-"))
        expected = {"P": 1, "D": d, "C": c, "A": a}
    except ValueError:
        report.errors.append(f"Formation '{formation}' cannot be read (expected something like 3-4-3).")
        return

    starters = [p for p in (find(squad, n, report, "Starters") for n in lineup["starters"]) if p]
    bench = [p for p in (find(squad, n, report, "Bench") for n in lineup.get("bench", [])) if p]

    if len(lineup["starters"]) != 11:
        report.errors.append(f"{len(lineup['starters'])} starters, 11 required.")
    counts = count_roles(starters)
    for r in ROLES:
        if counts.get(r, 0) != expected[r]:
            report.errors.append(f"A {formation} needs {expected[r]} {r} starters, found {counts.get(r, 0)}.")

    starter_keys = {key(p["name"]) for p in starters}
    if len(starter_keys) != len(starters):
        report.errors.append("A player appears twice among the starters.")
    for p in bench:
        if key(p["name"]) in starter_keys:
            report.errors.append(f"{p['name']} is both a starter and on the bench.")

    if rules["scoring"]["captain"]["enabled"]:
        for field in ("captain", "vice_captain"):
            name = lineup.get(field)
            if not name:
                report.warnings.append(f"No {field.replace('_', ' ')} chosen.")
            elif key(name) not in starter_keys:
                report.errors.append(f"The {field.replace('_', ' ')} ({name}) must be a starter.")
        if lineup.get("captain") and lineup.get("vice_captain") and key(lineup["captain"]) == key(lineup["vice_captain"]):
            report.errors.append("Captain and vice captain are the same player.")

    ctx = read_context(rules, lineup, report)
    cards = {key(n): c for n, c in lineup.get("verified", {}).items()}
    for p in starters:
        check_card(rules, p["name"], p.get("club"), cards.get(key(p["name"])), ctx, report, "Starter")

    for p in starters:
        status = p.get("status", "ok")
        if status in UNAVAILABLE:
            report.errors.append(f"Starter {describe(p)} is {status}: no rating.")
        elif status == "doubtful":
            note = f" ({p['notes']})" if p.get("notes") else ""
            report.warnings.append(f"Starter {describe(p)} is doubtful{note}.")

    cover = []
    for r in ROLES:
        usable = [p["name"] for p in bench if p["role"] == r and p.get("status", "ok") not in UNAVAILABLE]
        cover.append(f"{r}: {', '.join(usable) if usable else '-'}")
        if not usable:
            report.warnings.append(f"No usable {r} on the bench: if a {r} starter gets no rating, you play with 10.")
    report.info.append(f"Lineup {formation}: " + "; ".join(
        f"{r} " + ", ".join(p["name"] for p in starters if p["role"] == r) for r in ROLES))
    report.info.append(f"Captain {lineup.get('captain', '-')}, vice captain {lineup.get('vice_captain', '-')}")
    report.info.append("Bench in order, by role: " + " | ".join(cover))
    left_out = [p["name"] for p in squad["players"] if key(p["name"]) not in starter_keys | {key(b["name"]) for b in bench}]
    if left_out:
        report.info.append(f"Neither starting nor on the bench: {', '.join(left_out)}")


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("what", choices=["squad", "transfers", "lineup"])
    parser.add_argument("--rules", required=True)
    parser.add_argument("--squad", required=True)
    parser.add_argument("--transfers")
    parser.add_argument("--lineup")
    parser.add_argument("--save", help="with 'transfers': write the squad after the transfers to this file")
    args = parser.parse_args()

    rules, squad, report = load(args.rules), load(args.squad), Report()
    if args.what == "squad":
        check_squad(rules, squad, report)
    elif args.what == "transfers":
        if not args.transfers:
            parser.error("--transfers is required")
        new_squad = check_transfers(rules, squad, load(args.transfers), report)
        if args.save and not report.errors:
            with open(args.save, "w", encoding="utf-8") as f:
                json.dump(new_squad, f, ensure_ascii=False, indent=2)
            report.info.append(f"Updated squad saved to {args.save}")
    else:
        if not args.lineup:
            parser.error("--lineup is required")
        check_lineup(rules, squad, load(args.lineup), report)
    sys.exit(report.print())


if __name__ == "__main__":
    main()
