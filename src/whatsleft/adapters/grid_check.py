"""Compare our public match record with the official GRID tables, printing totals only.

The GRID data stays in its own folder next to this repository and is never copied here.
STL_DATA_DIR=../stl-hackathon-2026-grid-starter python -m whatsleft.adapters.grid_check
"""
import csv
import json
import os
from collections import defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from whatsleft.adapters.leaguepedia import load

ROOT = Path(__file__).parents[3]


def rows(folder, name):
    with open(folder / "meta" / name, newline="", encoding="utf-8") as f:
        yield from (r for r in csv.DictReader(f) if r["title"] == "lol")


def plain(name):
    return "".join(c for c in name.lower() if c.isalnum())


def official(folder):
    teams = defaultdict(lambda: defaultdict(set))
    for r in rows(folder, "rosters.csv"):
        teams[r["series_id"], r["game_id"], r["session"]][r["team_id"]].add(plain(r["character_name"]))
    for r in rows(folder, "games.csv"):
        sides = teams.get((r["series_id"], r["game_id"], r["session"]), {})
        if r["session_valid"].lower() == "true" and len(sides) == 2 and all(len(s) == 5 for s in sides.values()):
            yield (datetime.fromisoformat(r["started_at"].replace("Z", "+00:00")), int(r["game_number"]),
                   frozenset(map(frozenset, sides.values())), frozenset(sides.get(r["winner_team_id"], ())))


def compare(folder):
    ours = defaultdict(list)
    for g in load(ROOT / "data" / "games.json.gz"):
        sides = [frozenset(map(plain, p)) for p in g.picks]
        ours[frozenset(sides)].append((g.start, g.number, sides[g.teams.index(g.winner)]))
    total = same_picks = same_number = same_winner = 0
    for start, number, sides, winner in official(folder):
        total += 1
        near = [o for o in ours.get(sides, []) if abs(o[0] - start) < timedelta(days=2)]
        if near:
            same_picks += 1
            same_number += near[0][1] == number
            same_winner += near[0][2] == winner
    return {"official_games": total, "same_ten_picks": same_picks, "same_game_number": same_number,
            "same_winner": same_winner}


if __name__ == "__main__":
    result = compare(Path(os.environ.get("STL_DATA_DIR", ROOT.parent / "stl-hackathon-2026-grid-starter")))
    (ROOT / "reports" / "grid_check.json").write_text(json.dumps(result, indent=1))
    print(result)
