#!/usr/bin/env python3
"""Z obrázku pokoje připraví neutrální verzi a masku (kuchyň, obraz, mísy), aby šla barva měnit v CSS."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter

ZDE = Path(__file__).resolve().parent
im = Image.open(ZDE.parents[1] / "homepage/v2/obrazky/po-1100.webp").convert("RGB")
W, H = im.size
S = 4
pol = Image.new("L", (W * S, H * S)); d = ImageDraw.Draw(pol)
for q in ([(-2, 404), (58, 392), (153, 377.5), (221, 366), (273, 354), (313, 347), (345, 340), (345, 424), (0, 575), (-2, 576)],
          [(1039, 219), (1077, 215), (1077, 317), (1039, 315)], [(30, 206), (68, 206), (66, 225), (32, 225)], [(536, 362), (567, 362), (567, 377), (536, 377)]):
    d.polygon([(x * S, y * S) for x, y in q], fill=255)
pol = pol.resize((W, H), Image.LANCZOS)
m = Image.new("L", (W, H)); n = im.copy(); mp, np_, ip, pp = m.load(), n.load(), im.load(), pol.load()
for y in range(H):
    for x in range(W):
        if pp[x, y]:
            r, g, b = ip[x, y]
            a = max(0, min(1, (r - (g + b) / 2 - 22) / 34)) * pp[x, y] / 255
            if a:
                s = min(255, r * 1.13)
                mp[x, y] = round(255 * a)
                np_[x, y] = tuple(round(o * (1 - a) + s * k * a) for o, k in zip((r, g, b), (1, .985, .96)))
o = (0, 48, W, 598)
n.crop(o).save(ZDE / "pokoj.webp", quality=88, method=6)
rgba = Image.new("RGBA", (W, H)); rgba.putalpha(m); rgba.crop(o).save(ZDE / "maska.webp", quality=80, method=6)
