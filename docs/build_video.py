"""Builds docs/demo.mp4: a short title card, the untouched walk through the live page (docs/live-run.mp4)
with captions in a strip under it, then cards with the measured numbers and how JetBrains tools were used.
Silent: no voice, no music. Captions are English. The card text lives in
docs/video-cards.json; each one is copied from reports/scores.txt or the README.
python3 docs/build_video.py"""
import json, pathlib, subprocess, tempfile
from PIL import Image, ImageDraw, ImageFont
R = pathlib.Path(__file__).resolve().parent.parent
D = R / "docs"
W, H, PAGE_H = 1920, 1080, 960
BG, INK, SOFT, TRUE, LINE = (0, 0, 0), (245, 245, 245), (166, 166, 166), (53, 208, 127), (41, 41, 41)
RUN = json.loads((D / "live-run.json").read_text())
CARDS = json.loads((D / "video-cards.json").read_text())
X264 = ["-an", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-map_metadata", "-1"]


def font(size, bold=False):
    tmp = pathlib.Path(tempfile.gettempdir()) / "whatsleft-archivo.ttf"
    if not tmp.exists():
        from fontTools.ttLib import TTFont
        f = TTFont(R / "web" / "Archivo.woff2"); f.flavor = None; f.save(tmp)
    ft = ImageFont.truetype(str(tmp), size)
    try:
        ft.set_variation_by_axes([700 if bold else 400] + [100] * (len(ft.get_variation_axes()) - 1))
    except Exception:
        pass
    return ft


def wrap(d, text, ft, width):
    out, cur = [], ""
    for w in text.split():
        t = (cur + " " + w).strip()
        if d.textlength(t, font=ft) > width and cur:
            out.append(cur); cur = w
        else:
            cur = t
    return out + [cur]


def strip(caption):
    """1920x120 caption strip under the 1920x960 page, so it never covers the page."""
    im = Image.new("RGB", (W, H - PAGE_H), (17, 17, 17)); d = ImageDraw.Draw(im); ft = font(38)
    rows = wrap(d, caption, ft, W - 160)
    for k, row in enumerate(rows):
        d.text((80, (120 - len(rows) * 46) // 2 + k * 46), row, font=ft, fill=INK)
    return im


def card(title, lines, foot=""):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im); y = 140
    for row in wrap(d, title, font(84, True), W - 240):
        d.text((120, y), row, font=font(84, True), fill=INK); y += 100
    y += 40
    for ln in lines:
        big = isinstance(ln, list)
        if big:  # [label, value, highlight]
            label, value, hi = ln
            d.text((120, y), label, font=font(46), fill=INK if hi else SOFT)
            d.text((W - 120 - d.textlength(value, font=font(46, True)), y), value, font=font(46, True), fill=TRUE if hi else INK)
            y += 50; d.line([(120, y + 14), (W - 120, y + 14)], fill=LINE, width=2); y += 40
        else:
            for row in wrap(d, ln, font(46), W - 240):
                d.text((120, y), row, font=font(46), fill=INK); y += 60
            y += 24
    if foot:
        for k, row in enumerate(wrap(d, foot, font(30), W - 240)):
            d.text((120, H - 110 - 40 * (len(wrap(d, foot, font(30), W - 240)) - 1) + k * 40), row, font=font(30), fill=SOFT)
    return im


def ff(*a):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, a)], check=True)


def still(tmp, name, im, secs):
    f = tmp / f"{name}.png"; im.save(f)
    ff("-loop", "1", "-i", f, "-t", secs, "-vf", "fps=30,setsar=1,format=yuv420p", *X264, tmp / f"{name}.mp4")


def walk(tmp):
    m = RUN["marks_s"]; caps = CARDS["walk"]
    starts = [m[k] for k, _ in caps] + [RUN["duration_s"] + 1]
    args, chain = ["-i", D / "live-run.mp4"], f"[0:v]pad={W}:{H}:0:0[v0]"
    for k, (_, cap) in enumerate(caps):
        strip(cap).save(tmp / f"bar{k}.png"); args += ["-i", tmp / f"bar{k}.png"]
        chain += f";[v{k}][{k + 1}:v]overlay=0:{PAGE_H}:enable='between(t,{starts[k]},{starts[k + 1] - 0.001:.3f})'[v{k + 1}]"
    ff(*args, "-filter_complex", chain + f";[v{len(caps)}]fps=30,setsar=1,format=yuv420p[o]", "-map", "[o]", "-t", RUN["duration_s"], *X264, tmp / "walk.mp4")


def main():
    with tempfile.TemporaryDirectory() as td:
        tmp = pathlib.Path(td); parts = []
        c = CARDS["title"]; still(tmp, "title", card(c["title"], c["lines"]), c["secs"]); parts.append("title")
        walk(tmp); parts.append("walk")
        for k, c in enumerate(CARDS["after"]):
            still(tmp, f"card{k}", card(c["title"], c["lines"], c.get("foot", "")), c["secs"]); parts.append(f"card{k}")
        (tmp / "all.txt").write_text("".join(f"file '{tmp / n}.mp4'\n" for n in parts))
        ff("-f", "concat", "-safe", "0", "-i", tmp / "all.txt", "-c", "copy", "-map_metadata", "-1", D / "demo.mp4")
    total = CARDS["title"]["secs"] + RUN["duration_s"] + sum(c["secs"] for c in CARDS["after"])
    print({"seconds": round(total, 1), "file": str(D / "demo.mp4")})


if __name__ == "__main__":
    main()
