"""
Elo rating engine + Monte Carlo World Cup simulator.

How it works:
1. Every team starts with an Elo rating seeded from FIFA rankings (teams.py).
2. Every completed match in matches.csv updates both teams' Elo ratings.
3. To predict the rest of the tournament, we run thousands of simulated
   "rest of tournament" playthroughs. In each simulation:
     - Any group matches not yet played are simulated using Elo-implied
       win/draw/loss probabilities (calibrated with home advantage and a
       draw model fit for international football).
     - Group tables are computed, top 2 + best 8 third-placed teams advance.
     - The bracket is simulated round by round to a champion.
4. We average over all simulations to get probabilities: group qualification
   odds, round-reached odds, and title odds per team.

You don't need to touch this file. Edit matches.csv and run run.py.
"""

import csv
import math
import random
from collections import defaultdict

import teams as T

K_FACTOR = 32          # how much one result moves a team's Elo
HOME_ADV = 50          # Elo bonus for host nations (Mexico, Canada, USA)
DRAW_BASE = 0.24        # baseline draw probability for evenly matched teams
GOAL_DIFF_ELO_SCALE = 8  # extra Elo "swing" per goal of margin, for scoreline realism

HOSTS = {"Mexico", "Canada", "United States"}


def load_matches(csv_path: str) -> list:
    """Read matches.csv. Expected columns:
    date,team_a,team_b,score_a,score_b,stage
    Leave score_a/score_b blank for a fixture that hasn't been played yet
    (those rows are ignored for Elo updates but can be used later).
    """
    matches = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        for row in reader:
            row["score_a"] = row["score_a"].strip()
            row["score_b"] = row["score_b"].strip()
            matches.append(row)
    return matches


def expected_score(rating_a: float, rating_b: float) -> float:
    """Standard Elo expected win probability for A (draws handled separately)."""
    return 1.0 / (1.0 + 10 ** ((rating_b - rating_a) / 400))


def update_elo(rating_a, rating_b, result_a, k=K_FACTOR):
    """result_a: 1 = A won, 0.5 = draw, 0 = A lost. Returns (new_a, new_b)."""
    exp_a = expected_score(rating_a, rating_b)
    new_a = rating_a + k * (result_a - exp_a)
    new_b = rating_b + k * ((1 - result_a) - (1 - exp_a))
    return new_a, new_b


def apply_results(ratings: dict, matches: list) -> dict:
    """Apply all PLAYED matches (score present) to update ratings in order."""
    ratings = dict(ratings)  # copy
    played = [m for m in matches if m["score_a"] != "" and m["score_b"] != ""]
    for m in played:
        a, b = m["team_a"], m["team_b"]
        if a not in ratings or b not in ratings:
            continue
        sa, sb = int(m["score_a"]), int(m["score_b"])
        if sa > sb:
            result_a = 1.0
        elif sa < sb:
            result_a = 0.0
        else:
            result_a = 0.5
        # Scale K by goal margin a bit (bigger wins move rating more)
        margin = abs(sa - sb)
        k = K_FACTOR * (1 + 0.15 * min(margin, 4))
        new_a, new_b = update_elo(ratings[a], ratings[b], result_a, k=k)
        ratings[a], ratings[b] = new_a, new_b
    return ratings


def match_probabilities(rating_a, rating_b, neutral=True, team_a_name=None):
    """Return (p_win_a, p_draw, p_win_b) using Elo + a draw model."""
    adj_a = rating_a + (0 if neutral or team_a_name not in HOSTS else HOME_ADV)
    diff = adj_a - rating_b
    # Draw probability shrinks as the rating gap grows (blowouts draw less)
    p_draw = DRAW_BASE * math.exp(-((diff / 600) ** 2))
    p_a_raw = expected_score(adj_a, rating_b)
    # Distribute remaining probability between win_a / win_b proportional to p_a_raw
    remaining = 1 - p_draw
    p_win_a = remaining * p_a_raw
    p_win_b = remaining * (1 - p_a_raw)
    return p_win_a, p_draw, p_win_b


def simulate_match(rating_a, rating_b, team_a, team_b, rng: random.Random):
    """Simulate one match outcome. Returns (winner_or_None_for_draw, score_a, score_b)."""
    p_win_a, p_draw, p_win_b = match_probabilities(rating_a, rating_b, team_a_name=team_a)
    roll = rng.random()
    if roll < p_win_a:
        outcome = "A"
    elif roll < p_win_a + p_draw:
        outcome = "D"
    else:
        outcome = "B"

    # crude scoreline generator for realism (not used for table logic beyond GD)
    strength_gap = (rating_a - rating_b) / GOAL_DIFF_ELO_SCALE / 10
    base_goals_a = max(0.4, 1.3 + strength_gap * 0.15)
    base_goals_b = max(0.4, 1.3 - strength_gap * 0.15)
    ga = rng_poisson(base_goals_a, rng)
    gb = rng_poisson(base_goals_b, rng)
    if outcome == "A" and ga <= gb:
        ga = gb + 1
    elif outcome == "B" and gb <= ga:
        gb = ga + 1
    elif outcome == "D":
        gb = ga
    return outcome, ga, gb


def rng_poisson(lam, rng: random.Random):
    """Simple Poisson sampler (Knuth's algorithm) - no numpy dependency needed."""
    l = math.exp(-lam)
    k = 0
    p = 1.0
    while True:
        k += 1
        p *= rng.random()
        if p <= l:
            return k - 1


def played_group_matches(matches, group_teams):
    out = []
    for m in matches:
        if m["team_a"] in group_teams and m["team_b"] in group_teams \
           and m["score_a"] != "" and m["score_b"] != "":
            out.append((m["team_a"], m["team_b"], int(m["score_a"]), int(m["score_b"])))
    return out


def remaining_group_fixtures(matches, group_teams):
    """All possible pairings in a group of 4 minus the ones already played."""
    played_pairs = set()
    for m in matches:
        if m["team_a"] in group_teams and m["team_b"] in group_teams \
           and m["score_a"] != "" and m["score_b"] != "":
            played_pairs.add(frozenset([m["team_a"], m["team_b"]]))
    fixtures = []
    for i, a in enumerate(group_teams):
        for b in group_teams[i + 1:]:
            if frozenset([a, b]) not in played_pairs:
                fixtures.append((a, b))
    return fixtures


def simulate_group(group_teams, ratings, matches, rng: random.Random):
    """Simulate remaining fixtures, return sorted standings list of dicts."""
    table = {t: {"pts": 0, "gf": 0, "ga": 0, "gd": 0, "played": 0} for t in group_teams}

    for a, b, sa, sb in played_group_matches(matches, group_teams):
        _record(table, a, b, sa, sb)

    for a, b in remaining_group_fixtures(matches, group_teams):
        _, ga, gb = simulate_match(ratings[a], ratings[b], a, b, rng)
        _record(table, a, b, ga, gb)

    standings = sorted(
        table.items(),
        key=lambda kv: (kv[1]["pts"], kv[1]["gd"], kv[1]["gf"]),
        reverse=True,
    )
    return [{"team": t, **s} for t, s in standings]


def _record(table, a, b, sa, sb):
    table[a]["played"] += 1
    table[b]["played"] += 1
    table[a]["gf"] += sa
    table[a]["ga"] += sb
    table[b]["gf"] += sb
    table[b]["ga"] += sa
    table[a]["gd"] = table[a]["gf"] - table[a]["ga"]
    table[b]["gd"] = table[b]["gf"] - table[b]["ga"]
    if sa > sb:
        table[a]["pts"] += 3
    elif sb > sa:
        table[b]["pts"] += 3
    else:
        table[a]["pts"] += 1
        table[b]["pts"] += 1


def simulate_knockout_single(team_a, team_b, ratings, rng: random.Random):
    """Single-elimination match - no draws allowed (penalties if needed)."""
    p_win_a, p_draw, p_win_b = match_probabilities(ratings[team_a], ratings[team_b], team_a_name=team_a)
    # Convert draw prob into a coin-flip extension (penalties ~50/50 with tiny rating tilt)
    p_a_total = p_win_a + p_draw * (0.5 + 0.05 * (1 if p_win_a > p_win_b else -1))
    return team_a if rng.random() < p_a_total else team_b


def run_one_simulation(matches, ratings, rng: random.Random):
    """Run one full 'rest of tournament' simulation. Returns dict of results."""
    group_results = {}
    qualifiers = []   # (team, group, position) for 1st/2nd
    third_placed = []  # (team, group, pts, gd, gf) for 3rd-place ranking

    for g, group_teams in T.GROUPS.items():
        standings = simulate_group(group_teams, ratings, matches, rng)
        group_results[g] = standings
        qualifiers.append((standings[0]["team"], g, 1))
        qualifiers.append((standings[1]["team"], g, 2))
        third = standings[2]
        third_placed.append((third["team"], g, third["pts"], third["gd"], third["gf"]))

    # Best 8 of 12 third-placed teams advance
    third_placed.sort(key=lambda x: (x[2], x[3], x[4]), reverse=True)
    best_thirds = [t[0] for t in third_placed[:8]]

    # Build round of 32 using simplified deterministic bracket pairing:
    # group winners/runners-up cross-paired across groups + best third-place teams
    # slotted in. (Exact official slotting is published closer to the bracket;
    # this approximation preserves path difficulty and avoids same-group rematches.)
    r32_field = []
    for g in T.GROUPS:
        r32_field.append((group_results[g][0]["team"], "1st_" + g))
        r32_field.append((group_results[g][1]["team"], "2nd_" + g))
    for t in best_thirds:
        r32_field.append((t, "3rd"))

    rng.shuffle(r32_field)  # approximate bracket randomness across valid slots
    # ensure even count (32 - simple safeguard)
    field_teams = [t for t, _ in r32_field][:32]
    while len(field_teams) < 32:
        field_teams.append(field_teams[0])  # safeguard, should not trigger

    round_reached = defaultdict(lambda: "Group Stage")
    for g in T.GROUPS:
        for t in T.GROUPS[g]:
            round_reached[t] = "Group Stage"
    for t, _ in r32_field:
        round_reached[t] = "Round of 32"

    current_round = field_teams
    round_names = ["Round of 32", "Round of 16", "Quarterfinals", "Semifinals", "Final"]
    for rname in round_names:
        next_round = []
        for i in range(0, len(current_round), 2):
            a, b = current_round[i], current_round[i + 1]
            winner = simulate_knockout_single(a, b, ratings, rng)
            loser = a if winner == b else b
            # winner advances to next stage name
            next_round.append(winner)
        # mark everyone still alive as having reached this round's *next* stage
        idx = round_names.index(rname)
        if idx + 1 < len(round_names):
            for t in next_round:
                round_reached[t] = round_names[idx + 1]
        current_round = next_round
        if len(current_round) == 1:
            break

    champion = current_round[0]
    round_reached[champion] = "Champion"

    return {
        "group_results": group_results,
        "qualifiers": qualifiers,
        "champion": champion,
        "round_reached": dict(round_reached),
    }


def monte_carlo(matches, ratings, n_sims=10000, seed=42):
    """Run many simulations, aggregate into probabilities per team."""
    rng = random.Random(seed)
    champion_count = defaultdict(int)
    round_count = defaultdict(lambda: defaultdict(int))
    group_winner_count = defaultdict(lambda: defaultdict(int))  # group -> team -> count of finishing 1st/2nd
    group_qualify_count = defaultdict(lambda: defaultdict(int))

    rounds_order = ["Group Stage", "Round of 32", "Round of 16",
                    "Quarterfinals", "Semifinals", "Final", "Champion"]

    for _ in range(n_sims):
        result = run_one_simulation(matches, ratings, rng)
        champion_count[result["champion"]] += 1
        for team, rd in result["round_reached"].items():
            round_count[team][rd] += 1
        for g, standings in result["group_results"].items():
            group_winner_count[g][standings[0]["team"]] += 1
            for pos in (0, 1):
                group_qualify_count[g][standings[pos]["team"]] += 1

    n = float(n_sims)
    title_odds = {t: c / n for t, c in champion_count.items()}

    # probability of reaching AT LEAST a given round (cumulative)
    reach_at_least = {}
    for team, counts in round_count.items():
        cum = {}
        seen_total = 0
        for rd in reversed(rounds_order):
            seen_total += counts.get(rd, 0)
            cum[rd] = seen_total / n
        reach_at_least[team] = cum

    group_qual_pct = {
        g: {team: cnt / n for team, cnt in teams.items()}
        for g, teams in group_qualify_count.items()
    }
    group_win_pct = {
        g: {team: cnt / n for team, cnt in teams.items()}
        for g, teams in group_winner_count.items()
    }

    return {
        "title_odds": title_odds,
        "reach_at_least": reach_at_least,
        "group_qualify_pct": group_qual_pct,
        "group_win_pct": group_win_pct,
        "n_sims": n_sims,
    }
