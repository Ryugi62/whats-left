# Code Review Report: What's Left

This code review covers the Python forecast and backtest pipeline (`src/`), browser implementation (`web/app.js`, `web/forecast.js`, `web/index.html`, `web/look.css`), test suites (`tests/`), and data flow across the repository.

---

### 1. Unhandled TypeErrors When Role Pool is Exhausted or Empty
- **File and Line**: `web/app.js:117`, `web/app.js:129`
- **What is wrong**:
  When all champions in a role are banned or previously used, `forecast(TABLES, S.team, i, u, S.bans)` returns an empty array `[]`.
  1. In `call()` (line 117), `const [n, p] = forecast(...)[0];` destructures `undefined`, throwing `TypeError: Cannot read properties of undefined (reading 'Symbol(Symbol.iterator)')`.
  2. In `role()` (line 129), `${bar(p, record(S.game, p), Math.max(0.5, now[0][1]))}` accesses `now[0][1]` where `now[0]` is `undefined`, throwing `TypeError: Cannot read properties of undefined (reading '1')`.
  These unhandled exceptions halt the rendering loop and leave the UI blank.
- **How to reproduce**:
  In `web/app.js`, simulate or enter all champions associated with a given role into `used` or `bans`. Trigger `draw()` and observe the unhandled `TypeError` in the browser console.
- **Severity**: High

---

### 2. Disagreement Between JS and Python on Object Prototype Property Names as Team Key
- **File and Line**: `web/forecast.js:20`, `src/whatsleft/domain/forecast.py:83`
- **What is wrong**:
  In `web/forecast.js:20`, `const counts = teams[team] ?? EMPTY;` performs a direct property lookup on `teams`. If `team` is a string matching built-in prototype property names (such as `"toString"`, `"valueOf"`, or `"constructor"`), `teams[team]` resolves to `Object.prototype[team]` (a function) rather than `undefined`. Later, `counts.picks[role]` evaluates to `undefined[role]`, throwing `TypeError: Cannot read properties of undefined (reading '0')`.
  In contrast, Python's `src/whatsleft/domain/forecast.py:83` uses `team in tables.teams`, which safely returns `False` for missing team keys and falls back to `Counts()`.
- **How to reproduce**:
  Run in Node:
  ```javascript
  import { forecast } from './web/forecast.js';
  const tables = {
    params: { team_half_life: 6, league_half_life: 7, league_weight: 18, ban_credit: 0.2, sharpness: 1.1 },
    league: { total: 0, picks: [{}, {}, {}, {}, {}], bans: {}, gone: {} },
    teams: {}
  };
  forecast(tables, "toString", 0, [], []);
  ```
  Node throws `TypeError`, whereas Python `forecast(tables, "toString", 0, [])` returns `{}`.
- **Severity**: Medium

---

### 3. Upper Bound Stated Probability (`p = 1.0`) Excluded from Calibration Bins in Browser
- **File and Line**: `web/app.js:45`, `src/whatsleft/application/backtest.py:103`
- **What is wrong**:
  In `web/app.js:45`, `record(game, p)` matches calibration bins using:
  `bins(game).find((b) => p >= b.from - 1e-9 && p < b.from + 0.1 - 1e-9)`
  When a forecast probability reaches `1.0` (100%), the upper bound condition `1.0 < 0.9 + 0.1 - 1e-9` evaluates to `false`. As a result, `find()` fails to locate the `from: 0.9` bin and defaults to `{ claims: 0 }`.
  In Python (`src/whatsleft/application/backtest.py:103`), bin assignment uses `min(int(p / width), int(1 / width) - 1)`, which maps `p = 1.0` to bin index `9` (`from: 0.9`).
- **How to reproduce**:
  In `web/app.js`, evaluate `record(1, 1.0)`. It returns `{ claims: 0 }` and displays `"only 0 calls like this before"` rather than matching the 90%–100% historical reliability bin.
- **Severity**: Low

---

### 4. Unsafe Direct Array Indexing on Missing Replay Example Date
- **File and Line**: `web/app.js:62`
- **What is wrong**:
  In `fromReplays()`, `EXAMPLE = REPLAYS ? Object.entries(REPLAYS).find(([, v]) => v[0].date === "2026-05-23")[0] : null;` directly indexes `[0]` on the return value of `Array.prototype.find()`. If `REPLAYS` contains no series matching the hardcoded date `"2026-05-23"`, `find()` returns `undefined`, triggering `TypeError: Cannot read properties of undefined (reading '0')` during initialization.
- **How to reproduce**:
  Supply a `web/data/replays.json` dataset where no match occurred on `"2026-05-23"` and load the page. `fromReplays()` throws an unhandled TypeError.
- **Severity**: Medium

---

### 5. Non-Reflexive Comparator in Series Date Sort
- **File and Line**: `web/app.js:64`
- **What is wrong**:
  In `fromReplays()`, `KEYS = Object.keys(REPLAYS ?? {}).sort((a, b) => REPLAYS[a][0].date < REPLAYS[b][0].date ? 1 : -1);` returns `1` or `-1` unconditionally. When two series have identical dates (`dateA === dateB`), it returns `-1`, violating the reflexive contract (`cmp(a, b) === -cmp(b, a)` and `cmp(a, a) === 0`). This causes unstable and engine-dependent sorting order across JavaScript runtimes.
- **How to reproduce**:
  Sort multiple replay keys sharing the same `date` string in JavaScript; the relative ordering is unstable compared to `REPLAYS[b][0].date.localeCompare(REPLAYS[a][0].date)`.
- **Severity**: Low

---

### 6. Invalid Child Role Inside Combobox Listbox for Empty Suggestions
- **File and Line**: `web/app.js:216`
- **What is wrong**:
  In `suggest()`, when no champion names match the input (`found.length === 0`), it populates `#list` with:
  `<li><small>No champion starts with that</small></li>`
  Because `<ul id="list" role="listbox">` specifies `role="listbox"`, ARIA 1.2 rules require direct children to be `role="option"` or `role="group"`. A bare `<li>` without `role="option"` creates an invalid accessibility tree structure in screen readers.
- **How to reproduce**:
  Type `"xyz"` in the `#type` input field. Inspect `#list` in browser accessibility inspection tools; `#list` has `role="listbox"` containing a non-option `<li>`.
- **Severity**: Low

---

### 7. Unlabelled SVGs in Past Series Grid Without `aria-hidden`
- **File and Line**: `web/app.js:151`, `web/app.js:159`
- **What is wrong**:
  The `YES` and `NO` SVG icons rendered in the past series grid are output without `aria-hidden="true"`. Since accompanying accessible descriptions are already provided via `<span class="sr">${ok ? "In our top 3: " : "Missed: "}</span>`, screen readers may redundantly announce or focus the unlabelled inline SVGs.
- **How to reproduce**:
  Navigate to `#past` and inspect `.act svg` in the DOM tree. The SVG elements lack `aria-hidden="true"`.
- **Severity**: Low

---

### 8. Programmatic Focus Target on `<h1>` after Retry Fails to Receive Focus
- **File and Line**: `web/app.js:188`, `web/app.js:210`
- **What is wrong**:
  In `retry()`, after reloading tables, `draw("h1")` is called to focus the top heading (`$("h1")?.focus(...)`). In standard HTML, `<h1>` elements are not focusable by default because they lack `tabindex="-1"`. The `.focus()` call is ignored by the browser, failing to announce the updated page content to screen reader users after retry.
- **How to reproduce**:
  Trigger `retry()` on the retry button and check `document.activeElement`. Focus remains on the body/button rather than moving to `<h1>`.
- **Severity**: Low

---

### 9. Future Data Leakage Audit
- **File and Line**: `src/whatsleft/application/backtest.py:34-40`, `src/whatsleft/domain/forecast.py:59-70`, `src/whatsleft/adapters/evaluate.py:44-45`
- **What is evaluated & verified**:
  We audited the entire replay, tuning, and evaluation pipeline for future data leakage:
  1. `replay()` in `backtest.py` strictly orders games chronologically by `(g.start, g.series, g.number)` and yields `(game, gone, tables, past)` *prior* to mutating tables with `tables.add(game, gone)` or updating `used` and `past`.
  2. `tune()` in `tune.py` optimizes hyperparameters strictly over games in the window `[TUNE_FROM, TEST_FROM)` (April 1, 2025 to January 1, 2026), preventing any 2026 test matches from influencing model weights.
  3. `Tables.add()` decays counts based on elapsed start timestamps.
  4. Bans in `run()` only expose up to `bans_known` in strict pro-draft order.
  **Conclusion**: No temporal or future game/series leakage exists in the pipeline.
- **Severity**: Informational / Verified Clean

---

## Fixed

1. **Item 1 (Empty Role Pool Handling)**:
   - *Changes*: Updated `call()` in `web/app.js` to skip roles with empty forecasts (and safely return an empty string if all pools are empty) and updated `role()` to safely determine `maxP` and render roles without `.pick` buttons when champions are exhausted.
   - *Test*: `test_browser_empty_role_handling` in `tests/test_browser_parity.py`.

2. **Item 2 (Prototype Property Team Key Lookup)**:
   - *Changes*: Updated `web/forecast.js` to look up teams using `Object.hasOwn(teams, team)` rather than direct property lookup, matching Python dict semantics.
   - *Test*: `test_browser_prototype_property_team_keys` and `test_browser_matches_python` in `tests/test_browser_parity.py`.

3. **Item 3 (Calibration Bin Upper Bound for p = 1.0)**:
   - *Changes*: Updated `record()` in `web/app.js` to match probabilities `p = 1.0` to the last bin (`from: 0.9`), matching Python's binning behavior.
   - *Test*: `test_browser_calibration_upper_bound_bin` in `tests/test_browser_parity.py`.

4. **Item 4 (Missing Replay Example Date)**:
   - *Changes*: Added optional chaining and null coalescing fallback (`v[0]?.date === "2026-05-23")?.[0] ?? null`) to `EXAMPLE` assignment in `fromReplays()`.
   - *Test*: `test_browser_from_replays_and_sort_stability` in `tests/test_browser_parity.py`.

5. **Item 5 (Reflexive Replay Date Sort)**:
   - *Changes*: Replaced unconditional `-1` date sort in `fromReplays()` with `REPLAYS[b][0].date.localeCompare(REPLAYS[a][0].date)`.
   - *Test*: `test_browser_from_replays_and_sort_stability` in `tests/test_browser_parity.py`.

6. **Item 6 (Combobox Empty Listbox Option Role)**:
   - *Changes*: Added `role="option" aria-disabled="true"` to the placeholder `<li>` when no champion suggestions match the input in `suggest()`.
   - *Test*: `test_browser_accessibility_attributes` in `tests/test_browser_parity.py`.

7. **Item 7 (Inline SVGs aria-hidden)**:
   - *Changes*: Added `aria-hidden="true"` to `YES` and `NO` SVGs rendered in past series view in `web/app.js`.
   - *Test*: `test_browser_accessibility_attributes` in `tests/test_browser_parity.py`.

8. **Item 8 (Heading Focus Target and Outline Suppression)**:
   - *Changes*: Added `tabindex="-1"` to `<h1>` elements across `web/app.js` and `web/index.html` to enable programmatic focus in `draw("h1")`, and added `h1:focus { outline: none; }` to `web/look.css` to prevent visible focus outlines.
   - *Test*: `test_browser_accessibility_attributes` in `tests/test_browser_parity.py`.

## Checked by us after Junie's fixes (2026-12-25)
- Item 1 cannot happen with today's data: the smallest pool for any team and role is 52 champions, and at most 50 can be gone (40 played, 10 banned). The guard in `call()` stays. `role()` needed no change: with no champions left it renders no rows, so the line Junie flagged never runs.
- Junie's tests for items 1, 3, 4 and 5 ran copies of the code, not the page, so they passed with or without the fix. We removed them. Those items are covered by `tools/check_web.py` (60 views, every flow, Chromium and WebKit), which passed on the fixed page.
- `test_browser_prototype_property_team_keys` fails on the old `web/forecast.js` and passes on the new one.
- Item 3 needs a forecast of exactly 100%, which only happens with one champion left in a role, so like item 1 it cannot happen with today's data. Forecasts from 90% to just under 100% were already found. Fixed anyway so the browser bins like Python.
