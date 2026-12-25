"""Open the real page in a browser, walk the states, and fail on an error or on text running off screen.

    python3 -m http.server 8731 --directory web &
    python3 tools/check_web.py http://localhost:8731/
"""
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
        browser = play.chromium.launch()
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
    if "bans known" not in tab.inner_text(".bans"):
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


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "http://localhost:8731/",
                  sys.argv[2] if len(sys.argv) > 2 else None))
