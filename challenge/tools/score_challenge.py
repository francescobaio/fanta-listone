#!/usr/bin/env python3
"""Score a matchday of the challenge: Claude, the manager and every voter, with the official ratings.

Each entry is the squad after its transfers. Its score is the best lineup that squad could have
fielded with the real ratings (score.py's best in hindsight), so nobody is judged on lineup luck.

Usage:
  python challenge/tools/score_challenge.py --rules skill/fanta-listone/rules/example-listone.json \
      --ratings ratings.json --votes votes.json [--write challenge/public/data/results.json]

votes.json is the list export_votes.py writes. Without --write it only prints the ranking.
"""
import argparse
import json
import statistics
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parent / "skill" / "fanta-listone" / "scripts"))

import score as scoring  # noqa: E402

TOP = 5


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
    voters = [{"who": v["nick"], "points": points(rules, challenge, v["transfers"], ratings), "kind": "voter"}
              for v in votes]
    claude = {"who": "Claude", "points": points(rules, challenge, picks["claude"]["transfers"], ratings), "kind": "claude"}
    entries = voters + [claude]
    if picks.get("manager"):
        entries.append({"who": "Manager", "points": points(rules, challenge, picks["manager"]["transfers"], ratings),
                        "kind": "manager"})
    ranked = rank(entries)
    shown = [e for e in ranked if e["kind"] == "voter"][:TOP]
    shown += [e for e in ranked if e["kind"] != "voter"]
    voter_points = [e["points"] for e in voters]
    return {
        "matchday": challenge["matchday"],
        "votes": len(voters),
        "claude_rank": claude["rank"],
        "voters_ahead_of_claude": sum(1 for e in voters if e["points"] > claude["points"]),
        "voters_median": statistics.median(voter_points) if voter_points else None,
        "no_transfers": points(rules, challenge, [], ratings),
        "ranking": [{"rank": e["rank"], "who": e["who"], "points": e["points"]}
                    for e in sorted(shown, key=lambda e: (e["rank"], e["who"].lower()))],
    }


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--rules", required=True)
    ap.add_argument("--ratings", required=True)
    ap.add_argument("--votes", required=True)
    ap.add_argument("--challenge", default=str(ROOT / "public" / "data" / "challenge.json"))
    ap.add_argument("--picks", default=str(ROOT / "picks" / "current.json"))
    ap.add_argument("--write", help="add or replace this matchday in a results.json")
    args = ap.parse_args()

    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
    result = score_matchday(load(args.rules), load(args.challenge), load(args.picks), load(args.votes),
                            scoring.Ratings(load(args.ratings)))
    print(f"Matchday {result['matchday']}: {result['votes']} votes, Claude ranks {result['claude_rank']}, "
          f"{result['voters_ahead_of_claude']} voters ahead, voters' median {result['voters_median']}, "
          f"no transfers {result['no_transfers']}")
    for row in result["ranking"]:
        print(f"{row['rank']:>4}. {row['who']:<20} {row['points']:g}")
    if args.write:
        path = Path(args.write)
        results = load(path) if path.exists() else {"matchdays": []}
        results["matchdays"] = [m for m in results["matchdays"] if m["matchday"] != result["matchday"]] + [result]
        results["matchdays"].sort(key=lambda m: m["matchday"])
        path.write_text(json.dumps(results, ensure_ascii=False, indent=1) + "\n")
        print(f"Written to {path}")


if __name__ == "__main__":
    main()
