"""Tune on 2025, score 2026 once, write reports/scores.json.  python -m whatsleft.adapters.evaluate"""
import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from whatsleft.adapters.leaguepedia import load
from whatsleft.application import backtest as b
from whatsleft.application.tune import tune

ROOT = Path(__file__).parents[3]
TUNE_FROM = datetime(2025, 4, 1, tzinfo=timezone.utc)
TEST_FROM = datetime(2026, 1, 1, tzinfo=timezone.utc)


def summary(rows) -> dict[str, Any]:
    out: dict[str, Any] = {"forecasts": len(rows), "series": len({r.series for r in rows})}
    for m in b.METHODS:
        bins = b.reliability(rows, m)
        out[m] = {"top1": b.hit_rate(rows, m, 1), "top3": b.hit_rate(rows, m, 3), "brier": b.brier(rows, m),
                  "gap": b.gap(bins), "bins": bins}
    out["lead_over_crossed_out_top3"] = b.lead_interval(rows, "forecast", "crossed_out")
    out["lead_over_league_top3"] = b.lead_interval(rows, "forecast", "league")
    out["league_over_crossed_out_top3"] = b.lead_interval(rows, "league", "crossed_out")
    out["lead_over_sheet_top3"] = b.lead_interval(rows, "forecast", "sheet")
    return out


def after_bans(rows, lead=True):
    """Hit rates and reliability once this game's bans are known, so the page can show a real track record."""
    out = {**{m: b.hit_rate(rows, m, 3) for m in ("crossed_out", "league", "forecast")}, "forecasts": len(rows),
           "bins": b.reliability(rows, "forecast"),
           "by_game": {n: {"forecasts": len(g), "top3": b.hit_rate(g, "forecast", 3),
                           "bins": b.reliability(g, "forecast")}
                       for n in range(1, 6) for g in [[r for r in rows if r.game_no == n]]}}
    if lead:
        out["lead"] = b.lead_interval(rows, "forecast", "crossed_out")
    return out


def main():
    games = load(ROOT / "data" / "games.json.gz")
    params, loss, history = tune(games, TUNE_FROM, TEST_FROM)
    test = b.run(games, params, TEST_FROM)
    report: dict[str, Any] = {
        "params": asdict(params), "tuning_log_loss": loss, "settings_tried": len(history),
        "tuned_on": [str(TUNE_FROM.date()), str(TEST_FROM.date())],
        "test": summary(test),
        "test_by_game": {n: summary([r for r in test if r.game_no == n]) for n in range(1, 6)},
        "test_lcs": summary([r for r in test if "LCS" in r.series]),
        "test_c9_opponents": None,
        "test_after_bans": after_bans(b.run(games, params, TEST_FROM, bans_known=True)),
        # The page has to answer for the bans you entered, not all ten: one ban known is a much weaker forecast.
        "test_by_bans": {k: after_bans(b.run(games, params, TEST_FROM, bans_known=k), lead=False) for k in range(1, 11)},
    }
    c9 = {r.series for r in test if r.team == "Cloud9"}
    report["test_c9_opponents"] = summary([r for r in test if r.series in c9 and r.team != "Cloud9"])
    (ROOT / "reports" / "scores.json").write_text(json.dumps(report, indent=1))
    return report


if __name__ == "__main__":
    result = main()
    print(result["params"], result["tuning_log_loss"], result["settings_tried"])
    groups = {"all": result["test"], "lcs": result["test_lcs"], "c9opp": result["test_c9_opponents"], **result["test_by_game"]}
    for key, s in groups.items():
        print(key, s["forecasts"], s["series"],
              *(f"{m}: {s[m]['top1']:.3f}/{s[m]['top3']:.3f} gap {s[m]['gap']:.3f} |" for m in b.METHODS),
              *(f"{name} {[round(x, 3) for x in s[name]]}" for name in
                ("lead_over_crossed_out_top3", "lead_over_league_top3", "league_over_crossed_out_top3")))
    for m in b.METHODS:
        print(m, [(x["from"], x["claims"], round(x["stated"], 2), round(x["observed"], 2))
                  for x in result["test"][m]["bins"]])
    print("bans entered, top 3:", result["test_after_bans"])
