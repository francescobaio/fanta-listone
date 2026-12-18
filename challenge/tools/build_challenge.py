#!/usr/bin/env python3
"""Build the data of a matchday's challenge from the manager's squad, the player pool and Claude's plan.

Usage:
  python challenge/tools/build_challenge.py --matchday 17 --squad squad.json --pool pool.txt \
      --claude transfers_claude.json [--manager transfers_manager.json] \
      --voting-opens 2026-12-21T09:00:00+01:00 --reveal-after 2027-01-02T12:15:00+01:00 \
      --voting-closes 2027-01-02T12:30:00+01:00 --source "fantacalcio.it quotazioni, 18/12"

Writes challenge/public/data/challenge.json (public: squad, pool, times, a hash of Claude's picks) and
challenge/picks/current.json (served only after someone votes). The pool file has one player per entry,
"name|role|club|price|...", separated by ";" or new lines; lines starting with "#" are comments.
Names in the squad follow the league platform; a squad player found in the pool takes the pool's name,
so ratings from the same source match later. Standard library only.
"""
import argparse
import hashlib
import json
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MAX_TRANSFERS = 3


def key(name):
    s = unicodedata.normalize("NFKD", name).encode("ascii", "ignore").decode()
    return "".join(ch for ch in s.lower() if ch.isalnum())


def read_pool(path):
    players = []
    for line in Path(path).read_text(encoding="utf-8").splitlines():
        if line.startswith("#"):
            continue
        for item in filter(None, (x.strip() for x in line.split(";"))):
            name, role, club, price, *_ = item.split("|")
            players.append({"name": name, "role": role, "club": club, "price": float(price)})
    return players


def same_player(squad_player, pool_player):
    """The league writes 'Milinkovic-Savic', the pool 'Milinkovic-Savic V.': same club and role, and one
    name is the other plus an initial."""
    if squad_player["role"] != pool_player["role"] or squad_player.get("club") != pool_player["club"]:
        return False
    a, b = key(squad_player["name"]), key(pool_player["name"])
    return a == b or b.startswith(a) and len(b) - len(a) <= 2 or a.startswith(b) and len(a) - len(b) <= 2


def number(x):
    return int(x) if float(x).is_integer() else float(x)


def build(squad, pool, claude, manager, matchday, voting_closes, voting_opens, source, now, reveal_after=None):
    players, owned, renamed = [], set(), {}
    for p in squad["players"]:
        match = next((q for q in pool if same_player(p, q)), None)
        entry = {"name": match["name"] if match else p["name"], "role": p["role"], "club": p.get("club", ""),
                 "price": number(p["price"])}
        if p.get("status") in ("injured", "suspended", "left_serie_a", "doubtful"):
            entry["status"] = p["status"]
        players.append(entry)
        renamed[key(p["name"])] = entry["name"]
        if match:
            owned.add(key(match["name"]))
    market = [dict(q, price=number(q["price"])) for q in pool if key(q["name"]) not in owned]
    market.sort(key=lambda q: ("PDCA".index(q["role"]), -q["price"], q["name"]))

    by_key = {key(p["name"]): p["name"] for p in market}

    def plan(transfers, label):
        if transfers is None:
            return None
        rows = []
        for t in transfers["transfers"]:
            out = renamed.get(key(t["out"]))
            incoming = by_key.get(key(t["in"]["name"]))
            if not out or not incoming:
                sys.exit(f"{label}: cannot find '{t['out']}' in the squad or '{t['in']['name']}' in the pool.")
            why = t.get("why") or t["in"].get("verified", {}).get("news", "")
            rows.append({"out": out, "in": incoming, "why": why})
        return {"transfers": rows}

    claude_plan = plan(claude, "Claude")
    claude_plan["published_at"] = now
    picks = {"matchday": matchday, "claude": claude_plan, "manager": plan(manager, "Manager")}
    commitment = hashlib.sha256(json.dumps(claude_plan, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
    data = {
        "matchday": matchday,
        "max_transfers": MAX_TRANSFERS,
        "voting_opens": voting_opens,
        "voting_closes": voting_closes,
        "reveal_after": reveal_after,
        "claude_picks_sha256": commitment,
        "claude_picks_published_at": now,
        "source": source,
        "squad": {"credits": number(squad["credits"]), "players": players},
        "pool": market,
    }
    return data, picks


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--matchday", type=int, required=True)
    ap.add_argument("--squad", required=True)
    ap.add_argument("--pool", required=True)
    ap.add_argument("--claude", required=True)
    ap.add_argument("--manager")
    ap.add_argument("--voting-closes", required=True, help="first kickoff, ISO 8601 with offset")
    ap.add_argument("--voting-opens", help="when voting opens, ISO 8601 with offset; omit to open at once")
    ap.add_argument("--reveal-after", help="market close, ISO 8601 with offset: Claude's and the manager's picks "
                    "stay hidden until then, even from voters; omit only once the market has closed")
    ap.add_argument("--source", required=True, help="where prices and the pool come from, with the date")
    ap.add_argument("--out", default=str(ROOT))
    args = ap.parse_args()

    load = lambda p: json.loads(Path(p).read_text(encoding="utf-8"))  # noqa: E731
    now = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    data, picks = build(load(args.squad), read_pool(args.pool), load(args.claude),
                        load(args.manager) if args.manager else None, args.matchday,
                        args.voting_closes, args.voting_opens, args.source, now, args.reveal_after)
    out = Path(args.out)
    (out / "public" / "data").mkdir(parents=True, exist_ok=True)
    (out / "picks").mkdir(parents=True, exist_ok=True)
    (out / "public" / "data" / "challenge.json").write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n")
    (out / "picks" / "current.json").write_text(json.dumps(picks, ensure_ascii=False, indent=1) + "\n")
    print(f"Matchday {args.matchday}: squad of {len(data['squad']['players'])}, pool of {len(data['pool'])}, "
          f"Claude's picks hash {data['claude_picks_sha256'][:12]}...")


if __name__ == "__main__":
    main()
