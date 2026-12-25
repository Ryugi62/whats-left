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
         ("no such team", 1, [], [])]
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
        assert max(abs(browser[n] - python[n]) for n in python) < 1e-9
