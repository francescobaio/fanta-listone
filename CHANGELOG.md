# Changelog

## Unreleased

- **Can you beat Claude?** (`challenge/`): a page, in Italian, where anyone makes up to three transfers on a
  real squad and votes; Claude's transfers stay hidden until then. After the matchday every entry is scored
  by the best lineup its squad could field. Runs on Vercel with an Upstash Redis database.
- Every player to buy or to start needs a verification card (club, status, starting chance, two dated
  sources from this matchday); `check.py` refuses proposals without one.
- First version of the skill: method for transfers and lineups, source dating rules, example rulebook checked
  against a real league's options page.
- `check.py` validates squads, transfers and lineups; `score.py` scores lineups with real ratings and finds the
  best lineup in hindsight.
- Tests, CI, release workflow, README and icon.
