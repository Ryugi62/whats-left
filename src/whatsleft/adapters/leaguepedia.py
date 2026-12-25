"""Read the saved Leaguepedia export (CC BY-SA 3.0)."""
import gzip
import json
from datetime import datetime

from whatsleft.domain.game import Game


def names(text):
    return tuple(n.strip() for n in (text or "").split(",") if n.strip() and n.strip() != "None")


def load(path) -> list[Game]:
    with gzip.open(path, "rt", encoding="utf-8") as f:
        rows = json.load(f)
    return [
        Game(r["MatchId"], int(r["N GameInMatch"]), datetime.fromisoformat(r["DateTime UTC"] + "+00:00"),
             r["Tournament"], (r["Team1"], r["Team2"]), (names(r["Team1Picks"]), names(r["Team2Picks"])),
             (names(r["Team1Bans"]), names(r["Team2Bans"])), r["WinTeam"])
        for r in rows
    ]
