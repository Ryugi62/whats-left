# Build log: which tool did what
Written as we go. Nothing here is filled in before it happens.

| Date | Step | Tool | What came out |
|---|---|---|---|
| 2026-12-25 | Spec, tests, forecast rule, backtest | Claude Code | 9 tests |
| 2026-12-25 | Inspections without a window (`tools/pycharm_inspect.py`) | PyCharm 2026.3.2 | Flagged shadowed names and loosely typed reports. Names fixed, three type notes left. Hung on 2 of 6 runs, so the script stops after 120 seconds |
| 2026-12-25 | Two forecasts looked alike, so we tested the league alone | Claude Code | The league beats the opponent's own sheet. A "champions both teams want" feature was removed because it mostly echoed the league |
