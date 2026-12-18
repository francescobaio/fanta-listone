<p align="center">
  <img src="docs/icon.png" alt="" width="112">
</p>

<h1 align="center">fanta-listone</h1>

<p align="center"><b>Your fantacalcio assistant coach, powered by Claude.</b><br>
Fresh news, checked numbers and a written method for every transfer window and every lineup.</p>

<p align="center">
  <a href="#install">Install</a> ·
  <a href="#use">Use</a> ·
  <a href="#how-it-works">How it works</a> ·
  <a href="#is-it-any-good">Is it any good?</a> ·
  <a href="CONTRIBUTING.md">Contribute</a>
</p>

<p align="center">
  <a href="https://github.com/francescobaio/fanta-listone/actions/workflows/ci.yml"><img src="https://github.com/francescobaio/fanta-listone/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="https://claude.ai"><img src="https://img.shields.io/badge/Claude-skill-d97757" alt="Claude skill"></a>
  <img src="https://img.shields.io/badge/Serie%20A-2026%2F27-1248d6" alt="Serie A 2026/27">
  <img src="https://img.shields.io/badge/python-3.10%2B-1248d6" alt="Python 3.10+">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="License: MIT"></a>
</p>

It is Friday afternoon. The market closes at 18:15, the first match kicks off at 18:30, and you have three
transfers. A player you own got injured on Wednesday, another one might be benched, and you are not sure who
takes the penalties at the club you want to buy from. You open six tabs of probable lineups, two of which turn
out to be from last season.

Asking a chatbot does not fix it. It answers from memory: it suggests players who left Serie A a year ago,
forgets your budget, and builds a lineup with four midfielders in a 3-5-2.

**fanta-listone teaches Claude to do it properly.** It reads this week's news and checks the date of every
source. It weighs the next five fixtures, treats your credits as a resource, and only fields players who will
actually start. Before you see a proposal, a script checks it against your league's rules. You get three
transfer plans, a lineup with bench order and captain, and a list of what it could not verify.

Built for **listone** leagues: no auction, every manager can own the same players, prices follow the official
quotation, and every matchday allows a few transfers. Many large leagues on Leghe Fantacalcio play this way.

## How it works

```mermaid
sequenceDiagram
    participant You
    participant Claude
    participant W as The web
    participant C as check.py
    You->>Claude: screenshot of your squad + "consigliami i cambi"
    Claude->>W: injuries, suspensions, probable lineups, fixtures, form
    W-->>Claude: pages, each checked for season and date
    Note over Claude: weighs the next 5 matchdays, credits and starters
    Claude->>C: plan A, plan B, plan C
    C-->>Claude: plan B is 4 credits short
    Claude->>C: fixed plan B
    C-->>Claude: all valid
    Claude->>You: 3 plans, lineup, captain, sources, what is unverified
```

Claude does the reasoning, like an experienced manager would. Code only does what code is good at: the sums
and the rules. There is no black-box model and no optimizer: every suggestion comes with the numbers and the
sources behind it, so you can disagree.

## What an answer looks like

```
MATCHDAY 17 · market closes Fri 18:15 · lineup due Fri 18:29
Sources: fantacalcio.it probabili (Fri 11:40), Gazzetta probabili (Fri 09:15), Giudice Sportivo (Tue)

PLAN A (recommended) - credits: 7 -> 3
1. Out Fwd Victor (FAR, 8) -> In Fwd Zulu (BOR, 12)  [-4]
   Verified: BOR, available, sure starter (fantacalcio.it 18/12, Gazzetta 17/12), minutes 90, 90, 84
   Why: Victor out for 3 weeks; Zulu takes the penalties, fantamedia 7.9 vs 6.1,
   next: ELM (H), CAS (A), DUN (H)
2. ...
Checked: squad 3-8-8-6, final credits 3

PLAN B - Star player now instead of Zulu: -11 credits, nothing left for next week
PLAN C - Keep 15 credits for next week's window, only two transfers

LINEUP 3-4-3
P Gk Alpha  D Def Delta, Def Echo, Def Foxtrot  C ...  A ...
Bench: P Gk Bravo | D Def Golf, Def Hotel | C Mid Papa | A Fwd Yankee
Captain Mid Lima (steady 6.5-7 ratings, home vs 18th) · Vice Fwd Tango
Risks: Def Echo one booking from a ban (costs the fair play bonus)
Not verified: Mid Oscar's fitness, the last update is from Wednesday
```

<sub>Fictional players and clubs. Real answers come in your language, with links to every source.</sub>

## Features

- **Never recommends a player it has not checked.** Every player to buy or to field needs a verification
  card: current club, available or not, sure starter or not, minutes in the last three games, and two dated
  sources from this matchday. No card, no recommendation: the script refuses the plan.
- **News from this week, not from memory.** Claude searches probable lineups, injuries, suspensions and form
  every time. It discards pages from past seasons and cross-checks two sources for every probable lineup.
- **Never breaks your rules.** Budget, 3-8-8-6, transfers per window, allowed formations, captain and vice:
  `check.py` rejects any plan that does not fit, and Claude fixes it before answering.
- **Thinks in transfer windows, not in single games.** It looks five matchdays ahead with the next one
  weighing most, buys players whose price should rise and sells before it drops.
- **Plays the starters.** Lessons from a real league are built in: top teams all own the same stars,
  and the title is decided by cheap reliable starters and by never fielding a player who gets no rating.
- **Knows your league's small print.** Captain bonus on the rating, the fair play bonus, goal thresholds, two
  competitions on the same matchday: they all change the advice.
- **Says what it does not know.** Every answer ends with what it could not verify.
- **Free.** It runs on your own Claude account, the free plan included. No server, no subscription, nobody
  else sees your squad.

## Install

You need a Claude account (the free plan works) with code execution turned on. Nothing else: no server,
no API key, no Python on your computer.

On **claude.ai** (desktop or phone):

1. Download `fanta-listone.zip` from the [latest release](../../releases/latest). Don't unzip it.
   No release yet? Clone the repository and run `./build-zip.sh`, or take the zip from the latest
   [CI run](../../actions/workflows/ci.yml) (artifact `fanta-listone`).
2. In Claude, open **Settings -> Capabilities** and turn on **Code execution and file creation**.
3. Open **Customize -> Skills**, press **+**, choose **Upload a skill** and pick the zip.

In **Claude Code**, link the skill into your project:

```bash
git clone https://github.com/francescobaio/fanta-listone
ln -s "$PWD/fanta-listone/skill/fanta-listone" your-project/.claude/skills/fanta-listone
```

## Use

Send Claude a screenshot of your squad from the market page (with your credits) and ask in your own words:

> Mercato aperto, ho 3 cambi: consigliami cosa fare.

> Fammi la formazione per stasera, con capitano e vice. Gioco anche la Champions.

> Conviene vendere ora il mio attaccante infortunato o aspettare?

> Here is our league rulebook (PDF). Set it up and tell me which rules matter most.

Ask for the lineup **close to the deadline**: probable lineups keep changing until the last hours.

### Your league has different rules?

The bundled rulebook is [`example-listone.json`](skill/fanta-listone/rules/example-listone.json). Attach your own
rulebook to the first message and Claude writes the same file for your league, marking what it had to infer.
Pull requests with new rulebooks are welcome.

## Is it any good?

We are finding out in public. During the 2026/27 season the skill advises one team in a large listone
league. After every matchday `score.py` scores three lineups with the real ratings: the one Claude suggested,
the one the manager fielded, and the best one possible in hindsight. We also count every piece of wrong or stale
news Claude used.

| Matchday | Claude's lineup | Manager's lineup | Best in hindsight | Wrong news |
|---|---|---|---|---|
| 16 | baseline, before the skill | | | |
| 17 | dry run two weeks early (see below) | | | |

Points are filled in only after the real ratings are out.

## Limits

- The advice is only as good as the news Claude finds. When a source is down or behind, it says so, but it can
  still be wrong.
- On the free plan, a full analysis with many searches can hit Claude's message limit.
- Claude cannot see your league: you show it your squad with a screenshot.
- In a large league luck matters. No tool guarantees a prize.

## Development

```bash
python -m pytest            # all tests (about a second)
python -m pytest tests/unit # the fast layer
./build-zip.sh              # builds fanta-listone.zip for claude.ai
```

- **Unit** (`tests/unit`): the rule checks and the scoring, in memory.
- **End-to-end** (`tests/e2e`): the scripts run as Claude runs them, on the examples shipped in the skill.

Every change goes through a pull request; see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE). fanta-listone is an independent project, not affiliated with Fantacalcio, Leghe Fantacalcio
or Lega Serie A. News and data belong to their sources: the skill reads them, it does not redistribute them.
