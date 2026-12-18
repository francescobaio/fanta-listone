# Changelog

## Unreleased

- Every player to buy or to start needs a verification card (club, status, starting chance, two dated
  sources from this matchday); `check.py` refuses proposals without one.
- First version of the skill: method for transfers and lineups, source dating rules, example rulebook checked
  against a real league's options page.
- `check.py` validates squads, transfers and lineups; `score.py` scores lineups with real ratings and finds the
  best lineup in hindsight.
- Tests, CI, release workflow, README with banner and icon (both drawn by scripts in `tools/`).
