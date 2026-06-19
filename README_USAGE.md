# World Cup 2026 Prediction Model — How to Use

## Files
- `matches.csv` — the only file you edit. One row per match.
- `teams.py` — fixed tournament data (groups, starting Elo). Don't edit.
- `model.py` — the Elo + Monte Carlo engine. Don't edit.
- `run.py` — run this after every round.
- `dashboard.html` — open this in your browser to see the results.
- `predictions.json` — generated automatically by run.py; dashboard.html reads it.

## Weekly workflow (do this after every round of matches)

**1. Open `matches.csv` in Excel, Google Sheets, or a text editor.**

Each row is one match:
```
date,team_a,team_b,score_a,score_b,stage
2026-06-19,Scotland,Morocco,2,1,Group C
```

- For matches that have been **played**: fill in `score_a` and `score_b`.
- For matches **not yet played**: leave `score_a` and `score_b` blank — the
  model ignores these for rating updates, but it's fine to leave fixtures
  listed (they help you keep track; they aren't required for the model to run).
- Use the exact team names already used elsewhere in the file (e.g.
  `"United States"`, `"Czech Republic"`, `"Ivory Coast"`, `"Bosnia and Herzegovina"`).
  Copy-paste the spelling from an existing row if unsure.
- Add new rows for new matches — order doesn't matter, but chronological is
  easiest to track.

**2. Run the model:**
```
python3 run.py
```
This reads matches.csv, updates every team's Elo rating from any newly
scored matches, runs 10,000 simulations of the rest of the tournament, and
writes a fresh `predictions.json`. It also prints a quick top-5 title-odds
summary to the terminal so you can sanity-check before posting.

**3. Open `dashboard_standalone.html` in your browser** (just double-click the
file — works with zero setup, no local server needed). Refresh the page if
you already had it open from before.

*(There's also a plain `dashboard.html` + `predictions.json` pair, which is
what the GitHub repo's live demo uses — that version needs to be served over
http rather than opened directly, because browsers block a double-clicked
page from fetching a local JSON file. For your own local use,
`dashboard_standalone.html` is the one to open.)*

**4. Screenshot and post.** The dashboard is designed to look clean as a
LinkedIn screenshot — title odds, group-by-group qualification %, recent
results, and the full Elo leaderboard.

## How the model works (for your LinkedIn caption / pitch context)

- **Starting strength**: every team is seeded with an Elo rating derived
  from its FIFA World Ranking position (so day-one predictions aren't
  arbitrary).
- **Updates**: after every real match, both teams' Elo ratings update based
  on the result and goal margin — win, lose, or draw, weighted by how
  surprising the result was relative to the pre-match ratings.
- **Simulation**: to predict the rest of the tournament, the model plays out
  the remaining group games and the full knockout bracket 10,000 times,
  using each team's current Elo to set win/draw/loss probabilities each time.
  Averaging across all 10,000 runs gives you the qualification %, "reach the
  semifinal" %, and title odds you see on the dashboard.
- **Why this approach**: for predicting *match outcomes and tournament
  progression* specifically, Elo + Monte Carlo is the standard, proven
  approach (it's what underlies most serious sports-analytics and betting
  market models) — video/tracking data adds value for tactical analysis
  (which is a great differentiator for a club-facing product), but doesn't
  meaningfully improve win/loss prediction at this level.

## Known simplification (worth mentioning if anyone asks)

The Round of 32 bracket slotting (which group's 3rd-place team plays which
group's winner) is approximated rather than using FIFA's exact published
slotting rules, since the precise crossover depends on which 8 of 12
third-placed teams advance — and that's only knowable in real time once the
group stage finishes. This doesn't materially change title odds; it can be
tightened later if you want bracket-exact precision after the group stage
completes on June 27.
