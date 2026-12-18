# Contributing to fanta-listone

Thanks for helping. Reports of bad advice, new league rulebooks and pull requests are all welcome.

## How work flows

Every change goes through a pull request, including the maintainer's:

1. Branch from `main` (`fix/...`, `feat/...`, `rules/...`, `docs/...`).
2. Commit small, focused changes.
3. Open a pull request with the template filled in. CI must be green.
4. Merge with **squash**, then delete the branch.

Releases are tags on `main` (`v0.2.0`, ...). The release workflow builds `fanta-listone.zip` and attaches it to
the GitHub release, which is what claude.ai users download.

## Layout

```
skill/fanta-listone/      the skill, exactly as it ships in the zip
  SKILL.md                what Claude reads first: rules, flows, answer format
  references/             method.md (how to choose), sources.md (where to look, how to date a page)
  rules/                  one JSON rulebook per league
  scripts/                check.py (validates proposals), score.py (scores lineups with real ratings)
  examples/               fictional squad, transfers and lineup, in the formats the scripts read
tests/                    unit (in memory) and e2e (the scripts on the shipped examples)
tools/make_icon.py        draws docs/icon.png
```

## Rules for changes

- **Everything in the repository is in English.** The skill answers users in their own language.
- **Never use real players in examples or tests.** Real names go stale (transfers, injuries) and teach Claude
  wrong facts. Use the fictional players in `examples/` and `tests/helpers/`.
- **Never commit a real squad**, except the one published on purpose for the challenge in `challenge/` (players,
  prices and credits only: no team or league name). Squads are secret in listone leagues; keep journals and
  exported votes outside the repository.
- **Scripts use only the Python standard library**, so they run in claude.ai's sandbox without installs.
- **Code checks, Claude decides.** Scripts validate and score; they do not choose players.
- A bug fix comes with a test that failed before the fix.

## Running the checks

```bash
pip install pytest
python -m pytest
./build-zip.sh
```

To try the skill from a clone in Claude Code, link `skill/fanta-listone` into a project's `.claude/skills/`.
