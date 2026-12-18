<img src="docs/banner.png" alt="fanta-listone: your fantacalcio assistant coach, powered by Claude">

[![CI](https://github.com/francescobaio/fanta-listone/actions/workflows/ci.yml/badge.svg)](https://github.com/francescobaio/fanta-listone/actions/workflows/ci.yml)
[![Claude skill](https://img.shields.io/badge/Claude-skill-d97757)](https://claude.ai)
![Serie A 2026/27](https://img.shields.io/badge/Serie%20A-2026%2F27-1248d6)
![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-1248d6)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue)](LICENSE)

It is Friday afternoon. The market closes at 18:15, the first match kicks off at 18:30, and you have three
transfers. A player you own got injured on Wednesday, another one might be benched, and you are not sure who
takes the penalties at the club you want to buy from. You open six tabs of probable lineups, two of which turn
out to be from last season.

Asking a chatbot does not fix it. It answers from memory: it suggests players who left Serie A a year ago,
forgets your budget, and builds a lineup with four midfielders in a 3-5-2.

**fanta-listone teaches Claude to do it properly.** Send it a screenshot of your squad. It reads this week's
news and checks the date of every source, makes sure every player it suggests will actually play, and runs a
script that checks each proposal against your league's rules before you see it. You get transfer plans, a
lineup with bench order and captain, and a list of what it could not verify.

Built for **listone** leagues: no auction, every manager can own the same players, prices follow the official
quotation, and every matchday allows a few transfers. Many large leagues on Leghe Fantacalcio play this way.

## Can you beat Claude?

<img src="docs/challenge.png" alt="The challenge page on a phone: the squad by role, one transfer made" width="300" align="right">

Every matchday Claude picks its three transfers on a real squad and locks them before anyone votes: the page
shows a SHA-256 fingerprint of the picks. Then anyone can make their own transfers on the same squad, right
from the phone:

**[can-you-beat-claude.vercel.app](https://can-you-beat-claude.vercel.app)** (in Italian)

1. Tap a player to sell him and pick who to buy, in the same role, at today's price.
2. Send your transfers before the market closes. Then you see Claude's picks and everyone else's.
3. After the matchday, every squad is scored by the best lineup it could have fielded with the official
   ratings. The leaderboard adds up the points over the season.

The page, the API and the scoring live in [`challenge/`](challenge/).

<br clear="right">

## One message before the deadline

> 📷 *screenshot of the market page* &nbsp;·&nbsp; "Mercato aperto, ho 3 cambi: cosa faccio?"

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

<sub>Fictional players and clubs. Real answers come in your language, with a link to every source.</sub>

## What it checks before it answers

| Check | How | If it fails |
|---|---|---|
| The player will play | A verification card per player: current club, status, starter or not, minutes in the last three games, two dated sources from this matchday | No card, no recommendation: `check.py` rejects the plan |
| The news is current | Season and date of every page; two probable lineups per match | Old pages are discarded, gaps are listed under *Not verified* |
| The plan is affordable | Credits after every transfer, in order | Claude reorders or changes the plan |
| The squad stays legal | 3-8-8-6, same-role transfers, transfers left in the window | Rejected |
| The lineup counts | Allowed formation, bench by role, captain and vice among the starters | Rejected |

Claude does the reasoning: who to sell, who to buy, who to field. The scripts only do sums and rules. There is
no optimizer and no hidden model, so every suggestion comes with the numbers and the sources behind it.

## A chatbot versus this skill

| | Asking a chatbot | fanta-listone |
|---|---|---|
| Players | From memory, often a season old | From this week's pages, each one verified |
| Probable lineups | One source, if any | Two sources per match, doubts reported |
| Budget and roles | Often wrong | Checked by `check.py` before you see them |
| Horizon | The next match | The next five matchdays, the next one weighing most |
| Captain | The best-known name | A sure starter with a steady rating (the bonus follows the rating) |
| What it does not know | Fills the gap | Lists it |

## The matchday loop

```mermaid
flowchart LR
    S[Squad screenshot] --> N[This week's news<br/>injuries · two probable lineups<br/>fixtures · form · prices]
    N --> V[Verification card<br/>for every candidate]
    V --> P[Plans A · B · C<br/>and a lineup]
    P --> C{check.py}
    C -- rejected --> P
    C -- valid --> A[Answer with sources<br/>and what is unverified]
    A -. after the matchday .-> R[score.py<br/>vs your lineup and the best one]
```

## Get started

**In Claude Code**, type:

```
/plugin install fanta-listone --marketplace francescobaio/fanta-listone
```

Answer `y`, pick a scope (user, to have it in every project), and it is active at once.

**In the Claude app** (web, desktop or phone; the free plan works), it takes three steps. No server, no API key,
no Python on your computer.

<img src="docs/tutorial.gif" alt="Five steps: download the zip, turn on code execution, upload the skill, send your squad, get a checked answer" width="720">

1. Download `fanta-listone.zip` from the [latest release](../../releases/latest). Don't unzip it.
2. Open **Settings → Capabilities** and turn on **Code execution and file creation** (on some plans it is
   called *Create and edit files*).
3. Open **Customize → Skills**, press **+**, choose **Create skill → Upload a skill** and pick the zip.

<details>
<summary>Building the zip yourself</summary>

```bash
git clone https://github.com/francescobaio/fanta-listone
./fanta-listone/build-zip.sh    # the same zip as the release
```
</details>

Then ask in your own words:

- *Mercato aperto, ho 3 cambi: consigliami cosa fare.*
- *Fammi la formazione per stasera, con capitano e vice. Gioco anche la Champions.*
- *Conviene vendere ora il mio attaccante infortunato o aspettare?*
- *Here is our league rulebook (PDF). Set it up and tell me which rules matter most.*

Ask for the lineup **close to the deadline**: probable lineups keep changing until the last hours.

## Your league's rules

The bundled rulebook is [`example-listone.json`](skill/fanta-listone/rules/example-listone.json): transfers
per window, bench, substitutions, goal thresholds, captain table, fair play, and the verification limits.
Attach your own rulebook to the first message and Claude writes the same file for your league, marking what it
had to infer. Pull requests with new rulebooks are welcome.

## Season scoreboard

During 2026/27 the skill advises one team in a large listone league. After every matchday `score.py` scores
three lineups with the real ratings: Claude's, the one the manager fielded, and the best one possible in
hindsight. Wrong or stale news is counted too.

| Matchday | Claude | Manager | Best in hindsight | Wrong news | Notes |
|---|---|---|---|---|---|
| 16 | | | | | baseline, advice given without the skill |
| 17 | | | | | first matchday advised with the skill |

Points are filled in only after the real ratings are out.

## FAQ

**Is it free?** Yes. It runs on your own Claude account, the free plan included. On the free plan a full
analysis with many searches can hit the message limit.

**Does it see my league?** No. It only sees the screenshot you send and the public news it reads. It never buys,
sells or sends a lineup for you.

**My league has an auction, not a listone.** The lineup advice works for any Classic league. The transfer
advice assumes listone rules: buying and selling at the current price.

**Mantra?** Not yet: roles are P, D, C and A.

**Can it still be wrong?** Yes. The advice is only as good as the news it finds, and luck matters in a large
league. When a source is missing or old, the answer says so.

## Development

```bash
python -m pytest            # all tests (about a second)
python -m pytest tests/unit # the fast layer
./build-zip.sh              # builds fanta-listone.zip for claude.ai
```

- **Unit** (`tests/unit`): the rule checks and the scoring, in memory.
- **End-to-end** (`tests/e2e`): the scripts run as Claude runs them, on the examples shipped in the skill.

The icon, the banner and the tutorial GIF are drawn by `tools/make_icon.py`, `tools/make_banner.py` and
`tools/make_tutorial.py`. Every change goes through
a pull request; see [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE). fanta-listone is an independent project, not affiliated with Anthropic, Fantacalcio, Leghe
Fantacalcio or Lega Serie A. News and data belong to their sources: the skill reads them, it does not redistribute them.
