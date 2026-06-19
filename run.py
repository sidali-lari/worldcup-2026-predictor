"""
RUN THIS AFTER EVERY ROUND.

Usage:
    python3 run.py

What it does:
1. Loads matches.csv (your results log).
2. Updates every team's Elo rating based on played matches.
3. Runs a 10,000-iteration Monte Carlo simulation of the rest of the
   tournament (group stage -> round of 32 -> ... -> final).
4. Writes predictions.json, which dashboard.html reads to render.
5. Prints a short summary to the terminal so you can sanity-check before
   posting on LinkedIn.

After running, open dashboard.html in your browser (just double click it,
no server needed) to see the updated predictions.
"""

import json
from datetime import datetime

import teams as T
import model as M

MATCHES_CSV = "matches.csv"
OUTPUT_JSON = "predictions.json"
N_SIMS = 10000


def main():
    matches = M.load_matches(MATCHES_CSV)
    start_ratings = T.starting_ratings()
    current_ratings = M.apply_results(start_ratings, matches)

    played = [m for m in matches if m["score_a"] != "" and m["score_b"] != ""]
    upcoming = [m for m in matches if m["score_a"] == "" or m["score_b"] == ""]

    print(f"Loaded {len(matches)} rows from {MATCHES_CSV}")
    print(f"  -> {len(played)} played matches applied to Elo ratings")
    print(f"  -> {len(upcoming)} upcoming fixtures logged (not yet scored)")
    print(f"Running Monte Carlo simulation ({N_SIMS} iterations)...")

    sim = M.monte_carlo(matches, current_ratings, n_sims=N_SIMS)

    # Build a clean ratings leaderboard for the dashboard
    ratings_sorted = sorted(current_ratings.items(), key=lambda kv: kv[1], reverse=True)
    ratings_table = [
        {
            "team": t,
            "rating": round(r, 1),
            "starting_rating": round(start_ratings[t], 1),
            "delta": round(r - start_ratings[t], 1),
            "group": T.team_group(t),
        }
        for t, r in ratings_sorted
    ]

    title_odds_sorted = sorted(sim["title_odds"].items(), key=lambda kv: kv[1], reverse=True)
    title_odds_table = [
        {"team": t, "pct": round(p * 100, 1), "group": T.team_group(t)}
        for t, p in title_odds_sorted if p > 0
    ]

    # Group-by-group qualification odds
    groups_output = {}
    for g, group_teams in T.GROUPS.items():
        rows = []
        for team in group_teams:
            qual_pct = sim["group_qualify_pct"].get(g, {}).get(team, 0) * 100
            win_pct = sim["group_win_pct"].get(g, {}).get(team, 0) * 100
            rows.append({
                "team": team,
                "rating": round(current_ratings[team], 1),
                "qualify_pct": round(qual_pct, 1),
                "win_group_pct": round(win_pct, 1),
            })
        rows.sort(key=lambda r: r["qualify_pct"], reverse=True)
        groups_output[g] = rows

    # Round-reached odds (semifinal+ table for the dashboard highlight)
    semifinal_odds = []
    for team in T.all_teams():
        reach = sim["reach_at_least"].get(team, {})
        semifinal_odds.append({
            "team": team,
            "group": T.team_group(team),
            "semifinal_pct": round(reach.get("Semifinals", 0) * 100, 1),
            "final_pct": round(reach.get("Final", 0) * 100, 1),
            "title_pct": round(reach.get("Champion", 0) * 100, 1),
            "r32_pct": round(reach.get("Round of 32", 0) * 100, 1),
        })
    semifinal_odds.sort(key=lambda r: r["title_pct"], reverse=True)

    output = {
        "generated_at": datetime.now().isoformat(timespec="minutes"),
        "n_sims": N_SIMS,
        "matches_played": len(played),
        "matches_upcoming": len(upcoming),
        "ratings_table": ratings_table,
        "title_odds": title_odds_table,
        "groups": groups_output,
        "advancement_odds": semifinal_odds,
        "recent_results": [
            {"date": m["date"], "team_a": m["team_a"], "team_b": m["team_b"],
             "score_a": m["score_a"], "score_b": m["score_b"], "stage": m["stage"]}
            for m in played[-10:]
        ],
    }

    with open(OUTPUT_JSON, "w", encoding="utf-8") as f:
        json.dump(output, f, indent=2)

    # Also bake the data directly into a standalone HTML file. Browsers block
    # fetch() of local JSON files opened via double-click (file:// CORS), so
    # this version works with zero setup - just double-click it.
    with open("dashboard.html", "r", encoding="utf-8") as f:
        template = f.read()
    standalone = template.replace(
        "const res = await fetch('predictions.json');\n    data = await res.json();",
        "data = " + json.dumps(output) + ";",
    )
    with open("dashboard_standalone.html", "w", encoding="utf-8") as f:
        f.write(standalone)

    print(f"\nWrote {OUTPUT_JSON}")
    print("Wrote dashboard_standalone.html (open this directly - no server needed)")
    print("\nTop 5 title odds:")
    for row in title_odds_table[:5]:
        print(f"  {row['team']:20s} {row['pct']:5.1f}%")
    print("\nOpen dashboard_standalone.html in your browser to view the dashboard.")


if __name__ == "__main__":
    main()
