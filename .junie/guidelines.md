# Project Guidelines

## Core Rules
- **Temporal integrity**: Every forecast may only use games that started earlier.
- **Python / JS parity**: `web/forecast.js` must stay equal to `src/whatsleft/domain/forecast.py` (verified by `tests/test_browser_parity.py`).
- **No data leaks**: Official GRID data must never be committed.
- **No Riot assets**: No Riot artwork, logos, or champion images; champion names must be text only.
- **README numbers**: Numbers in `README.md` come directly from `reports/scores.json` and are never typed from memory.

## Running Tests and Checks
- **Automated tests**:
  ```sh
  pytest
  ```
- **Page checks** (run on both `chromium` and `webkit` engines):
  ```sh
  python -m http.server 8731 --directory web &
  ENGINE=chromium python tools/check_web.py http://localhost:8731/
  ENGINE=webkit python tools/check_web.py http://localhost:8731/
  ```
