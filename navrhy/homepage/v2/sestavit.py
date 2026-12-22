#!/usr/bin/env python3
"""Sestaví úvodní stránku v2.

index.html  čistý web, obrázky a písma vedle v souborech
nahled.html totéž v jednom souboru, na poslání

Název a logo se berou z grafického systému, kontakty z udaje.json. Obrázky dělá obrazky/pokoj.py.
Potřebuje: pip install fonttools brotli uharfbuzz skia-pathops
"""
import base64, importlib.util, json, re, sys
from pathlib import Path

ZDE = Path(__file__).resolve().parent
KOREN = ZDE.parents[2]
SYS = KOREN / "navrhy/system/v1"
_s = importlib.util.spec_from_file_location("system", SYS / "sestavit.py")
sy = importlib.util.module_from_spec(_s)
_s.loader.exec_module(sy)


def main():
    u = json.loads((ZDE / "udaje.json").read_text("utf-8"))
    for vaha in (400, 500):
        c = ZDE / f"pisma/geist-{vaha}.woff2"
        if not c.exists():
            g = sy.v4.GEIST
            c.write_bytes(sy.v2._nacti((f"H{vaha}", "", g[2], {"wght": vaha}, ""))[2])
    pism = "".join(f'@font-face{{font-family:Geist;font-weight:{w};font-display:swap;src:url(pisma/geist-{w}.woff2) format("woff2")}}\n' for w in (400, 500))
    logo = re.sub(r"\s*<title>.*?</title>", "", (SYS / "logo/logo.svg").read_text("utf-8")).strip()
    cislo = re.sub(r"[^\d+]", "", u["telefon"])
    H = {**{k.upper(): v for k, v in u.items()}, "TEL_ODKAZ": f"tel:{cislo}" if len(cislo) >= 9 else "#kontakt", "NAZEV": sy.TITUL, "LOGO": logo,
         "PISMA": pism, "STYL": (ZDE / "styl.css").read_text("utf-8"), "SKRIPT": (ZDE / "skript.js").read_text("utf-8"),
         "FAVICON": "data:image/svg+xml;base64," + base64.b64encode((SYS / "logo/favicon.svg").read_bytes()).decode()}
    t = (ZDE / "sablona.html").read_text("utf-8")
    for _ in range(2):
        for a, b in H.items():
            t = t.replace("{{" + a + "}}", b)
    assert "{{" not in t and "\u2014" not in t
    t = sy.v1.nbsp(t)
    h, b = t.split("<body>", 1)
    b, sk = b.rsplit("<script>", 1)
    b = re.sub(r">[^<]+<", lambda m: re.sub(r"\[(?:DOPLNIT|OVĚŘIT)[^\]]*\]", lambda q: f'<span class="dopl">{q[0]}</span>', m[0]), b)
    t = h + "<body>" + b + "<script>" + sk
    (ZDE / "index.html").write_text(t, "utf-8")
    dat = lambda c: f"data:{'font/woff2' if c.endswith('woff2') else 'image/webp'};base64," + base64.b64encode((ZDE / c).read_bytes()).decode()
    # v náhledu stačí jedna velikost; "po" je na stránce dvakrát, podruhé se vezme z prvního místa
    n = re.sub(r' srcset="[^"]*" sizes="[^"]*"', "", t)
    n = re.sub(r"url\((pisma/[^)]+)\)", lambda m: f"url({dat(m[1])})", n)
    videno = set()

    def obr(m):
        if m[1] in videno:
            return 'src="data:," data-kopie'
        videno.add(m[1])
        return f'src="{dat(m[1])}"'
    n = re.sub(r'src="(obrazky/[^"]+)"', obr, n).replace("(function () {", "document.querySelectorAll('[data-kopie]').forEach(function(i){i.src=document.querySelector('.hlavni img').src});\n(function () {", 1)
    (ZDE / "nahled.html").write_text(n, "utf-8")
    print("index", len(t) // 1024, "kB, nahled", len(n) // 1024, "kB")


if __name__ == "__main__":
    main()
