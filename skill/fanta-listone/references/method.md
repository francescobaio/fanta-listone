# Method

Criteria for transfers and lineups in a listone league with transfers. They come from real use in a large league: every "lesson" is something that cost points.

## Market

### Horizon
- Look **4-5 matchdays ahead**, but give **the next match the most weight**. A player with a great run of fixtures but a big match next week is worth less than an equivalent option with an easy match right away.
  - *Lesson:* suggesting a purchase who plays a top-five clash in the very next matchday is a mistake the manager spots immediately.
- For every player in or out, show **the next opponent (home/away) and the two after**.
- Opponent difficulty:
  - for forwards and midfielders, the opponent's **goals conceded**;
  - for goalkeepers, the opponent's **goals scored** (clean sheet and goals conceded only apply to them);
  - for defenders the rating matters most, then occasional goals and assists.

### Credits are a resource
Total wealth (squad value + free credits) decides how much you can spend in future windows.
- **Buy** players whose fantamedia is high for their price: their price tends to rise.
- **Sell** players at their peak or about to drop: long injury, falling output, price inflated by a few games.
- Compare the initial and current price (trend) and, if available, the price paid.
- Do not leave credits idle without a reason, but saving some for next week's big buy is a legitimate choice: say so (plan C).

### Who to sell, in order
1. **Dead slots**: players who left Serie A (often marked with an asterisk on the platform), injuries lasting weeks, long bans.
2. Bench players who do not play: low starting rate over several matchdays.
3. Starters facing a bad run of fixtures or in decline.

### Who to buy
- **Starting status first**: sure starter in probable lineups, high minutes in recent matchdays.
- Fantamedia and average rating, together with the number of appearances: a fantamedia over 3 games is not worth one over 12.
- Penalty and free-kick takers (+3 bonus).
- Fixtures as above.
- **Lesson:** in listone leagues the top teams all own the same stars. You gain ground on the **secondary slots** (reliable cheap starters with a good fantamedia) and lose it by fielding **starters who get no rating**. A sure 6.5 beats a possible 8.

### League rules that change decisions
- **Fair play** (+1 if no rated player is booked): all else equal, prefer players who rarely get booked. Watch players one booking away from a ban.
- **Captain bonus on the rating**: owning 2-3 players with a high, steady rating (not just bonuses) makes the captain choice easier.
- **Postponements**: if every player gets a 6 when a match is not played, a match at risk of postponement is no disaster. Do not buy or sell because of it.
- **Transfers do not carry over**: unused ones are lost, so use them, but never make a transfer that weakens the team just to use it.

### Plans
Always offer **A (recommended)**, plus **B and/or C** only when they are a genuinely different option (more aggressive, saving credits, a star now or next week). For each: credit balance, expected short-term gain, what it sets up for the next window.

End with a **plan for the next windows**: who to sell next and who to watch.

## Lineup

### When
The lineup is due before the **first match of the matchday** and counts for every match. Probable lineups change until a few hours before kick-off: re-read them close to the deadline and state the time of each source.

### Starters
- Field only players expected to **start with good confidence** in at least two sources, with no serious doubt.
  - *Lesson:* fielding uncertain starters (a goalkeeper at 70%, a wing-back with a rival for the spot) cost more points than any tactical choice.
- With equal confidence: easier opponent, then fantamedia, then penalties.
- The **formation** follows the sure starters: first pick the best sure players per role, then the allowed formation that fits them.

### Bench
- For each role, put first the bench player **most likely to start for his club**, then the second.
- Substitutions are same-role only, up to the limit, and the formation never changes. Every role in the lineup needs at least one bench player who actually plays.
- A cheap bench player who never plays for his club is a dead slot.

### Captain and vice
- The bonus depends on the **plain rating** (e.g. >= 7.5 -> +1.5; <= 4.5 -> -1.5). A forward who does not score often gets 5.5-6; a central midfielder in a strong team gets 6.5 more regularly.
- Choose a high expected rating **and** a sure starting place **and** a favourable match. Explain in one line.
- The vice only counts if the captain gets no rating: another sure starter, ideally in a different match.

### Several competitions
- **Total-score / one-against-all league**: maximize expected points, consistently.
- **Head-to-head and cups**: goals decide, so thresholds matter (e.g. 66, then every 4 points). In the second leg of a knockout tie, take more risk when behind (players with more bonus upside) and play safe when ahead.
- If the two lineups are identical, say so: the manager still has to enter both.

## Self-check before answering
- [ ] Does every player you recommend (bought, started, captain) have a verification card from this matchday?
- [ ] Are the cards' sources about this matchday, not just dated this week? If this matchday's news is not out, is the plan marked provisional and said to be so?
- [ ] Did you flag every recommended player who is one booking from a ban, especially the captain?
- [ ] Did you check the user's own squad against this matchday's injury list and probable lineups?
- [ ] Does every piece of news have a source and a date from this matchday?
- [ ] Does every player still play for the club you name?
- [ ] Were the next opponents taken from this season's fixture list, not from memory?
- [ ] Does `check.py` say VALID for the transfers and the lineup?
- [ ] Did you list what you could not verify?
