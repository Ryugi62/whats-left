"""A single game of a series, with picks listed top, jungle, mid, bot, support."""
from dataclasses import dataclass
from datetime import datetime

ROLES = ("Top", "Jungle", "Mid", "Bot", "Support")


@dataclass(frozen=True)
class Game:
    series: str
    number: int
    start: datetime
    tournament: str
    teams: tuple[str, str]
    picks: tuple[tuple[str, ...], tuple[str, ...]]
    bans: tuple[tuple[str, ...], tuple[str, ...]]
    winner: str

    @property
    def played(self) -> set[str]:
        return {*self.picks[0], *self.picks[1]}
