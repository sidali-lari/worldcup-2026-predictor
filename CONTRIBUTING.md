# Contributing

Pull requests are welcome — this started as a personal LinkedIn project but
it's genuinely useful as a small, readable example of an Elo + Monte Carlo
sports prediction model, so improvements that keep it simple are very
welcome.

## Easy first contributions

- **Log results**: open a PR adding newly played match scores to
  `matches.csv`. This is the easiest way to contribute and keeps the model
  current for everyone using the repo.
- **Tighten the bracket logic**: the Round of 32 pairing in `model.py`
  (`run_one_simulation`) currently approximates FIFA's official slotting
  rules for the eight best third-placed teams. A PR that implements the
  exact published slotting table would be a great, contained improvement.
- **Add a results-pull script**: a script that fetches the latest
  Ekstraklasa/World Cup scores from a public API and appends them to
  `matches.csv` automatically would remove the manual update step.

## Before opening a PR

1. Run the tests: `python3 tests/test_model.py` (or `pytest tests/`) — all
   should pass.
2. Run `python3 run.py` and sanity-check the printed top-5 title odds didn't
   break in an obviously wrong way (e.g. a team with 0% qualification chance
   suddenly favored to win it all).
3. Keep `teams.py` and `model.py` dependency-free (standard library only) —
   the whole point of this project is that it runs anywhere with just
   Python 3, no `pip install` required.

## Code style

Plain, readable Python. Docstrings explaining *why*, not just *what*. No
external dependencies unless there's a very good reason (and if so, open an
issue to discuss first).

## Reporting issues

If the model produces something that looks clearly wrong (a team with a
negative implied rating, probabilities that don't sum to ~1, etc.), please
open an issue with the contents of your `matches.csv` (or the relevant rows)
so it's reproducible.
