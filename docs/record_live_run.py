"""Records one walk through the public page into docs/live-run.mp4 + docs/live-run.json.
Every frame Chromium painted is kept at its real time: nothing is cut or sped up. Needs Playwright and FFmpeg.
python3 docs/record_live_run.py            records a new walk
python3 docs/record_live_run.py <folder>   encodes frames already recorded there"""
import base64, datetime, json, pathlib, subprocess, sys, tempfile, time
D = pathlib.Path(__file__).resolve().parent
URL = "https://ryugi62.github.io/whats-left/"


def record(out):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        b = p.chromium.launch()
        c = b.new_context(viewport={"width": 1280, "height": 640}, device_scale_factor=1.5, color_scheme="dark")
        page = c.new_page(); page.goto(URL + "#next"); page.wait_for_selector(".role"); page.wait_for_timeout(600)
        cdp = c.new_cdp_session(page); frames, marks = [], []

        def keep(e):
            cdp.send("Page.screencastFrameAck", {"sessionId": e["sessionId"]})
            f = out / f"{len(frames):05d}.jpg"; f.write_bytes(base64.b64decode(e["data"])); frames.append((f.name, e["metadata"]["timestamp"]))

        def mark(k):
            marks.append((k, time.time()))

        def glide(y, ms=900):
            page.evaluate("([y, ms]) => scrollTo({top: y, behavior: 'smooth'})", [y, ms]); page.wait_for_timeout(ms)

        cdp.on("Page.screencastFrame", keep)
        cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": 1920, "maxHeight": 960})
        mark("open"); page.wait_for_timeout(7000)
        mark("trust"); glide(330); page.wait_for_timeout(6500)
        mark("ban"); page.click('[data-role="2"] [data-ban="Syndra"]'); page.wait_for_timeout(7000)
        mark("game5"); glide(0); page.click('[data-game="5"]'); page.wait_for_timeout(1200); glide(330); page.wait_for_timeout(6000)
        mark("type"); glide(0); page.click("[data-clear]"); page.wait_for_timeout(900)
        for name in ("azi", "ori", "j4", "naut"):
            page.click("#type"); page.keyboard.type(name, delay=160); page.wait_for_timeout(700); page.keyboard.press("Enter"); page.wait_for_timeout(1300)
        glide(330); page.wait_for_timeout(5000)
        mark("past"); glide(0); page.click('a[href="#past"]'); page.wait_for_timeout(1500)
        page.click('[data-past="LCS/2026 Season/Spring Playoffs_Round 1_1"]') if page.locator('[data-past="LCS/2026 Season/Spring Playoffs_Round 1_1"]').count() else None
        page.wait_for_timeout(4500); g5 = page.locator("text=Game 5").last; g5.scroll_into_view_if_needed(); page.wait_for_timeout(800)
        mark("past5"); page.wait_for_timeout(7000)
        mark("right"); glide(0, 400); page.click('a[href="#right"]'); page.wait_for_timeout(6000)
        mark("cal"); glide(560, 1500); page.wait_for_timeout(6000)
        end = time.time(); cdp.send("Page.stopScreencast")
        (out / "meta.json").write_text(json.dumps({"frames": frames, "end": end, "marks": marks}))
        b.close()


def encode(src):
    m = json.loads((src / "meta.json").read_text()); fr = m["frames"]; t0 = fr[0][1]; rows = []
    for (name, t), nxt in zip(fr, [f[1] for f in fr[1:]] + [m["end"]]):
        rows += [f"file '{src / name}'", f"duration {max(nxt - t, 0.001):.6f}"]
    (src / "list.txt").write_text("\n".join(rows + [f"file '{src / fr[-1][0]}'"]) + "\n")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", str(src / "list.txt"), "-an",
                    "-vf", "fps=30,scale=1920:960:flags=lanczos,format=yuv420p", "-c:v", "libx264", "-crf", "16",
                    "-map_metadata", "-1", str(D / "live-run.mp4")], check=True)
    info = {"recorded": datetime.date.fromtimestamp(m["end"]).isoformat(), "address": URL, "edited": False,
            "marks_s": {k: round(t - t0, 2) for k, t in m["marks"]}, "duration_s": round(m["end"] - t0, 2)}
    (D / "live-run.json").write_text(json.dumps(info, indent=1) + "\n"); print(info)


if __name__ == "__main__":
    if len(sys.argv) > 1:
        encode(pathlib.Path(sys.argv[1]))
    else:
        with tempfile.TemporaryDirectory() as td:
            record(pathlib.Path(td)); encode(pathlib.Path(td))
