#!/usr/bin/env python3
"""Export the votes of a matchday from the challenge database, for score_challenge.py.

Usage:
  KV_REST_API_URL=... KV_REST_API_TOKEN=... python challenge/tools/export_votes.py --matchday 17 --out votes.json

Copy the two values from the Vercel project (Storage -> the Upstash database -> .env.local).
Keep the export outside the repository: it holds the voter ids. The leaderboard publishes nicknames,
points and a hash of each id.
"""
import argparse
import json
import os
import sys
import urllib.request


def fetch(url, token, command):
    request = urllib.request.Request(f"{url}/pipeline", data=json.dumps([command]).encode(), method="POST",
                                     headers={"Authorization": f"Bearer {token}", "Content-Type": "application/json"})
    with urllib.request.urlopen(request, timeout=30) as response:
        result = json.load(response)[0]
    if "error" in result:
        sys.exit(f"Database error: {result['error']}")
    return result["result"]


def parse(flat):
    """HGETALL's flat [voter, entry, ...] list as entries carrying their voter id."""
    return [dict(json.loads(flat[i + 1]), voter=flat[i]) for i in range(0, len(flat), 2)]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--matchday", type=int, required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    url = os.environ.get("KV_REST_API_URL") or os.environ.get("UPSTASH_REDIS_REST_URL")
    token = os.environ.get("KV_REST_API_TOKEN") or os.environ.get("UPSTASH_REDIS_REST_TOKEN")
    if not url or not token:
        sys.exit("Set KV_REST_API_URL and KV_REST_API_TOKEN (from the Vercel project's Upstash database).")
    votes = parse(fetch(url, token, ["HGETALL", f"challenge:md{args.matchday}:votes"]))
    with open(args.out, "w", encoding="utf-8") as f:
        json.dump(votes, f, ensure_ascii=False, indent=1)
    print(f"{len(votes)} votes written to {args.out}")


if __name__ == "__main__":
    main()
