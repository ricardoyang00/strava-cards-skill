#!/usr/bin/env python3
"""Screenshot each slide of slides.html to a 1080x1920 PNG.

Usage:
  python render.py slides.html --out-dir out [--prefix story] [--chrome /usr/bin/google-chrome]
      [--logo logo.png] [--logo-width 300] [--logo-mode auto|alpha|dark-on-light]
      [--contact-sheet contact.png]

--logo composites a logo file the user supplies onto the bottom of every slide,
recoloured white for the dark background. This repo does not ship any third-party
logo. "dark-on-light" treats dark pixels as the logo and drops a light or
checkerboard background (useful for screenshots of "transparent" logos that
were saved without real transparency). "auto" uses the alpha channel when the
file has one, otherwise dark-on-light.

Requires: playwright (pip install playwright; then `playwright install chromium`
unless you pass --chrome to an existing Chrome/Chromium), Pillow.
"""
import argparse, os, pathlib
from PIL import Image
from playwright.sync_api import sync_playwright

def load_logo(path, mode):
    im = Image.open(path)
    has_alpha = im.mode in ("RGBA", "LA") or (im.mode == "P" and "transparency" in im.info)
    if mode == "alpha" or (mode == "auto" and has_alpha and im.convert("RGBA").getextrema()[3][0] < 250):
        a = im.convert("RGBA").getchannel("A")
    else:
        g = im.convert("L")
        a = g.point(lambda v: max(0, min(255, int((200 - v) * 255 / 170))))
    bb = a.getbbox(); a = a.crop(bb)
    logo = Image.new("RGBA", a.size, (245, 245, 245, 0)); logo.putalpha(a)
    return logo

def main():
    p = argparse.ArgumentParser()
    p.add_argument("html"); p.add_argument("--out-dir", required=True); p.add_argument("--prefix", default="story")
    p.add_argument("--chrome"); p.add_argument("--logo"); p.add_argument("--logo-width", type=int, default=300)
    p.add_argument("--logo-mode", default="auto", choices=["auto", "alpha", "dark-on-light"])
    p.add_argument("--contact-sheet")
    a = p.parse_args()
    out = pathlib.Path(a.out_dir); out.mkdir(parents=True, exist_ok=True)
    url = pathlib.Path(a.html).resolve().as_uri()
    paths = []
    with sync_playwright() as pw:
        b = pw.chromium.launch(executable_path=a.chrome) if a.chrome else pw.chromium.launch()
        pg = b.new_page(viewport={"width": 1080, "height": 1920})
        pg.goto(url); pg.wait_for_timeout(600)
        n = pg.locator("section.s").count()
        for i in range(1, n + 1):
            path = out / f"{a.prefix}_{i:02d}.png"
            pg.locator(f"#s{i}").screenshot(path=str(path)); paths.append(path)
        b.close()
    if a.logo:
        logo = load_logo(a.logo, a.logo_mode)
        w = a.logo_width; L = logo.resize((w, max(1, int(logo.height * w / logo.width))), Image.LANCZOS)
        for path in paths:
            s = Image.open(path).convert("RGBA")
            s.alpha_composite(L, ((1080 - w) // 2, 1920 - 110 - L.height))
            s.convert("RGB").save(path)
    if a.contact_sheet:
        tw, th = 270, 480; cols = min(5, len(paths)); rows = (len(paths) + cols - 1) // cols
        sheet = Image.new("RGB", (cols * (tw + 10), rows * (th + 10)), "white")
        for i, path in enumerate(paths):
            sheet.paste(Image.open(path).resize((tw, th)), ((i % cols) * (tw + 10), (i // cols) * (th + 10)))
        sheet.save(a.contact_sheet)
    print("\n".join(str(x) for x in paths))

if __name__ == "__main__":
    main()
