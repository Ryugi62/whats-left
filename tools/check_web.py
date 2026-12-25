"""Open the real page in a browser, walk the states, and fail on an error or on text running off screen.

    python3 -m http.server 8731 --directory web &
    python3 tools/check_web.py http://localhost:8731/
"""
import os
import pathlib
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]
STATES = [("start", "", "next"), ("empty", "empty", "next"), ("ban", "ban", "next"), ("twice", "twice", "next"),
          ("game5", "game5", "next"), ("few", "few", "next"), ("broken", "broken", "next"),
          ("partial", "partial", "next"), ("past", "", "past"), ("right", "", "right")]
SIZES = [(1280, 800), (390, 844), (320, 720)]
OVERFLOW = """() => [document.documentElement.scrollWidth - innerWidth,
 [...document.querySelectorAll("#app *")].filter(e => e.children.length == 0 && e.offsetParent && !e.closest(".sr")
   && e.tagName != "OPTION" && e.scrollWidth > e.clientWidth + 1 && getComputedStyle(e).display != "inline")
   .map(e => e.className + ":" + e.textContent.slice(0, 40)).slice(0, 4)]"""


def main(base, shots=None):
    bad = []
    with sync_playwright() as play:
        browser = getattr(play, os.environ.get("ENGINE", "chromium")).launch()
        for width, height in SIZES:
            for theme in ("dark", "light"):
                for name, state, page in STATES:
                    tab = browser.new_page(viewport={"width": width, "height": height},
                                           device_scale_factor=1 if width > 500 else 2)
                    problems = []
                    tab.on("pageerror", lambda e: problems.append(f"script: {e}"))
                    tab.on("console", lambda m: m.type == "error" and problems.append(f"console: {m.text}"))
                    tab.on("requestfailed", lambda r: problems.append(f"request: {r.url}"))
                    tab.goto(f"{base}?state={state}&theme={theme}#{page}", wait_until="networkidle")
                    tab.wait_for_timeout(200)
                    body = tab.inner_text("#app")
                    if name == "broken":
                        if "did not load" not in body:
                            problems.append("broken state shows no warning")
                    elif len(body) < 400 or "%" not in body:
                        problems.append(f"page looks empty: {body[:80]!r}")
                    wide, cut = tab.evaluate(OVERFLOW)
                    if wide > 0:
                        problems.append(f"page is {wide}px wider than the window")
                    if cut:
                        problems.append(f"text cut off: {cut}")
                    if shots:
                        tab.screenshot(path=str(ROOT / shots / f"{name}-{width}-{theme}.png"), full_page=True)
                    if problems:
                        bad.append((name, width, theme, problems))
                        print(name, width, theme, *problems, sep=" | ")
                    tab.close()
        flow(browser, base, bad)
        review(browser, base, bad)
        waiting(browser, base, bad)
        early(browser, base, bad)
        keyboard(browser, base, bad)
        browser.close()
    print(f"{len(STATES) * len(SIZES) * 2} views checked,", "all clean" if not bad else f"{len(bad)} with problems")
    return 1 if bad else 0


def flow(browser, base, bad):
    """Type a champion, ban one, undo it, and move between the three pages."""
    tab = browser.new_page(viewport={"width": 1280, "height": 900})
    problems = []
    tab.on("pageerror", lambda e: problems.append(f"script: {e}"))
    tab.goto(f"{base}?state=empty", wait_until="networkidle")
    tab.fill("#type", "ori")
    tab.press("#type", "Enter")
    if "Orianna" not in tab.inner_text(".gone"):
        problems.append("typing a champion did not put it in the gone list")
    first = tab.inner_text(".pick .n")
    tab.click(".role .pick")
    if "banned" not in tab.inner_text(".role"):
        problems.append("pressing a champion did not ban it")
    if "known" not in tab.inner_text(".bans"):
        problems.append("ban banner does not say the track record is from games with bans known")
    tab.click("[data-unban]")
    if tab.inner_text(".pick .n") != first or "banned" in tab.inner_text(".role"):
        problems.append("undo did not put the ban back")
    for page, mark in (("#past", "picks were in our top 3"), ("#right", "last two weeks"), ("#next", "likeliest")):
        tab.click(f'.nav a[href="{page}"]')
        tab.wait_for_timeout(150)
        if mark not in tab.inner_text("#app"):
            problems.append(f"{page} did not show {mark!r}")
    if problems:
        bad.append(("flow", 1280, "dark", problems))
        print("flow", *problems, sep=" | ")
    tab.close()


def review(browser, base, bad):
    """The four things review stopped on 12/25, each walked the way the reviewer walked it."""
    problems = []
    pct = lambda p: f"{round(p * 100)}%"
    tab = browser.new_page(viewport={"width": 1280, "height": 900})
    tab.on("pageerror", lambda e: problems.append(f"script: {e}"))
    tab.goto(f"{base}?state=game5", wait_until="networkidle")
    scores = tab.evaluate("fetch('data/scores.json').then(r => r.json())")
    tab.click('.pick[data-ban="Syndra"]') if tab.locator('.pick[data-ban="Syndra"]').count() else tab.click(".role .pick")
    tab.wait_for_timeout(150)
    one = scores["test_by_bans"]["1"]["by_game"]["5"]
    counts = {b["claims"] for b in one["bins"]}
    said = tab.inner_text(".call p")
    shown = [int(x.replace(",", "")) for x in __import__("re").findall(r"out of ([\d,]+)", said)]
    if shown and shown[0] not in counts:
        problems.append(f"one ban: call quotes {shown[0]} calls, not from the one-ban record {sorted(counts)}")
    if "only the first ban known" not in tab.inner_text(".bans"):
        problems.append("ban banner does not say the record is for one ban known")
    games = [tab.inner_text(f'[data-game="{g}"] small') for g in range(1, 6)]
    want = [pct(scores["test_by_bans"]["1"]["by_game"][str(g)]["top3"]) for g in range(1, 6)]
    if games != want:
        problems.append(f"game buttons show {games} with one ban, want {want}")
    tab.goto(f"{base}", wait_until="networkidle")
    tab.click('[data-game="2"]')
    tab.fill("#type", "Azir")
    tab.press("#type", "Enter")
    body = tab.inner_text("#app")
    if "11 of 10" in body or "-1 to go" in body:
        problems.append("a full game took an eleventh champion")
    tab.goto(f"{base}?state=empty", wait_until="networkidle")
    for n in ("Azir", "Azir"):
        tab.fill("#type", n)
        tab.press("#type", "Enter")
    if tab.inner_text(".gone").count("Azir") != 1:
        problems.append("the same champion went in twice")
    tab.close()
    tab = browser.new_page(viewport={"width": 1280, "height": 900})
    tab.on("pageerror", lambda e: problems.append(f"script: {e}"))
    tab.route("**/data/tables.json", lambda r: r.abort())
    tab.goto(f"{base}?theme=dark", wait_until="load")
    tab.wait_for_selector(".broke")
    for n in ("Azir", "Bard", "Syndra"):
        tab.fill("#type", n)
        tab.press("#type", "Enter")
    tab.unroute("**/data/tables.json")
    tab.click("[data-retry]")
    tab.wait_for_selector(".call", timeout=5000)
    names = tab.inner_text(".gone")
    if not all(n in names for n in ("Azir", "Bard", "Syndra")):
        problems.append(f"Try again lost the typed names: {names!r}")
    tab.close()
    # Smaller things from the same review: shorthand, pasted lines, the eleventh ban, a refresh.
    tab = browser.new_page(viewport={"width": 1280, "height": 900})
    tab.on("pageerror", lambda e: problems.append(f"script: {e}"))
    tab.goto(f"{base}?theme=dark", wait_until="networkidle")
    tab.click("[data-clear]")
    tab.fill("#type", "j4")
    if "Jarvan IV" not in tab.inner_text("#list"):
        problems.append("j4 does not find Jarvan IV")
    tab.fill("#type", "")
    tab.evaluate("""() => { const i = document.querySelector('#type'), d = new DataTransfer();
      d.setData('text/plain', 'Azir\\nBard\\nNotAChamp\\nAzir'); i.dispatchEvent(new ClipboardEvent('paste', { clipboardData: d, bubbles: true })); }""")
    msg = tab.inner_text(".msg")
    if "2 champions added" not in msg or "NotAChamp" not in msg or "already" not in msg:
        problems.append(f"pasting lines: {msg!r}")
    tab.reload(wait_until="networkidle")
    if "Bard" not in tab.inner_text(".gone"):
        problems.append("a refresh lost the typed names")
    for _ in range(11):
        tab.click(".role .pick")
    if "ten bans" not in tab.inner_text(".msg"):
        problems.append("the eleventh ban says nothing")
    tab.close()
    if problems:
        bad.append(("review", 1280, "dark", problems))
        print("review", *problems, sep=" | ")


def keyboard(browser, base, bad):
    """A phone keyboard leaves 423 px in sight (SPEC A9): the names under the field must fit in it.
    The keyboard is faked by shrinking visualViewport; the real one was checked in Android Chrome."""
    for state in ("empty", "example"):
        problems = []
        tab = browser.new_page(viewport={"width": 412, "height": 785}, has_touch=True)
        tab.on("pageerror", lambda e: problems.append(f"script: {e}"))
        tab.add_init_script("Object.defineProperty(VisualViewport.prototype, 'height', { get: () => 423 })")
        tab.goto(base, wait_until="networkidle")
        if state == "empty":
            tab.click("[data-clear]")
        tab.wait_for_timeout(600)
        tab.evaluate("scrollTo(0, 0)")  # where the browser leaves the page when it scrolls over ours
        tab.focus("#type")
        tab.keyboard.type("a")
        tab.wait_for_timeout(600)
        top, end, names = tab.evaluate("""() => [document.querySelector('#type').getBoundingClientRect().top,
          document.querySelector('#list').getBoundingClientRect().bottom, document.querySelectorAll('#list li').length]""")
        if top < 0 or end > 423 or names != 6:
            problems.append(f"{names} names end at {end:.0f}, field at {top:.0f}, keyboard starts at 423")
        tab.close()
        if problems:
            bad.append(("keyboard", 412, state, problems))
            print("keyboard", state, *problems, sep=" | ")


def waiting(browser, base, bad):
    """Hold the tables back like a slow network (SPEC A8): the frame shows at once, then the forecast or the warning."""
    for width, height in SIZES:
        for theme in ("dark", "light"):
            problems, held = [], []
            tab = browser.new_page(viewport={"width": width, "height": height})
            tab.on("pageerror", lambda e: problems.append(f"script: {e}"))
            tab.add_init_script(f"""localStorage.whatsleft ??= JSON.stringify({{theme: "{theme}"}})""")
            tab.route(lambda url: any(f"data/{n}.json" in url for n in ("tables", "replays", "scores")), lambda r: held.append(r))
            tab.goto(base, wait_until="domcontentloaded")
            tab.wait_for_timeout(800)
            seen = lambda: tab.evaluate("document.documentElement.dataset.theme")
            body = tab.inner_text("#app")
            if "Loading 1,682 pro games" not in body:
                problems.append(f"nothing says the tables are loading: {body[:60]!r}")
            if seen() != theme:
                problems.append(f"saved theme {theme} not used while loading")
            if tab.evaluate(OVERFLOW)[0] > 0:
                problems.append("loading frame is wider than the window")
            other = "light" if theme == "dark" else "dark"
            tab.click(".theme")
            if seen() != other:
                problems.append("theme button does nothing while loading")
            tab.wait_for_timeout(7800)
            if "Still loading" not in tab.inner_text("#app"):
                problems.append("no second message after 8 seconds")
            for r in held:
                r.continue_()
            try:
                tab.wait_for_selector(".pick", timeout=15000)
            except Exception:
                problems.append("forecast did not replace the loading frame")
            if tab.locator(".wait").count() or seen() != other:
                problems.append("loading frame or the old theme is still there after the tables arrived")
            tab.click(".theme")
            if seen() != theme:
                problems.append("theme button broken after loading")
            tab.close()
            if problems:
                bad.append(("waiting", width, theme, problems))
                print("waiting", width, theme, *problems, sep=" | ")


def early(browser, base, bad):
    """The seconds between the frame and the program (SPEC A10), and Try again after the names were lost too (SPEC A11)."""
    for width, height in SIZES:
        for lost in ("app.js", "forecast.js", "data"):
            problems, held = [], []
            tab = browser.new_page(viewport={"width": width, "height": height})
            tab.on("pageerror", lambda e: problems.append(f"script: {e}"))
            here = lambda url: f"/{lost}" in url
            tab.route(here, (lambda r: r.abort()) if lost == "data" else (lambda r: held.append(r)))
            tab.goto(base, wait_until="commit")
            seen = lambda: tab.evaluate("document.documentElement.dataset.theme")
            if lost != "data":
                tab.wait_for_selector(".wait")
                was = seen()
                tab.click(".theme")
                if seen() == was:
                    problems.append("theme button does nothing before the program arrives")
                chosen = seen()
                tab.wait_for_timeout(300)
                for r in held:
                    r.abort()
                tab.unroute(here)
                tab.route(here, lambda r: r.abort())
            try:
                tab.wait_for_selector(".broke", timeout=4000)
                if tab.locator(".wait").count():
                    problems.append("still says loading next to the warning")
                if tab.evaluate(OVERFLOW)[0] > 0:
                    problems.append("warning is wider than the window")
                tab.click("[data-retry]")
                tab.wait_for_timeout(500)
                if tab.inner_text("[data-retry]") != "Try again" or tab.locator("[data-retry]").is_disabled():
                    problems.append("Try again cannot be pressed a second time")
                tab.unroute(here)
                tab.click("[data-retry]")
                tab.wait_for_selector(".pick", timeout=8000)
                if lost != "data" and seen() != chosen:
                    problems.append("the theme chosen early was lost")
                if tab.locator("#team option").count() < 20 or not tab.input_value("#team"):
                    problems.append(f"{tab.locator('#team option').count()} teams, chosen {tab.input_value('#team')!r}")
                tab.fill("#type", "azi")
                if "Azir" not in tab.inner_text("#list"):
                    problems.append("azi does not find Azir")
            except Exception as e:
                problems.append(f"no way back: {str(e)[:90]!r}")
            tab.close()
            if problems:
                bad.append(("early", width, lost, problems))
                print("early", width, lost, *problems, sep=" | ")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8731/",
                  sys.argv[2] if len(sys.argv) > 2 else None))
