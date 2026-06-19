"""
2026 FIFA World Cup - tournament skeleton.

This file contains FIXED tournament structure (groups, draw) which does not
change during the tournament, plus STARTING ratings derived from the
November 2025 FIFA World Ranking (used for seeding the draw) blended with
the June 2026 pre-tournament ranking where available.

You should NOT need to edit this file during the tournament. All match
results go in matches.csv instead.
"""

# Official group draw (FIFA, Dec 5 2025) - 12 groups of 4
GROUPS = {
    "A": ["Mexico", "South Africa", "South Korea", "Czech Republic"],
    "B": ["Canada", "Bosnia and Herzegovina", "Qatar", "Switzerland"],
    "C": ["Brazil", "Morocco", "Haiti", "Scotland"],
    "D": ["United States", "Paraguay", "Australia", "Turkey"],
    "E": ["Germany", "Curacao", "Ivory Coast", "Ecuador"],
    "F": ["Netherlands", "Japan", "Sweden", "Tunisia"],
    "G": ["Belgium", "Egypt", "Iran", "New Zealand"],
    "H": ["Spain", "Cape Verde", "Saudi Arabia", "Uruguay"],
    "I": ["France", "Senegal", "Iraq", "Norway"],
    "J": ["Argentina", "Algeria", "Austria", "Jordan"],
    "K": ["Portugal", "DR Congo", "Uzbekistan", "Colombia"],
    "L": ["England", "Croatia", "Ghana", "Panama"],
}

# Starting Elo ratings, derived from FIFA World Ranking position
# (Nov 2025 seeding ranking, blended with June 2026 pre-tournament moves).
# Base scale: #1 team ~ 2100, roughly -16 Elo per rank step, floor ~1500
# for the lowest-ranked qualifiers. This is just a SEED - it updates fast
# once real World Cup results start flowing through matches.csv.
FIFA_RANK = {
    "Argentina": 1,      # June 2026: Argentina top after World Cup form
    "Spain": 2,
    "France": 3,
    "England": 4,
    "Portugal": 5,
    "Brazil": 6,
    "Netherlands": 7,
    "Belgium": 8,
    "Germany": 9,
    "Croatia": 10,
    "Morocco": 11,
    "Italy": 12,         # not qualified, ref only
    "Colombia": 13,
    "Mexico": 14,
    "USA": 17,
    "United States": 17,
    "Uruguay": 16,
    "Switzerland": 17,
    "Japan": 18,
    "Senegal": 19,
    "Iran": 20,
    "Denmark": 21,       # not qualified, ref only
    "South Korea": 22,
    "Ecuador": 23,
    "Austria": 24,
    "Turkey": 25,
    "Australia": 26,
    "Canada": 30,
    "Ukraine": 28,       # not qualified, ref only
    "Norway": 29,
    "Panama": 30,
    "Poland": 31,        # not qualified, ref only
    "Algeria": 34,
    "Egypt": 35,
    "Scotland": 36,
    "Serbia": 37,        # not qualified, ref only
    "Paraguay": 39,
    "Tunisia": 41,
    "Ivory Coast": 42,
    "Sweden": 43,
    "Czech Republic": 44,
    "Czechia": 44,
    "Uzbekistan": 50,
    "Qatar": 53,
    "Saudi Arabia": 60,
    "South Africa": 61,
    "Jordan": 64,
    "Cape Verde": 67,
    "Ghana": 72,
    "DR Congo": 76,
    "Bosnia and Herzegovina": 56,
    "New Zealand": 87,
    "Curacao": 82,
    "Haiti": 84,
    "Iraq": 58,
}


def _rank_to_elo(rank: int) -> float:
    """Convert a FIFA ranking position to a starting Elo estimate."""
    base = 2100
    decay = 14
    floor = 1480
    elo = base - decay * (rank - 1)
    return max(elo, floor)


def starting_ratings() -> dict:
    """Return {team_name: starting_elo} for every team in the tournament."""
    ratings = {}
    for group_teams in GROUPS.values():
        for team in group_teams:
            rank = FIFA_RANK.get(team, 70)  # unranked fallback
            ratings[team] = _rank_to_elo(rank)
    return ratings


def all_teams() -> list:
    teams = []
    for group_teams in GROUPS.values():
        teams.extend(group_teams)
    return teams


def team_group(team: str) -> str:
    for g, teams in GROUPS.items():
        if team in teams:
            return g
    return None
