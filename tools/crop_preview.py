"""Crop build previews to a box given in miles from Hobbiton, for quick visual checks.

    python tools/crop_preview.py ta-3018 natural -400 -900 1200 600 out.png
"""
import sys
from pathlib import Path
from PIL import Image
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from pipeline.arda.grid import domain_grid  # noqa: E402

snap, layer, x0, y0, x1, y1, out = sys.argv[1], sys.argv[2], *map(float, sys.argv[3:7]), sys.argv[7]
g = domain_grid(0 + __import__("json").load(open(ROOT / "build" / snap / "manifest.json"))["maxzoom"])
im = Image.open(ROOT / "build" / snap / f"preview-{layer}.png")
s = im.width / g.width
def px(xm, ym):
    c, r = g.xy_to_px(-300_000 + xm * 1609.344, 1_000_000 + ym * 1609.344)
    return c * s, r * s
(a, b), (c, d) = px(x0, y1), px(x1, y0)
crop = im.crop((int(a), int(b), int(c), int(d)))
crop.thumbnail((1400, 1400))
crop.save(out)
print(crop.size)
