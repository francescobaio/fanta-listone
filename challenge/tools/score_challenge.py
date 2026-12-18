#!/usr/bin/env python3
"""Score a matchday of the challenge and update the season leaderboard.

Each entry (Claude, the manager, every voter) is the squad after its transfers. Its score is the best
lineup that squad could have fielded with the real ratings (score.py's best in hindsight), so nobody is
judged on lineup luck. The matchday ranking then shares leaderboard points by position: the last
gets 1, each place higher 1 more, so the winner gets as many as there were entries (ties share the
higher award). The season leaderboard adds them up. Voters appear under their nickname and a hash of their voter id, never the id.

Usage:
  python challenge/tools/score_challenge.py --rules skill/fanta-listone/rules/example-listone.json \
      --ratings ratings.json --votes votes.json [--write challenge/public/data/results.json]

votes.json is the list export_votes.py writes. Without --write it only prints the ranking.
"""
import argparse
import hashlib
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "skill" / "fanta-listone" / "scripts"))

import score as scoring  # noqa: E402

CLAUDE, MANAGER = "claude", "manager"
NAMES = {CLAUDE: "Claude", MANAGER: "Manager"}


def voter_hash(voter):
    """Public id of a voter: the page recomputes it from the id in localStorage to find "you"."""
    return "v" + hashlib.sha256(voter.encode()).hexdigest()[:16]


def award(rank, entries):
    """Points for a place among entries: 1 for the last, 1 more for each place higher."""
    return entries - rank + 1


def squad_after(challenge, transfers):
    """The squad an entry ends with; transfers were validated when the vote was cast."""
    out = {scoring.key(t["out"]) for t in transfers}
    pool = {scoring.key(p["name"]): p for p in challenge["pool"]}
    players = [p for p in challenge["squad"]["players"] if scoring.key(p["name"]) not in out]
    players += [pool[scoring.key(t["in"])] for t in transfers]
    return {"players": players}


def points(rules, challenge, transfers, ratings):
    best = scoring.best_in_hindsight(rules, squad_after(challenge, transfers), ratings)
    return best[1]["total"] if best else 0


def rank(entries):
    """Standard competition ranking: equal points share a rank, the next rank skips."""
    ordered = sorted(entries, key=lambda e: (-e["points"], e["who"].lower()))
    for i, e in enumerate(ordered):
        e["rank"] = ordered[i - 1]["rank"] if i and e["points"] == ordered[i - 1]["points"] else i + 1
    return ordered


def score_matchday(rules, challenge, picks, votes, ratings):
    voters = [{"id": voter_hash(v["voter"]), "who": v["nick"], "points": points(rules, challenge, v["transfers"], ratings)}
              for v in votes]
    claude = {"id": CLAUDE, "who": NAMES[CLAUDE], "points": points(rules, challenge, picks["claude"]["transfers"], ratings)}
    entries = voters + [claude]
    if picks.get("manager"):
        entries.append({"id": MANAGER, "who": NAMES[MANAGER],
                        "points": points(rules, challenge, picks["manager"]["transfers"], ratings)})
    ranked = rank(entries)
    voter_points = [e["points"] for e in voters]
    return {
        "matchday": challenge["matchday"],
        "votes": len(voters),
        "claude_rank": claude["rank"],
        "voters_ahead_of_claude": sum(1 for e in voters if e["points"] > claude["points"]),
        "voters_behind_claude": sum(1 for e in voters if e["points"] < claude["points"]),
        "voters_median": statistics.median(voter_points) if voter_points else None,
        "no_transfers": points(rules, challenge, [], ratings),
        "ranking": [{"rank": e["rank"], "id": e["id"], "who": e["who"], "points": e["points"],
                     "award": award(e["rank"], len(ranked))} for e in ranked],
    }


def standings(matchdays):
    """Season leaderboard: awards summed per id, under the latest nickname. Claude and the manager are
    always listed, so the board exists before the first matchday is scored."""
    table = {i: {"id": i, "who": NAMES[i], "points": 0, "played": 0, "wins": 0} for i in (CLAUDE, MANAGER)}
    for md in sorted(matchdays, key=lambda m: m["matchday"]):
        for row in md["ranking"]:
            entry = table.setdefault(row["id"], {"id": row["id"], "points": 0, "played": 0, "wins": 0})
            entry["who"] = row["who"]
            entry["points"] += row["award"]
            entry["played"] += 1
            entry["wins"] += row["rank"] == 1
    ordered = sorted(table.values(), key=lambda e: (-e["points"], -e["wins"], e["who"].lower()))
    for i, e in enumerate(ordered):
        tied = i and (e["points"], e["wins"]) == (ordered[i - 1]["points"], ordered[i - 1]["wins"])
        e["rank"] = ordered[i - 1]["rank"] if tied else i + 1
    return ordered


def leaderboard(matchdays):
    return {"matchdays": matchdays, "standings": standings(matchdays)}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rules", required=True)
    ap.add_argument("--ratings", required=True)
    ap.add_argument("--votes", required=True)
    ap.add_argument("--challenge", default=str(ROOT / "public" / "data" / "challenge.json"))
    ap.add_argument("--picks", default=str(ROOT / "picks" / "current.json"))
    ap.add_argument("--write", help="add or replace this matchday in a results.json and update the leaderboard")
    args = ap.parse_args()

    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
    result = score_matchday(load(args.rules), load(args.challenge), load(args.picks), load(args.votes),
                            scoring.Ratings(load(args.ratings)))
    print(f"Matchday {result['matchday']}: {result['votes']} votes, Claude ranks {result['claude_rank']}, "
          f"{result['voters_ahead_of_claude']} voters ahead, voters' median {result['voters_median']}, "
          f"no transfers {result['no_transfers']}")
    for row in result["ranking"]:
        print(f"{row['rank']:>4}. {row['who']:<20} {row['points']:>6g}  +{row['award']}")
    if args.write:
        path = Path(args.write)
        old = load(path)["matchdays"] if path.exists() else []
        matchdays = sorted([m for m in old if m["matchday"] != result["matchday"]] + [result], key=lambda m: m["matchday"])
        path.write_text(json.dumps(leaderboard(matchdays), ensure_ascii=False, indent=1) + "\n")
        print(f"Written to {path}")


if __name__ == "__main__":
    main()
