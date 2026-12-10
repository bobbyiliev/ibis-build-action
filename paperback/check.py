"""Warn about pages with content outside the KDP margins (0.5 in sides, 0.25 in top and bottom)."""
import sys

import pymupdf

doc = pymupdf.open(sys.argv[1])
side, edge = 0.5 * 72, 0.25 * 72
bad = []
for number, page in enumerate(doc, 1):
    r = page.rect
    boxes = ([pymupdf.Rect(b[:4]) for b in page.get_text("blocks")] + [d["rect"] for d in page.get_drawings()]
             + [pymupdf.Rect(i["bbox"]) for i in page.get_image_info()])
    if any(not b.is_empty and (b.x0 < side or b.x1 > r.width - side or b.y0 < edge or b.y1 > r.height - edge) for b in boxes):
        bad.append(number)
if bad:
    print(f"::warning::Content outside the KDP margins on pages {', '.join(map(str, bad[:30]))}")
else:
    print(f"✅ {len(doc)} pages, all content inside the KDP margins")
