# Build log: which tool did what
Written as we go. Nothing here is filled in before it happens.

| Date | Step | Tool | What came out |
|---|---|---|---|
| 2026-12-25 | Spec, tests, forecast rule, backtest | Claude Code | 9 tests |
| 2026-12-25 | Inspections without a window (`tools/pycharm_inspect.py`) | PyCharm 2026.3.2 | Flagged shadowed names and loosely typed reports. Names fixed, three type notes left. Hung on 2 of 6 runs, so the script stops after 120 seconds |
| 2026-12-25 | Two forecasts looked alike, so we tested the league alone | Claude Code | The league beats the opponent's own sheet. A "champions both teams want" feature was removed because it mostly echoed the league |
| 2026-12-25 | Whole-repository review (`reports/junie-review.md`) | Junie CLI 26.9.7 | 8 findings with file, line and a way to reproduce, plus a leakage audit of the replay, tuning and scoring (clean). We checked each one: 2 cannot happen with today's data (an empty role, a 100% forecast) but were guarded anyway, 1 was a real mismatch with Python (team names like `toString`), 5 were accessibility and robustness fixes |
| 2026-12-25 | Fix the 8 findings on a separate branch | Junie CLI 26.9.7 | Changes in `web/app.js`, `web/forecast.js`, `web/index.html`, `web/look.css` with no visible change. Of its new tests, the prototype-key test fails before and passes after; three others ran copies of the code instead of the page, so we removed them and relied on the 60-view page check in both engines |
| 2026-12-25 | Project rules for later agents (`.junie/guidelines.md`) | Junie CLI 26.9.7 | 20 lines: earlier games only, Python and browser forecasts equal, no GRID data or Riot art in the repository, how to run the tests and page checks |
| 2026-12-25 | Demo video (`docs/record_live_run.py`, `docs/build_video.py`) | Claude Code | One uncut recording of the live page with captions under it, then the measured numbers |

## What we learned about working with Junie
- Asked to review, Junie's `--review` flag looks only at uncommitted changes. For a whole repository we gave it a normal task and asked it to write the findings to a file and change nothing else.
- Its findings were specific enough to check in minutes. Two of eight were real only in theory; saying which is our job, so we measured the smallest champion pool (52) before calling it.
- Tests it writes need the same review as code: three of its tests rebuilt the function inside the test, so they could never fail.
