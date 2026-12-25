"""The two baselines: a frequency spreadsheet, and the same sheet with used champions crossed out."""
from collections import Counter

WINDOW = 20


def sheet(past_picks: list[tuple[str, ...]], role: int) -> dict[str, float]:
    recent = past_picks[-WINDOW:]
    counts = Counter(picks[role] for picks in recent)
    return {name: count / len(recent) for name, count in counts.items()} if recent else {}


def crossed_out(table: dict[str, float], used) -> dict[str, float]:
    left = {name: value for name, value in table.items() if name not in used}
    total = sum(left.values())
    return {name: value / total for name, value in left.items()} if total else {}
