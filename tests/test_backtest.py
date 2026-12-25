from datetime import timedelta

from test_forecast import START, game

from whatsleft.application.backtest import run
from whatsleft.domain.forecast import Params


def test_later_games_do_not_change_earlier_forecasts():
    early = [game(i, "X" if i % 2 else "Y") for i in range(12)]
    late = [game(20 + i, "Z") for i in range(5)]
    short = run(early, Params(), start=START, min_games=5)
    long = run(early + late, Params(), start=START, min_games=5)
    assert short == long[: len(short)]
    assert short


def test_second_game_never_offers_first_game_champions():
    games = [game(i, "X") for i in range(8)]
    games += [game(9, "X", 1, "bo3"), game(9.1, "Y", 2, "bo3")]
    rows = run(games, Params(), start=START + timedelta(days=9), min_games=5)
    second = [r for r in rows if r.game_no == 2 and r.role == 0 and r.team == "A"]
    assert "X" not in second[0].forecast
    assert "X" not in second[0].crossed_out
    assert second[0].sheet["X"] > 0


def test_entered_bans_leave_every_table_but_the_sheet():
    games = [game(i, "X" if i % 2 else "Y") for i in range(10)] + [game(11, "Y", bans_b=("X",))]
    row = [r for r in run(games, Params(), start=START + timedelta(days=11), min_games=5, bans_known=True)
           if r.team == "A" and r.role == 0][0]
    assert "X" not in row.forecast and "X" not in row.crossed_out
    assert "X" in row.sheet
