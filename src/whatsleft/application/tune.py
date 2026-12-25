"""Choose parameters on past games by coordinate search over a fixed grid."""
from concurrent.futures import ProcessPoolExecutor
from dataclasses import asdict, replace
from functools import partial

from whatsleft.application.backtest import log_loss, run
from whatsleft.domain.forecast import Params

GRID = {
    "team_half_life": (6, 10, 15, 20, 30, 50),
    "league_half_life": (7, 14, 21, 30, 45, 60),
    "league_weight": (2, 4, 6, 9, 13, 18, 25),
    "ban_credit": (0.0, 0.1, 0.2, 0.3, 0.45, 0.6),
    "sharpness": (0.8, 0.9, 1.0, 1.1, 1.2, 1.35),
}


def loss(games, start, end, params):
    return log_loss(run(games, params, start, end))


def tune(games, start, end, sweeps=3):
    best, history = Params(), []
    score = partial(loss, games, start, end)
    with ProcessPoolExecutor() as pool:
        best_loss = score(best)
        for _ in range(sweeps):
            before = best
            for name, values in GRID.items():
                options = [replace(best, **{name: v}) for v in values]
                for option, value in zip(options, pool.map(score, options)):
                    history.append({**asdict(option), "log_loss": value})
                    if value < best_loss:
                        best, best_loss = option, value
            if best == before:
                break
    return best, best_loss, history
