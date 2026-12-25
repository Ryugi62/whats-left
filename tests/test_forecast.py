from datetime import datetime, timedelta

import pytest

from whatsleft.domain.forecast import Params, Tables, forecast
from whatsleft.domain.game import Game

ROLES = 5
START = datetime(2026, 1, 1)


def game(day, top_a, n=1, series=None, bans_b=(), teams=("A", "B")):
    a = (top_a, "J1", "M1", "B1", "S1")
    b = ("T9", "J9", "M9", "B9", "S9")
    return Game(series or f"s{day}", n, START + timedelta(days=day), "T", teams, (a, b), ((), tuple(bans_b)), teams[0])


def tables(entries, params=Params()):
    t = Tables(params)
    for g, used in entries:
        t.add(g, used)
    return t


def test_used_champion_is_zero_and_role_sums_to_one():
    t = tables([(game(0, "X"), set()), (game(1, "Y"), set())])
    p = forecast(t, "A", 0, used={"X"})
    assert "X" not in p
    assert sum(p.values()) == pytest.approx(1)


def test_chance_to_pick_counts_only_games_where_it_was_available():
    entries = []
    for i in range(4):
        entries.append((game(i * 2, "X"), set()))
        entries.append((game(i * 2 + 1, "Y"), {"X"}))
    p = forecast(tables(entries, Params(team_half_life=1e9)), "A", 0, used=set())
    assert p["X"] > p["Y"]


def test_no_history_equals_league_rate():
    t = tables([(game(0, "X"), set()), (game(1, "X"), set()), (game(2, "Y"), set())], Params(sharpness=1))
    p = forecast(t, "Newcomer", 0, used=set())
    assert p["X"] > p["Y"] > 0
    assert p == pytest.approx(forecast(t, "Other newcomer", 0, used=set()))


def test_ban_moves_probability_to_what_is_left():
    t = tables([(game(0, "X"), set()), (game(1, "Y"), set())])
    before = forecast(t, "A", 0, used=set())
    after = forecast(t, "A", 0, used=set(), banned={"X"})
    assert "X" not in after
    assert after["Y"] > before["Y"]
    assert sum(after.values()) == pytest.approx(1)
