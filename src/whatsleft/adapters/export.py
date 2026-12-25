"""Write the tables and replays the web page reads.  python -m whatsleft.adapters.export"""
import json
from collections import defaultdict
from pathlib import Path

from whatsleft.adapters.leaguepedia import load
from whatsleft.application.backtest import replay, top
from whatsleft.domain.forecast import Params, forecast
from whatsleft.domain.game import ROLES
from whatsleft.domain.sheet import crossed_out, sheet

ROOT = Path(__file__).parents[3]
US = "Cloud9"
EVENTS_2026 = ("LCS 2026", "MSI 2026", "Worlds 2026", "First Stand 2026")
SHOWN = 8


def counts_json(counts):
    return {"total": counts.total, "picks": [dict(t) for t in counts.picks],
            "bans": dict(counts.bans), "gone": dict(counts.gone)}


def tables_json(tables, params, teams):
    return {"params": vars(params), "league": counts_json(tables.league),
            "teams": {t: counts_json(tables.teams[t]) for t in teams}}


def build(games, params):
    replays, teams, played, tables = defaultdict(list), set(), defaultdict(int), None
    for game, gone, tables, past in replay(games, params):
        for team in game.teams:
            played[team] += 1
        if not game.tournament.startswith(EVENTS_2026):
            continue
        teams |= set(game.teams)
        if US not in game.teams:
            continue
        sides = {}
        for side, team in enumerate(game.teams):
            roles = []
            for role in range(len(ROLES)):
                full = forecast(tables, team, role, gone)
                actual = game.picks[side][role]
                table = crossed_out(sheet(past[team], role), gone)
                roles.append({"forecast": [[n, round(full[n], 4)] for n in top(full, SHOWN)], "actual": actual,
                              "actual_p": round(full.get(actual, 0), 4), "sheet": top(table, 3)})
            sides[team] = {"roles": roles, "bans_against": game.bans[1 - side], "games_known": len(past[team])}
        replays[game.series].append({"n": game.number, "date": str(game.start.date()), "event": game.tournament,
                                     "winner": game.winner, "used_before": sorted(gone), "teams": sides})
    kept = sorted(t for t in teams if played[t] >= 10)
    return tables_json(tables, params, kept), dict(replays), str(max(g.start for g in games).date())


def main():
    scores = json.loads((ROOT / "reports" / "scores.json").read_text())
    tables, replays, through = build(load(ROOT / "data" / "games.json.gz"), Params(**scores["params"]))
    out = ROOT / "web" / "data"
    # Small and separate, so the page still shows the names you typed when the forecast tables fail to load.
    names = {"teams": sorted(tables["teams"]),
             "champions": sorted({name for table in tables["league"]["picks"] for name in table})}
    for name, value in {"tables": {**tables, "through": through}, "replays": replays, "scores": scores,
                        "names": names}.items():
        (out / f"{name}.json").write_text(json.dumps(value, separators=(",", ":"), ensure_ascii=False))
    print(len(tables["teams"]), "teams", len(replays), "series through", through)


if __name__ == "__main__":
    main()
