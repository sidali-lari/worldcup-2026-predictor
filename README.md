# World Cup 2026 Predictor

An open-source Elo rating + Monte Carlo simulation model that predicts the
2026 FIFA World Cup — group qualification odds, knockout progression, and
title odds — and updates itself after every round of real results.

![tests](https://github.com/REPLACE_USERNAME/worldcup-2026-predictor/actions/workflows/tests.yml/badge.svg)
![license](https://img.shields.io/badge/license-MIT-blue.svg)
![python](https://img.shields.io/badge/python-3.9%2B-blue.svg)

![Tournament map](assets/tournament_map.png)

## What this is

A from-scratch sports prediction model built in plain Python (standard
library only — no dependencies to install). It:

1. **Seeds every team's strength** from the FIFA World Ranking, converted
   into an Elo rating.
2. **Updates ratings after every real match** — win, loss, draw, and margin
   of victory all move a team's rating, the same way classic Elo works in
   chess.
3. **Simulates the rest of the tournament 10,000 times** (group stage →
   round of 32 → round of 16 → quarterfinals → semifinals → final) using
   each team's current rating to set match-by-match win/draw/loss
   probabilities.
4. **Averages across all 10,000 simulated tournaments** to produce
   probabilities: chance of qualifying from the group, chance of reaching
   each knockout round, and chance of winning the whole thing.

You give it results, it gives you probabilities. There's no black box and
no paid API — every part of the model is in `model.py` and readable in one
sitting.

## Why Elo + Monte Carlo (and not a video/ML model)

This is a deliberate choice, not a limitation. For predicting *match
outcomes and tournament progression specifically*, Elo-style rating systems
combined with Monte Carlo simulation are the standard, proven approach —
it's the same family of method underlying most professional sports
analytics and betting-market models. Match outcome prediction at this level
is dominated by team strength, current form, and head-to-head history;
that's exactly what Elo captures. Video and player-tracking data are
genuinely valuable for *tactical* analysis (positioning, pressing patterns,
expected threat per possession), but they don't meaningfully improve
win/loss prediction accuracy at the "who wins the match" level — so this
project deliberately keeps things simple, fast, and free to run.

## Quickstart

No installation needed beyond Python 3.9+.

```bash
git clone https://github.com/REPLACE_USERNAME/worldcup-2026-predictor.git
cd worldcup-2026-predictor
python3 run.py
```

This reads `matches.csv`, recalculates every team's Elo rating, runs the
10,000-simulation Monte Carlo projection, and writes `predictions.json` plus
a ready-to-open `dashboard_standalone.html`. Open that file in any browser —
no server required.

```
Top 5 title odds:
  Argentina             14.6%
  France                11.8%
  Spain                 10.3%
  England                9.9%
  Portugal               8.9%
```

## Updating with new results

Open `matches.csv` and add a row for each newly played match:

```csv
date,team_a,team_b,score_a,score_b,stage
2026-06-19,Scotland,Morocco,2,1,Group C
```

Leave `score_a`/`score_b` blank for fixtures that haven't been played yet.
Re-run `python3 run.py` and the model picks up the new result automatically.
See [`README_USAGE.md`](README_USAGE.md) for the detailed update workflow.

## Live dashboard

`dashboard.html` (paired with `predictions.json`) is the same dashboard, set
up to be hosted — e.g. via GitHub Pages — so anyone can see the latest
predictions without running anything locally. To enable it on your own fork:
Settings → Pages → deploy from the `main` branch root.

## Project structure

```
.
├── teams.py              # Fixed tournament data: 12 groups, 48 teams, FIFA-seeded starting Elo
├── model.py               # Elo rating engine + Monte Carlo tournament simulator
├── run.py                  # Orchestrator — run this after every round
├── matches.csv             # Match results log — THIS is the file you edit
├── dashboard.html          # Dashboard UI (reads predictions.json via fetch)
├── predictions.json        # Generated output — current model state
├── tests/test_model.py     # Unit tests for the rating engine and simulator
├── assets/                 # README images
└── .github/workflows/      # CI: runs tests on every push
```

## How the model works, in more detail

**Starting ratings.** Each team's Elo is seeded from its FIFA World Ranking
position at the time of the 2026 draw, using a simple linear conversion
(`teams.py: _rank_to_elo`). The #1-ranked team starts around 2100, with
roughly -14 Elo per ranking position and a floor around 1480 for the
lowest-ranked qualifiers.

**Rating updates.** After every real match, both teams' ratings update using
the standard Elo formula:

```
expected_A = 1 / (1 + 10^((rating_B - rating_A) / 400))
new_rating_A = rating_A + K × (result_A - expected_A)
```

where `result_A` is 1 for a win, 0.5 for a draw, 0 for a loss. The K-factor
(how much one match can move a rating) scales up slightly for bigger
margins of victory, since a 4-0 win is more informative than a 1-0 win.

**Match simulation.** To simulate an unplayed match, the model converts the
Elo gap between two teams into win/draw/loss probabilities, with a draw
probability that's higher for evenly matched teams and shrinks as the
rating gap grows (blowouts are less likely to end in a draw — this matches
real-world international football data reasonably well). Host nations get
a small home-advantage Elo bonus.

**Group stage simulation.** Already-played group matches are scored as-is;
remaining fixtures are simulated using the probabilities above. Standings
are computed with the same tiebreakers as the real competition (points,
then goal difference, then goals scored).

**Knockout bracket.** Top 2 from each of the 12 groups, plus the best 8 of
the 12 third-placed teams, advance to a 32-team knockout bracket. Knockout
matches don't allow draws (penalty shootouts are modeled as roughly a
coin-flip, slightly tilted toward the higher-rated team). The bracket plays
out round by round to a single champion.

**Monte Carlo aggregation.** Steps 3–4 repeat 10,000 times with different
random outcomes each time. Counting how often each team wins the group,
reaches the semifinal, or wins the tournament across all 10,000 runs gives
the probabilities you see in the dashboard.

> **Known simplification**: the exact Round of 32 bracket slotting (which
> group's third-place team plays which group's winner) is approximated
> rather than implementing FIFA's full published slotting table, since the
> precise pairing depends on which 8 of 12 third-placed teams qualify — only
> knowable once the group stage finishes. This doesn't meaningfully affect
> title odds during the group stage. Contributions tightening this are
> welcome — see [`CONTRIBUTING.md`](CONTRIBUTING.md).

## Limitations and honest caveats

- This predicts match outcomes from team strength and form — it does not
  account for injuries, suspensions, fatigue, weather, or squad changes
  mid-tournament. Treat the output as a baseline, not a certainty.
  
- Early in the tournament, ratings are still mostly determined by the
  pre-tournament FIFA-ranking seed rather than 2026 results, so predictions
  will shift meaningfully as more matches are logged.

- This is not built or intended for betting. It's a public demonstration of
  a sports-prediction model.

## License

MIT — see [LICENSE](LICENSE). Use it, fork it, adapt it for your own league
or tournament.

## About

Built by a former semi-professional footballer (Algerian league) now
working on AI applications in football analytics. If you're a club or
federation interested in tactical/opponent-analysis tooling built on the
same modeling principles, feel free to reach out via LinkedIn — link in the
profile that pointed you here.
