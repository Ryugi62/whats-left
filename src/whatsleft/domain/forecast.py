"""Recompute what a team is likely to pick from the champions that are left.

rate(champion) = (team picks + ban credit + league_weight * league rate)
                 / (team games in which it was available + league_weight)

Only games in which the champion had not been used yet count as a chance to pick it.
Used and banned champions are removed and each role is rescaled to 1.
"""
from collections import defaultdict
from dataclasses import dataclass

from .game import ROLES, Game


@dataclass(frozen=True)
class Params:
    team_half_life: float = 20.0  # in games
    league_half_life: float = 30.0  # in days
    league_weight: float = 5.0  # league rate counts as this many team games
    ban_credit: float = 0.25  # a ban against the team counts as this part of a pick
    sharpness: float = 1.0  # exponent before rescaling


class Counts:
    """Decayed counts of picks, bans received and games in which a champion was gone."""

    def __init__(self):
        self.picks = [defaultdict(float) for _ in ROLES]
        self.bans = defaultdict(float)
        self.gone = defaultdict(float)
        self.total = 0.0

    def scale(self, factor):
        self.total *= factor
        for table in (*self.picks, self.bans, self.gone):
            for name in table:
                table[name] *= factor

    def add(self, picks, bans, used, weight=1.0):
        self.total += weight
        for role, name in enumerate(picks):
            self.picks[role][name] += weight
        for name in bans:
            self.bans[name] += weight
        for name in used:
            self.gone[name] += weight

    def chances(self, name):
        return self.total - self.gone[name] if name in self.gone else self.total


class Tables:
    def __init__(self, params: Params):
        self.params = params
        self.teams: dict[str, Counts] = {}
        self.league = Counts()
        self.league_day = None

    def add(self, game: Game, used: set[str]):
        """Record a finished game. `used` holds champions gone before it started."""
        day = game.start.timestamp() / 86400
        if self.league_day is not None:
            self.league.scale(0.5 ** ((day - self.league_day) / self.params.league_half_life))
        self.league_day = day
        for side, name in enumerate(game.teams):
            team = self.teams.setdefault(name, Counts())
            team.scale(0.5 ** (1 / self.params.team_half_life))
            team.add(game.picks[side], game.bans[1 - side], used)
            self.league.add(game.picks[side], game.bans[1 - side], used)

    def league_rate(self, role, name):
        chances = self.league.chances(name)
        return self.league.picks[role].get(name, 0.0) / chances if chances > 1e-9 else 0.0

    def role_share(self, role, name):
        everywhere = sum(table.get(name, 0.0) for table in self.league.picks)
        return self.league.picks[role].get(name, 0.0) / everywhere if everywhere > 0 else 0.0


def forecast(tables: Tables, team: str | None, role: int, used, banned=()) -> dict[str, float]:
    """Probability of each champion that is left. With no team, the league as a whole."""
    p = tables.params
    counts = tables.teams[team] if team in tables.teams else Counts()
    taken = set(used) | set(banned)
    scores = {}
    for name in sorted(set(tables.league.picks[role]) | set(counts.picks[role])):
        if name in taken:
            continue
        evidence = counts.picks[role].get(name, 0.0)
        evidence += p.ban_credit * counts.bans.get(name, 0.0) * tables.role_share(role, name)
        evidence += p.league_weight * tables.league_rate(role, name)
        rate = evidence / (counts.chances(name) + p.league_weight)
        if rate > 0:
            scores[name] = rate ** p.sharpness
    total = sum(scores.values())
    return {name: score / total for name, score in scores.items()} if total else {}
