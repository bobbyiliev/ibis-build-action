"""Build a print-ready paperback cover (back, spine and front, with bleed) for Amazon KDP.

usage: cover.py INTERIOR_PDF COVER_JSON OUT_PDF

The trim size and page count come from the interior PDF, so the spine always
matches the book. The front is the ebook's SVG cover (an HTML file with a
1654x2339 SVG, A4 at 200 dpi); the back is built from the text in COVER_JSON.
"""
import html, json, re, shutil, subprocess, sys, tempfile
from pathlib import Path

import pymupdf

interior, cfg_path, out = Path(sys.argv[1]), Path(sys.argv[2]), Path(sys.argv[3])
cfg = json.loads(cfg_path.read_text())

doc = pymupdf.open(interior)
pages = len(doc)
TRIM_W, TRIM_H = round(doc[0].rect.width / 72, 3), round(doc[0].rect.height / 72, 3)
BLEED = 0.125
PAPER = {"white": 0.002252, "cream": 0.0025}[cfg.get("paper", "white")]  # inches per page
SPINE = pages * PAPER
W_IN, H_IN = 2 * BLEED + 2 * TRIM_W + SPINE, 2 * BLEED + TRIM_H

DPI = 200
u = lambda inch: round(inch * DPI, 2)
W, H, B, TW, TH, SP = u(W_IN), u(H_IN), u(BLEED), u(TRIM_W), u(TRIM_H), u(SPINE)
BACK_X, SPINE_X, FRONT_X = B, B + TW, B + TW + SP
SC = min(TW / 1654, TH / 2339)  # fit the art inside the trim, centred
HOFF, VOFF = round((TW - 1654 * SC) / 2, 2), round((TH - 2339 * SC) / 2, 2)
Y = lambda y: round(B + VOFF + y * SC, 2)
panel = lambda x0: f"translate({x0 + HOFF},{B + VOFF}) scale({SC:.5f})"
A, e = cfg["accent"], html.escape

art = (cfg_path.parent / cfg["front"]).read_text()
front = re.search(r"<svg[^>]*>(.*)</svg>", art, re.S).group(1)
front = re.sub(r"<defs>.*?</defs>", "", front, flags=re.S)
# The background and guide lines are drawn across the whole cover instead
front = re.sub(r'\s*<rect width="1654" height="2339"[^>]*/>', "", front)
front = re.sub(r'\s*<!-- construction lines -->.*?</g>\s*<g stroke="#2e2e31".*?</g>', "", front, flags=re.S)
for old, new in cfg.get("front_replace", {}).items():
    front = front.replace(old, new)


def guides(x0):
    x0 += HOFF
    lines = "".join(f'<line x1="{x0 + x * SC}" y1="0" x2="{x0 + x * SC}" y2="{H}"/>' for x in (96, 1558))
    marks = "".join(f'<path d="M{x0 + x * SC - 10} {Y(y)}h20M{x0 + x * SC} {Y(y) - 10}v20"/>' for x in (96, 1558) for y in (330, 2010))
    return (f'<g stroke="#232326" stroke-width="2" stroke-dasharray="10 12" fill="none">{lines}</g>'
            f'<g stroke="#2e2e31" stroke-width="2.5" fill="none">{marks}</g>')


paras = "".join(f"<p>{e(p)}</p>" for p in cfg["blurb"])
items = "".join(f"<li><span>&#8250;</span>{e(t)}</li>" for t in cfg["learn"])
h1, h2 = cfg["headline"]
back = f'''
<g transform="{panel(BACK_X)}">
  <text class="mono" x="120" y="196" font-size="46" font-weight="500" fill="{A}" letter-spacing="7">&gt;_ ABOUT THIS BOOK</text>
  <g class="sans" font-weight="700" font-size="104" letter-spacing="-2">
    <text x="116" y="430" fill="#f2efe8">{e(h1)}</text>
    <text x="116" y="550" fill="{A}">{e(h2)}</text>
  </g>
  <foreignObject x="120" y="640" width="1414" height="580"><div xmlns="http://www.w3.org/1999/xhtml" class="blurb">{paras}</div></foreignObject>
  <text class="mono" x="120" y="1290" font-size="38" font-weight="500" fill="#a9a6a0" letter-spacing="5">WHAT YOU WILL LEARN</text>
  <foreignObject x="120" y="1330" width="1414" height="360"><ul xmlns="http://www.w3.org/1999/xhtml" class="learn">{items}</ul></foreignObject>
  <text class="mono" x="120" y="1800" font-size="38" font-weight="500" fill="#a9a6a0" letter-spacing="5">ABOUT THE AUTHOR</text>
  <foreignObject x="120" y="1830" width="1414" height="170"><div xmlns="http://www.w3.org/1999/xhtml" class="blurb small">{e(cfg["author_bio"])}</div></foreignObject>
  <rect x="120" y="2070" width="780" height="6" fill="{A}"/>
  <text class="mono" x="120" y="2190" font-size="50" fill="#a9a6a0" letter-spacing="2">{e(cfg.get("website", ""))}</text>
</g>'''
# The bottom right of the back is left empty for the barcode KDP adds

spine = ""
if pages >= 80:  # KDP allows spine text only from 80 pages
    cx = SPINE_X + SP / 2
    title, title_accent = cfg["spine"]
    spine = f'''
<g class="sans" font-weight="700" dominant-baseline="central">
  <text x="{cx}" y="{B + 150}" font-size="{min(70, SP * 0.45):.1f}" fill="{A}" class="mono" text-anchor="middle">&gt;_</text>
  <text transform="translate({cx},{B + 260}) rotate(90)" font-size="{min(80, SP * 0.48):.1f}" fill="#f2efe8">{e(title)} <tspan fill="{A}">{e(title_accent)}</tspan></text>
  <text transform="translate({cx},{B + TH - 150}) rotate(90)" font-size="{min(60, SP * 0.38):.1f}" font-weight="400" fill="#a9a6a0" text-anchor="end" class="mono">{e(cfg.get("author", ""))}</text>
</g>'''

page = f'''<!doctype html><html><head><meta charset="utf-8">
<link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;700&family=JetBrains+Mono:wght@400;500&display=block" rel="stylesheet">
<style>
@page {{ size: {W_IN:.4f}in {H_IN:.4f}in; margin: 0; }}
html, body {{ margin: 0; padding: 0; background: #0c0c0d; }}
svg {{ display: block; width: {W_IN:.4f}in; height: {H_IN:.4f}in; }}
.mono {{ font-family: 'JetBrains Mono', monospace; }}
.sans {{ font-family: 'Inter', sans-serif; }}
.blurb {{ font-family: 'Inter', sans-serif; font-weight: 300; font-size: 46px; line-height: 1.5; color: #c9c6bf; }}
.blurb p {{ margin: 0 0 30px; }}
.blurb.small {{ font-size: 40px; }}
.learn {{ list-style: none; margin: 0; padding: 0; columns: 2; column-gap: 60px; font-family: 'Inter', sans-serif; font-size: 40px; line-height: 1.9; color: #f2efe8; }}
.learn span {{ color: {A}; font-family: 'JetBrains Mono', monospace; margin-right: 18px; }}
</style></head><body>
<svg viewBox="0 0 {W} {H}" xmlns="http://www.w3.org/2000/svg">
<defs>
  <pattern id="dots" width="48" height="48" patternUnits="userSpaceOnUse"><circle cx="1" cy="1" r="1.2" fill="#1c1c1e"/></pattern>
  <radialGradient id="glow" cx="66%" cy="42%" r="60%"><stop offset="0" stop-color="#17171a"/><stop offset="1" stop-color="#0c0c0d"/></radialGradient>
</defs>
<rect width="{W}" height="{H}" fill="url(#glow)"/>
<rect width="{W}" height="{H}" fill="url(#dots)"/>
<g stroke="#232326" stroke-width="2" stroke-dasharray="10 12" fill="none">
  <line x1="0" y1="{Y(330)}" x2="{W}" y2="{Y(330)}"/><line x1="0" y1="{Y(2010)}" x2="{W}" y2="{Y(2010)}"/>
</g>
{guides(BACK_X)}{guides(FRONT_X)}{back}{spine}
<g transform="{panel(FRONT_X)}">{front}</g>
</svg></body></html>'''

chrome = next(filter(None, [shutil.which(c) for c in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")]),
              "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome")
with tempfile.TemporaryDirectory() as tmp:
    page_html, raw = Path(tmp, "cover.html"), Path(tmp, "raw.pdf")
    page_html.write_text(page)
    subprocess.run([chrome, "--headless=new", "--disable-gpu", "--no-sandbox", "--no-pdf-header-footer",
                    "--virtual-time-budget=10000", f"--print-to-pdf={raw}", page_html.as_uri()],
                   check=True, capture_output=True)
    # Chrome rounds the page size, so place the result on a page of the exact KDP size
    cover = pymupdf.open()
    pg = cover.new_page(width=W_IN * 72, height=H_IN * 72)
    pg.show_pdf_page(pg.rect, pymupdf.open(raw), 0, keep_proportion=False)
    cover.save(out, garbage=4, deflate=True)

print(f"{out.name}: {TRIM_W:g} x {TRIM_H:g} in trim, {pages} pages, spine {SPINE:.3f} in, cover {W_IN:.3f} x {H_IN:.3f} in")
