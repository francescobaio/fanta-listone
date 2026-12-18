"""Example objects for the tests: fictional players, built so each test only states what matters."""
import json
from pathlib import Path

RULES_PATH = Path(__file__).resolve().parents[2] / "skill" / "fanta-listone" / "rules" / "example-listone.json"
COMPOSITION = {"P": 3, "D": 8, "C": 8, "A": 6}
AS_OF = "2026-12-18"
MATCHDAY = 17


def rules():
    return json.loads(RULES_PATH.read_text(encoding="utf-8"))


def player(name, role, price=10, club="ALP", **extra):
    return {"name": name, "role": role, "club": club, "price": price, **extra}


def squad(credits=0, transfers_used=0, overrides=None):
    """A valid 3-8-8-6 squad named P1..P3, D1..D8, C1..C8, A1..A6, every player priced 10.
    `overrides` maps a name to extra fields (status, price, ...)."""
    overrides = overrides or {}
    players = []
    for role, count in COMPOSITION.items():
        for i in range(1, count + 1):
            name = f"{role}{i}"
            players.append(player(name, role, **overrides.get(name, {})))
    return {"credits": credits, "transfers_used": transfers_used, "players": players}


def card(club="ALP", status="available", starting="sure", dates=("2026-12-18", "2026-12-17"),
         matchdays=None, one_booking_from_ban=False, **extra):
    """A verification card that passes: fresh sources about MATCHDAY, available, sure starter, no ban risk."""
    matchdays = matchdays or (MATCHDAY,) * len(dates)
    return {"club": club, "status": status, "starting": starting, "one_booking_from_ban": one_booking_from_ban,
            "sources": [{"site": f"source{i}", "date": d, "matchday": m}
                        for i, (d, m) in enumerate(zip(dates, matchdays), 1)], **extra}


def lineup_343(**changes):
    """A valid 3-4-3 from squad(): first players of each role start, the next two sit on the bench.
    Every starter has a passing verification card."""
    base = {
        "as_of": AS_OF,
        "matchday": MATCHDAY,
        "formation": "3-4-3",
        "starters": ["P1", "D1", "D2", "D3", "C1", "C2", "C3", "C4", "A1", "A2", "A3"],
        "bench": ["P2", "D4", "D5", "C5", "C6", "A4", "A5"],
        "captain": "C1",
        "vice_captain": "A1",
    }
    base["verified"] = {name: card() for name in base["starters"]}
    base.update(changes)
    return base


def rating(value, fanta=None, yellow=False, red=False):
    return {"rating": value, "fanta_score": value if fanta is None else fanta, "yellow": yellow, "red": red}
