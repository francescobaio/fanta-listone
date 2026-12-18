"""The scripts as Claude runs them: command line, the example files shipped in the skill, exit codes."""
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2] / "skill" / "fanta-listone"
RULES = SKILL / "rules" / "example-listone.json"
SQUAD = SKILL / "examples" / "squad.json"


def run(*args):
    return subprocess.run([sys.executable, *map(str, args)], capture_output=True, text=True, cwd=SKILL)


@pytest.mark.parametrize("what, extra", [
    ("squad", []),
    ("transfers", ["--transfers", SKILL / "examples" / "transfers.json"]),
    ("lineup", ["--lineup", SKILL / "examples" / "lineup.json"]),
])
def test_the_shipped_examples_pass_the_checker(what, extra):
    result = run(SKILL / "scripts" / "check.py", what, "--rules", RULES, "--squad", SQUAD, *extra)

    assert result.returncode == 0, result.stdout + result.stderr
    assert result.stdout.strip().endswith("VALID")


def test_an_invalid_proposal_exits_with_code_1(tmp_path):
    bad = tmp_path / "transfers.json"
    bad.write_text('{"transfers": [{"out": "Fwd Victor", "in": {"name": "Star", "role": "A", "price": 99}}]}')

    result = run(SKILL / "scripts" / "check.py", "transfers", "--rules", RULES, "--squad", SQUAD,
                 "--transfers", bad)

    assert result.returncode == 1
    assert "credits short" in result.stdout


def test_save_writes_the_squad_after_the_transfers(tmp_path):
    out = tmp_path / "after.json"

    result = run(SKILL / "scripts" / "check.py", "transfers", "--rules", RULES, "--squad", SQUAD,
                 "--transfers", SKILL / "examples" / "transfers.json", "--save", out)

    assert result.returncode == 0
    assert '"Fwd Zulu"' in out.read_text()


def test_score_compares_a_lineup_with_the_best_in_hindsight(tmp_path):
    ratings = tmp_path / "ratings.json"
    ratings.write_text('{"ratings": {"Gk Alpha": {"rating": 6, "fanta_score": 5}, '
                       '"Mid Lima": {"rating": 7.5, "fanta_score": 10.5}}}')

    result = run(SKILL / "scripts" / "score.py", "--rules", RULES, "--squad", SQUAD, "--ratings", ratings,
                 "--lineup", f"claude={SKILL / 'examples' / 'lineup.json'}", "--best")

    assert result.returncode == 0, result.stderr
    assert result.stdout.startswith("claude (3-4-3): 17 points = 0 goals")
    assert "best in hindsight" in result.stdout
