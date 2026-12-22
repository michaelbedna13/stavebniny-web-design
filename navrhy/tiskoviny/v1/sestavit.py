#!/usr/bin/env python3
"""Sestaví vizitky a oznámení pro sousedy: PDF se spadávkou 3 mm a náhledy.

Obrázek karet na stole (nahledy/karty.webp) dělá karty.py v Blenderu.
Potřebuje: node s Playwrightem, pip install pypdf pillow
Spuštění:  python3 navrhy/tiskoviny/v1/sestavit.py
"""
import base64, io, re, subprocess, tempfile
from pathlib import Path
from PIL import Image
from pypdf import PdfReader, PdfWriter
from pypdf.generic import RectangleObject

ZDE = Path(__file__).resolve().parent
LOGA = ZDE.parents[1] / "system/v1/logo"
MM = 72 / 25.4


def logo(j):
    return re.sub(r"\s*<title>.*?</title>", "", (LOGA / f"{j}.svg").read_text("utf-8")).strip()


def metr():
    """Pravítko 80 mm u spodní hrany. Začíná 5 mm od kraje, takže ho ořez nezkreslí."""
    o = ""
    for i in range(81):
        d = 7 if i % 10 == 0 else 5 if i % 5 == 0 else 3.4
        o += f'<rect x="{5 + i - .075 - (.05 if i % 10 == 0 else 0):.3f}" y="{50 - d}" width="{.25 if i % 10 == 0 else .15}" height="{d + 3}" fill="{"#D6401B" if i % 10 == 0 else "#141210"}"/>'
    for i in range(9):
        o += f'<text x="{5 + i * 10}" y="41.4" text-anchor="{"start" if i == 0 else "end" if i == 8 else "middle"}" dx="{-.12 if i == 0 else .12 if i == 8 else 0}" font-family="Geist" font-weight="500" font-size="2.9" fill="#141210">{i}{" cm" if i == 0 else ""}</text>'
    return o


def prehled():
    """Přehledová stránka v jednom souboru."""
    b64 = lambda d, typ: f"data:{typ};base64," + base64.b64encode(d).decode()
    def web(n, q=88):
        b = io.BytesIO(); Image.open(ZDE / f"nahledy/{n}").convert("RGB").save(b, "WEBP", quality=q, method=6); return b64(b.getvalue(), "image/webp")
    h = {n: web(f"{n}.png") for n in ("a1", "a2", "b1", "b2", "c1", "c2", "oz")}
    h.update(SCENA=web("karty.webp", 84), LOGO=logo("logo"), F4=b64((ZDE / "pisma/geist-400.woff2").read_bytes(), "font/woff2"), F5=b64((ZDE / "pisma/geist-500.woff2").read_bytes(), "font/woff2"))
    t = (ZDE / "prehled.html").read_text("utf-8")
    t = re.sub(r">[^<]+<", lambda m: re.sub(r"(?<!\w)([kvszouaiKVSZOUAI]) (?=\S)|(\d) (?=(?:mm|cm|g|%|×)\b|%|×)|(×) ", lambda q: next(x for x in q.groups() if x) + "\u00a0", m[0]), t)
    for a, b in h.items():
        t = t.replace("{{" + a + "}}", b)
    assert "{{" not in t and "\u2014" not in t
    (ZDE / "index.html").write_text(t, "utf-8")


def main():
    t = (ZDE / "tisk.html").read_text("utf-8")
    u = "".join(re.findall(r"<path[^>]*>", logo("logo"))[:2])
    for a, b in {"LOGO": logo("logo"), "LOGOB": logo("logo-na-cihlove"), "U": u, "METR": metr()}.items():
        t = t.replace("{{" + a + "}}", b)
    assert "{{" not in t and "\u2014" not in t
    hot = ZDE / ".tisk-hotovy.html"; hot.write_text(t, "utf-8")
    (ZDE / "nahledy").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as d:
        subprocess.run(["node", ZDE / "tisk.js", hot, f"{d}/v.pdf", d], check=True)
        for f in Path(d).glob("*.png"):
            i = Image.open(f).convert("RGB")
            i.resize((1400, round(1400 * i.height / i.width)), Image.LANCZOS).save(ZDE / f"nahledy/{f.stem}.png", optimize=True)
        s = PdfReader(f"{d}/v.pdf").pages
        assert len(s) == 7, len(s)
        for jm, od, po in (("vizitka-a-velke-jmeno", 0, 2), ("vizitka-b-roh", 2, 4), ("vizitka-c-metr", 4, 6), ("oznameni-pro-sousedy", 6, 7)):
            w = PdfWriter()
            for q in s[od:po]:
                b = q.mediabox; b = [float(v) for v in (b.left, b.bottom, b.right, b.top)]
                q.bleedbox = RectangleObject(b); sir, vys = (210, 297) if jm.startswith("oz") else (90, 50)
                q.trimbox = RectangleObject([b[0] + 3 * MM, b[3] - (3 + vys) * MM, b[0] + (3 + sir) * MM, b[3] - 3 * MM]); w.add_page(q)
            w.write(ZDE / f"{jm}.pdf")
    hot.unlink()
    prehled()
    for f in sorted(ZDE.glob("*.pdf")):
        q = PdfReader(f).pages; print(f.name, len(q), "str.", [round(float(v) / MM, 1) for v in (q[0].trimbox.width, q[0].trimbox.height)], "mm")


if __name__ == "__main__":
    main()
