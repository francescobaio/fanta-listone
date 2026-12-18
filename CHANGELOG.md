# Changelog

## Unreleased

- The README presents the Can you beat Claude? challenge, with a screenshot and the live link.
- The repository is a Claude Code plugin marketplace: `/plugin install fanta-listone --marketplace francescobaio/fanta-listone`.
- A 25-second tutorial GIF in Get started: from download to answer (`tools/make_tutorial.py`, English or Italian).

- The README opens again with the Friday-afternoon deadline story.
- **Can you beat Claude?** (`challenge/`): pages, in Italian, where anyone makes up to three transfers on a
  real squad and votes until the league's market closes. Right after voting, `/cambi` shows Claude's, the
  manager's and everyone else's transfers. After the matchday every entry is scored by the best lineup its
  squad could field, and `/classifica` adds up points by position over the season. Runs on Vercel with an
  Upstash Redis database.
- Verification cards name the matchday of every source: fresh pages about last matchday no longer count.
  Plans made before a matchday's news is out can be marked `provisional` and are reported as such.
- Every card says whether the player is one booking from a ban (diffidato); `check.py` warns about them.
- Every player to buy or to start needs a verification card (club, status, starting chance, two dated
  sources from this matchday); `check.py` refuses proposals without one.
- First version of the skill: method for transfers and lineups, source dating rules, example rulebook checked
  against a real league's options page.
- `check.py` validates squads, transfers and lineups; `score.py` scores lineups with real ratings and finds the
  best lineup in hindsight.
- Tests, CI, release workflow, README with banner and icon (both drawn by scripts in `tools/`).
