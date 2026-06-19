"""
Basic sanity tests for the Elo + Monte Carlo model.
Run with: python3 -m pytest tests/ -v
(or just: python3 tests/test_model.py)
"""

import sys
import os
import random

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import teams as T
import model as M


def test_starting_ratings_cover_all_teams():
    ratings = T.starting_ratings()
    all_teams = T.all_teams()
    assert len(all_teams) == 48, f"Expected 48 teams, got {len(all_teams)}"
    for team in all_teams:
        assert team in ratings, f"{team} missing a starting rating"
        assert 1400 < ratings[team] < 2200, f"{team} rating out of sane range: {ratings[team]}"


def test_groups_have_four_teams_each():
    assert len(T.GROUPS) == 12
    for g, teams_list in T.GROUPS.items():
        assert len(teams_list) == 4, f"Group {g} has {len(teams_list)} teams, expected 4"


def test_no_team_in_two_groups():
    seen = set()
    for teams_list in T.GROUPS.values():
        for team in teams_list:
            assert team not in seen, f"{team} appears in more than one group"
            seen.add(team)


def test_expected_score_symmetry():
    # If A is favored over B by some margin, expected scores must sum to 1
    ea = M.expected_score(1900, 1700)
    eb = M.expected_score(1700, 1900)
    assert abs((ea + eb) - 1.0) < 1e-9
    assert ea > 0.5, "Higher-rated team should have >50% expected score"


def test_equal_ratings_give_fifty_fifty():
    e = M.expected_score(1800, 1800)
    assert abs(e - 0.5) < 1e-9


def test_elo_update_zero_sum():
    a, b = M.update_elo(1800, 1800, result_a=1.0, k=32)
    # one team's gain should equal the other's loss
    assert abs((a - 1800) + (b - 1800)) < 1e-9
    assert a > 1800 and b < 1800


def test_match_probabilities_sum_to_one():
    p_a, p_d, p_b = M.match_probabilities(1900, 1750, neutral=True)
    total = p_a + p_d + p_b
    assert abs(total - 1.0) < 1e-9
    assert p_a > p_b, "Higher-rated team should have higher win probability"


def test_monte_carlo_produces_valid_probabilities():
    ratings = T.starting_ratings()
    matches = []  # no real results yet, pure simulation from seed ratings
    sim = M.monte_carlo(matches, ratings, n_sims=200, seed=1)
    total_title_prob = sum(sim["title_odds"].values())
    assert abs(total_title_prob - 1.0) < 0.05, f"Title odds should sum to ~1, got {total_title_prob}"
    for team, pct in sim["title_odds"].items():
        assert 0 <= pct <= 1, f"{team} has invalid probability {pct}"


def test_group_simulation_produces_valid_table():
    ratings = T.starting_ratings()
    rng = random.Random(7)
    standings = M.simulate_group(T.GROUPS["A"], ratings, [], rng)
    assert len(standings) == 4
    points = [s["pts"] for s in standings]
    assert points == sorted(points, reverse=True), "Standings must be sorted by points descending"


def test_apply_results_updates_ratings():
    ratings = T.starting_ratings()
    matches = [{"team_a": "Argentina", "team_b": "Algeria",
                "score_a": "3", "score_b": "0", "stage": "Group J"}]
    new_ratings = M.apply_results(ratings, matches)
    assert new_ratings["Argentina"] > ratings["Argentina"], "Winner's rating should increase"
    assert new_ratings["Algeria"] < ratings["Algeria"], "Loser's rating should decrease"


if __name__ == "__main__":
    tests = [v for k, v in list(globals().items()) if k.startswith("test_")]
    passed = 0
    for t in tests:
        try:
            t()
            print(f"PASS  {t.__name__}")
            passed += 1
        except AssertionError as e:
            print(f"FAIL  {t.__name__}: {e}")
    print(f"\n{passed}/{len(tests)} tests passed")
