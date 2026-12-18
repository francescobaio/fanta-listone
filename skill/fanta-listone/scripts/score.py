#!/usr/bin/env python3
"""Score one or more lineups with the real ratings of a matchday.

Used after a matchday to judge the advice: compare the suggested lineup, the lineup the
manager actually fielded and the best possible lineup in hindsight.

Applies the league rules: same-role substitutions in bench order (up to the limit),
captain bonus based on the rating with fallback to the vice captain, fair play, goal thresholds.

Usage:
  python score.py --rules RULES.json --squad squad.json --ratings ratings.json \
      --lineup claude=lineup_claude.json --lineup manager=lineup_manager.json --best

ratings.json: {"matchday": 16, "ratings": {"Player A": {"rating": 7, "fanta_score": 10, "yellow": false, "red": false},
                                          "Player B": null}}
null or missing = no rating. "fanta_score" is the platform's score (rating + league bonuses/maluses).
"""
import argparse
import itertools
import json
import unicodedata

ROLES = ("P", "D", "C", "A")


def key(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return "".join(ch for ch in s.lower() if ch.isalnum())


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def captain_bonus(rules, rating):
    for row in rules["scoring"]["captain"]["table"]:
        if rating <= row["max_rating"]:
            return row["bonus"]
    return 0.0


def goals(rules, points):
    threshold, step = rules["scoring"]["first_goal_threshold"], rules["scoring"]["threshold_step"]
    return 0 if points < threshold else 1 + int((points - threshold) // step)


class Ratings:
    def __init__(self, data):
        self.by_key = {key(k): v for k, v in data["ratings"].items()}

    def of(self, name):
        r = self.by_key.get(key(name))
        return r if r and r.get("rating") is not None else None


def score(rules, squad, lineup, ratings):
    role = {key(p["name"]): p["role"] for p in squad["players"]}
    max_subs = rules["lineup"]["max_substitutions"]
    on_pitch, used, subs, log = [], set(), 0, []

    for name in lineup["starters"]:
        r = ratings.of(name)
        if r:
            on_pitch.append((name, r))
            continue
        sub = None
        if subs < max_subs:
            for b in lineup.get("bench", []):
                if key(b) in used or role.get(key(b)) != role.get(key(name)):
                    continue
                rb = ratings.of(b)
                if rb:
                    sub = (b, rb)
                    break
        if sub:
            used.add(key(sub[0]))
            subs += 1
            on_pitch.append(sub)
            log.append(f"  {name} no rating -> {sub[0]} comes in ({sub[1]['fanta_score']:g})")
        else:
            log.append(f"  {name} no rating -> no substitute available")

    total_scores = sum(r["fanta_score"] for _, r in on_pitch)

    bonus, captain = 0.0, None
    pitch = {key(n): r for n, r in on_pitch}
    starters = {key(n) for n in lineup["starters"]}
    for c in (lineup.get("captain"), lineup.get("vice_captain")):
        if c and key(c) in pitch and key(c) in starters:
            captain, bonus = c, captain_bonus(rules, pitch[key(c)]["rating"])
            break

    fair_play = 0.0
    fp = rules["scoring"].get("fair_play", {})
    if fp.get("enabled") and len(on_pitch) == 11 and not any(r.get("yellow") or r.get("red") for _, r in on_pitch):
        fair_play = fp["bonus"]

    total = total_scores + bonus + fair_play
    return {"total": total, "goals": goals(rules, total), "fanta_scores": total_scores, "captain": captain,
            "captain_bonus": bonus, "fair_play": fair_play, "on_pitch": len(on_pitch), "substitutions": subs,
            "log": log}


def best_in_hindsight(rules, squad, ratings):
    """For each allowed formation take the best fanta scores per role, and the captain with the
    highest bonus among the starters. Fair play is computed, not optimized."""
    by_role = {r: sorted(((p["name"], ratings.of(p["name"])) for p in squad["players"]
                          if p["role"] == r and ratings.of(p["name"])),
                         key=lambda x: -x[1]["fanta_score"]) for r in ROLES}
    best = None
    for formation in rules["lineup"]["formations"]:
        d, c, a = (int(x) for x in formation.split("-"))
        needed = {"P": 1, "D": d, "C": c, "A": a}
        chosen = list(itertools.chain.from_iterable(by_role[r][:needed[r]] for r in ROLES))
        if not chosen:
            continue
        captain = max(chosen, key=lambda x: captain_bonus(rules, x[1]["rating"]))[0]
        lineup = {"formation": formation, "starters": [n for n, _ in chosen], "bench": [], "captain": captain}
        result = score(rules, squad, lineup, ratings)
        if best is None or result["total"] > best[1]["total"]:
            best = (lineup, result)
    return best


def show(label, result, lineup):
    print(f"{label} ({lineup['formation']}): {result['total']:g} points = {result['goals']} goals  "
          f"[fanta scores {result['fanta_scores']:g}, captain {result['captain'] or '-'} {result['captain_bonus']:+g}, "
          f"fair play {result['fair_play']:+g}, on pitch {result['on_pitch']}/11, substitutions {result['substitutions']}]")
    for line in result["log"]:
        print(line)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--rules", required=True)
    parser.add_argument("--squad", required=True)
    parser.add_argument("--ratings", required=True)
    parser.add_argument("--lineup", action="append", default=[], help="label=file.json, repeatable")
    parser.add_argument("--best", action="store_true", help="also show the best possible lineup in hindsight")
    args = parser.parse_args()

    rules, squad, ratings = load(args.rules), load(args.squad), Ratings(load(args.ratings))
    results = {}
    for item in args.lineup:
        label, _, path = item.partition("=")
        lineup = load(path)
        results[label] = score(rules, squad, lineup, ratings)
        show(label, results[label], lineup)
    if args.best:
        found = best_in_hindsight(rules, squad, ratings)
        if found:
            lineup, result = found
            show("best in hindsight", result, lineup)
            print("  starters: " + ", ".join(lineup["starters"]))
            for label, r in results.items():
                print(f"  {label}: {r['total'] - result['total']:+g} points vs best")


if __name__ == "__main__":
    main()
