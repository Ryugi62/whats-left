import json
import shutil
import subprocess
from pathlib import Path

import pytest

from whatsleft.adapters.export import tables_json
from whatsleft.adapters.leaguepedia import load
from whatsleft.domain.forecast import Params, Tables, forecast

ROOT = Path(__file__).parents[1]
CASES = [("Cloud9", 0, [], []), ("Cloud9", 2, ["Azir", "Orianna"], ["Taliyah"]), ("FlyQuest", 4, ["Rell"], []),
         ("no such team", 1, [], []), ("toString", 0, [], []), ("valueOf", 0, [], []), ("constructor", 0, [], [])]
SCRIPT = """
import { forecast } from './web/forecast.js';
let text = ''; for await (const part of process.stdin) text += part;
const { tables, cases } = JSON.parse(text);
console.log(JSON.stringify(cases.map(c => Object.fromEntries(forecast(tables, ...c)))));
"""


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_browser_matches_python():
    params = Params(6, 7, 18, 0.2, 1.1)
    tables = Tables(params)
    for game in load(ROOT / "data" / "games.json.gz")[-800:]:
        tables.add(game, set())
    payload = json.dumps({"tables": tables_json(tables, params, ["Cloud9", "FlyQuest"]), "cases": CASES})
    done = subprocess.run(["node", "--input-type=module", "-e", SCRIPT], input=payload, cwd=ROOT,
                          capture_output=True, text=True, check=True)
    for case, browser in zip(CASES, json.loads(done.stdout)):
        python = forecast(tables, *case)
        assert browser.keys() == python.keys()
        if python:
            assert max(abs(browser[n] - python[n]) for n in python) < 1e-9


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_browser_prototype_property_team_keys():
    script = """
    import { forecast } from './web/forecast.js';
    const tables = {
      params: { team_half_life: 6, league_half_life: 7, league_weight: 18, ban_credit: 0.2, sharpness: 1.1 },
      league: { total: 0, picks: [{}, {}, {}, {}, {}], bans: {}, gone: {} },
      teams: {}
    };
    const results = ["toString", "valueOf", "constructor", "__proto__"].map(k => forecast(tables, k, 0, [], []));
    console.log(JSON.stringify(results));
    """
    done = subprocess.run(["node", "--input-type=module", "-e", script], cwd=ROOT,
                          capture_output=True, text=True, check=True)
    results = json.loads(done.stdout)
    assert results == [[], [], [], []]


@pytest.mark.skipif(not shutil.which("node"), reason="node is not installed")
def test_browser_accessibility_attributes():
    app_js = (ROOT / "web" / "app.js").read_text()
    look_css = (ROOT / "web" / "look.css").read_text()
    index_html = (ROOT / "web" / "index.html").read_text()

    # Item 6: Empty suggestion listbox role
    assert '<li role="option" aria-disabled="true"><small>No champion starts with that</small></li>' in app_js

    # Item 7: Inline SVGs aria-hidden
    assert 'const YES = `<svg aria-hidden="true"' in app_js
    assert 'NO = `<svg aria-hidden="true"' in app_js

    # Item 8: h1 tabindex="-1" and focus outline suppression
    assert '<h1 tabindex="-1">' in app_js
    assert '<h1 tabindex="-1">' in index_html
    assert 'h1:focus { outline: none; }' in look_css
