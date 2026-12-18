# Can you beat Claude?

A page where anyone can make up to three transfers on a real listone squad and vote. Claude's transfers are
locked before voting opens and stay hidden until you vote. After the matchday, every entry (each voter,
Claude and the team's manager) is scored by the best lineup its squad could have fielded with the official
ratings, so nobody wins or loses on lineup luck.

The page is in Italian, for the people who play. Code and docs are in English, like the rest of the repository.

```
challenge/
  public/          the page: index.html, app.js, style.css, rules.js (shared with the API), data/
  api/             Vercel functions: state.js (GET /api/state), vote.js (POST /api/vote), _lib.js
  picks/           Claude's and the manager's transfers, served only after someone votes
  tools/           build_challenge.py, export_votes.py, score_challenge.py, dev_server.js
  tests/           node --test: the transfer rules and the API
```

## Rules the page and the API enforce

The same as `check.py`: at most three transfers, same role, nobody bought twice or already owned, and
credits that end at zero or above (the sales that free credits are made first, so the order of the picks
does not matter). One vote per person and matchday, a nickname used once per matchday, at most three
votes from one connection.

Voting closes when the league's market closes (15 minutes before the first kickoff). Right after voting, a
voter sees Claude's and the manager's transfers and everyone else's, on `/cambi`; nobody sees them before
voting. Once voting closes, everyone does.

## Pages

- `/` (Gioca): the squad by role, the transfer picker and the vote.
- `/cambi`: after voting, you against Claude and the manager, the most voted transfers and every other
  ballot (nickname and transfers, never the voter id).
- `/classifica`: the season leaderboard. Each scored matchday shares points by position: the last gets 1,
  each place higher 1 more, so the winner gets as many as there were entries (ties share the higher
  award). They add up over the season; Claude and the manager are always on it, from day one.

## Every matchday

1. **Before the market closes**, with Claude's final plan and the manager's real transfers in the journal:
   ```bash
   python challenge/tools/build_challenge.py --matchday 18 \
     --squad ../journal/MD18/squad.json --pool ../journal/MD18/pool.txt \
     --claude ../journal/MD18/transfers_claude.json --manager ../journal/MD18/transfers_manager.json \
     --voting-opens 2027-01-03T23:00:00+01:00 --voting-closes 2027-01-05T18:15:00+01:00 \
     --source "fantacalcio.it, quotazioni e probabili formazioni del 04/01/2027"
   ```
   The squad is the one **before** the matchday's transfers. Write each transfer's `why` in Italian: the page
   shows it. Commit through a pull request; Vercel publishes it when it is merged. The page shows a SHA-256
   fingerprint of Claude's picks and the time they were locked.
2. **After the official ratings**, export the votes (keep the file outside the repository) and score:
   ```bash
   KV_REST_API_URL=... KV_REST_API_TOKEN=... python challenge/tools/export_votes.py --matchday 18 --out ../journal/MD18/votes.json
   python challenge/tools/score_challenge.py --rules skill/fanta-listone/rules/example-listone.json \
     --ratings ../journal/MD18/ratings.json --votes ../journal/MD18/votes.json --write challenge/public/data/results.json
   ```
   `--write` adds the matchday to `results.json` and recomputes the leaderboard. Voters are listed by
   nickname under a hash of their voter id, so the same browser adds up across matchdays and the page can
   mark "tu".

## Run it locally

```bash
cd challenge
npm run dev     # http://localhost:3000, in-memory database, voting always open
npm test
```

## Deploy on Vercel (once)

1. Sign in to vercel.com with GitHub. **Add New → Project**, import this repository, set **Root Directory**
   to `challenge`, leave the framework on **Other**, and deploy.
2. In the project, **Storage → Upstash → Redis**, create a free database and connect it to the project.
   Vercel adds `KV_REST_API_URL` and `KV_REST_API_TOKEN` by itself.
3. Optional, in **Settings → Environment Variables**: `CHALLENGE_SALT` (any random text, salts the
   connection hashes) and, on Preview only, `CHALLENGE_ALWAYS_OPEN=1` to try voting outside the window.

Vercel builds only when `challenge/` changes. Every pull request that touches it gets its own preview link.
