"""Forecast every game from what was known before it started, then score the forecasts."""
import math
import random
from collections import defaultdict
from dataclasses import dataclass
from datetime import datetime

from whatsleft.domain.forecast import Params, Tables, forecast
from whatsleft.domain.game import ROLES, Game
from whatsleft.domain.sheet import crossed_out, sheet

METHODS = ("sheet", "crossed_out", "league", "forecast")


@dataclass(frozen=True)
class Row:
    series: str
    game_no: int
    start: datetime
    team: str
    role: int
    actual: str
    sheet: dict
    crossed_out: dict
    league: dict
    forecast: dict


def replay(games: list[Game], params: Params):
    """Yield (game, champions used before it, tables before it, past picks before it)."""
    tables = Tables(params)
    used = defaultdict(set)
    past = defaultdict(list)
    for game in sorted(games, key=lambda g: (g.start, g.series, g.number)):
        gone = set(used[game.series])
        yield game, gone, tables, past
        tables.add(game, gone)
        used[game.series] |= game.played
        for side, team in enumerate(game.teams):
            past[team].append(game.picks[side])


# Pro draft: blue, red, blue, red, blue, red, then red opens the second phase.
_ORDER = ((0, 0), (1, 0), (0, 1), (1, 1), (0, 2), (1, 2), (1, 3), (0, 3), (1, 4), (0, 4))


def draft_order(bans) -> list[str]:
    """Bans in the order they are made, so `the first k` means what a coach has seen after k bans."""
    return [bans[side][i] for side, i in _ORDER if i < len(bans[side])]


def run(games, params: Params, start: datetime, end: datetime | None = None, min_games: int = 10,
        bans_known: bool | int = False) -> list[Row]:
    """bans_known: False for none, True for all of this game's bans, a number for the first that many."""
    rows = []
    for game, gone, tables, past in replay(games, params):
        if end and game.start >= end:
            break
        if game.start < start:
            continue
        if bans_known is True:
            banned = {*game.bans[0], *game.bans[1]}
        else:
            banned = set(draft_order(game.bans)[:int(bans_known)])
        for side, team in enumerate(game.teams):
            if len(past[team]) < min_games:
                continue
            for role in range(len(ROLES)):
                table = sheet(past[team], role)
                rows.append(Row(game.series, game.number, game.start, team, role, game.picks[side][role],
                                table, crossed_out(table, gone | banned),
                                forecast(tables, None, role, gone, banned), forecast(tables, team, role, gone, banned)))
    return rows


def top(table: dict, k: int) -> list[str]:
    return [name for name, _ in sorted(table.items(), key=lambda kv: (-kv[1], kv[0]))[:k]]


def hit_rate(rows, method, k) -> float:
    return sum(r.actual in top(getattr(r, method), k) for r in rows) / len(rows)


def log_loss(rows, method="forecast", floor=0.002) -> float:
    return -sum(math.log(max(getattr(r, method).get(r.actual, 0), floor)) for r in rows) / len(rows)


def brier(rows, method) -> float:
    total = 0.0
    for r in rows:
        table = getattr(r, method)
        total += sum((p - (name == r.actual)) ** 2 for name, p in table.items())
        total += r.actual not in table
    return total / len(rows)


def reliability(rows, method, width=0.1, floor=0.05) -> list[dict]:
    """Group every stated probability of at least `floor` and compare it with what happened."""
    bins = defaultdict(lambda: [0, 0.0, 0])
    for r in rows:
        for name, p in getattr(r, method).items():
            if p >= floor:
                cell = bins[min(int(p / width), int(1 / width) - 1)]
                cell[0] += 1
                cell[1] += p
                cell[2] += name == r.actual
    return [{"from": round(b * width, 2), "claims": n, "stated": s / n, "observed": hit / n}
            for b, (n, s, hit) in sorted(bins.items())]


def gap(bins) -> float:
    claims = sum(b["claims"] for b in bins)
    return sum(b["claims"] * abs(b["stated"] - b["observed"]) for b in bins) / claims


def lead_interval(rows, better, worse, k=3, rounds=2000, seed=7) -> tuple[float, float, float]:
    """Difference in top-k hit rate with a 95% interval, resampling whole series."""
    by_series = defaultdict(lambda: [0, 0])
    for r in rows:
        cell = by_series[r.series]
        cell[0] += (r.actual in top(getattr(r, better), k)) - (r.actual in top(getattr(r, worse), k))
        cell[1] += 1
    cells = list(by_series.values())
    rng = random.Random(seed)
    draws = []
    for _ in range(rounds):
        sample = rng.choices(cells, k=len(cells))
        draws.append(sum(c[0] for c in sample) / sum(c[1] for c in sample))
    draws.sort()
    point = sum(c[0] for c in cells) / sum(c[1] for c in cells)
    return point, draws[int(rounds * 0.025)], draws[int(rounds * 0.975) - 1]
