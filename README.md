# What's Left

In a fearless series, every champion played is gone for both teams. What's Left tells a coach what the opponent is likely to pick from the champions that are left, and how often forecasts like that were right.

## What we found
Every forecast below was made only from games that started earlier. Settings were chosen on 2025 games, then scored on 23,305 picks from 965 series in 2026.

| Method | Real pick was in the top 3 for its role |
|---|---|
| Opponent's last 20 games, the usual sheet | 31.0% |
| Same sheet with used champions crossed out | 39.4% |
| What the whole league picked lately, used champions removed | 45.8% |
| What's Left: league first, then the opponent's own habits | 47.8% |
| What's Left once bans are entered | 60.3% (crossed-out sheet: 47.0%) |

The league's recent picks beat the opponent's own sheet by 6.4 points (95% interval 5.6 to 7.2). The opponent's habits add 2.0 points on top (1.6 to 2.5).

## Where it is weak
- Game five: 36.1% against 33.0% for the crossed-out sheet, on 44 series. The interval (-1.1 to 8.0) includes zero, so we do not claim a lead there.
- High numbers late in a series are too confident. In games four and five, champions given 30% to 40% were picked 15% to 20% of the time.
- LCS only: the habit part adds 1.1 points and the interval includes zero.
- It does not predict who wins, and it does not know scrims, roster changes or side choice.
- The best recency settings sat at the short edge of the grid we searched. We did not widen it after seeing the 2026 score.

## Is the data right?
We compared our record with the official GRID tables supplied for the hackathon. All 1,682 official games we could check had the same ten picks and the same winner, and 1,681 had the same game number. GRID data is not stored here.

Bans change the track record too, and how much depends on how many you know. We replay 2026 once for every count from one ban to ten, taking the bans in draft order. In game 5, a stated 30% to 40% came true 15.7% of the time with only the first ban known (166 calls) and 30.9% with all ten (165 calls). The page uses the record for exactly as many bans as you entered, on the call, the bars and the game buttons.

## The page
Open `web/index.html` over HTTP (`python -m http.server 8731 --directory web`). It is plain HTML, CSS and one ES module; no build step and nothing to install. `web/forecast.js` holds the same rule as `src/whatsleft/domain/forecast.py`, and `tests/test_browser_parity.py` keeps the two equal to 1e-9. Add `?state=empty|ban|twice|game5|few|broken|partial` and `&theme=light` to open a state straight away.

Names load from `web/data/names.json` on their own, so a champion you typed stays on screen even when the forecast tables fail; that is what the broken state shows, and Try again refetches.

## Run it
```sh
python -m venv .venv && .venv/bin/pip install -e ".[dev]"
.venv/bin/pytest
.venv/bin/python -m whatsleft.adapters.evaluate   # 1 to 2 minutes (eleven replays of 2026), writes reports/scores.json
.venv/bin/python -m whatsleft.adapters.export     # writes web/data
python -m http.server 8731 --directory web &      # then walk the page in a browser:
python tools/check_web.py http://localhost:8731/  # 60 views, every state at 320, 390 and 1280, both themes
python tools/pycharm_inspect.py                   # PyCharm's inspections, no window
```

## Built with JetBrains tools
Junie reviewed the whole repository and fixed what it found (`reports/junie-review.md`, with our check of each fix); `.junie/guidelines.md` holds the rules it works by here. PyCharm runs its inspections without a window (`tools/pycharm_inspect.py`). `AI_SHOWCASE.md` logs which tool did what, step by step.

Typeface: [Archivo](https://github.com/Omnibus-Type/Archivo) by Omnibus-Type, SIL Open Font License 1.1 (`web/Archivo-OFL.txt`). Code is MIT; match data is Leaguepedia's, CC BY-SA 3.0.

What's Left isn't endorsed by Riot Games and doesn't reflect the views or opinions of Riot Games or anyone officially involved in producing or managing Riot Games properties. Riot Games, and all associated properties are trademarks or registered trademarks of Riot Games, Inc.
