#!/usr/bin/env python3
"""Sestaví porovnání odstínů a kombinací barev: index.html v jednom souboru. Barvy jsou v barvy.json."""
import base64, importlib.util, json, re
from pathlib import Path

ZDE = Path(__file__).resolve().parent
NAV = ZDE.parents[1]
_s = importlib.util.spec_from_file_location("system", NAV / "system/v1/sestavit.py")
sy = importlib.util.module_from_spec(_s); _s.loader.exec_module(sy)


def lum(h):
    c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
    c = [x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c]
    return .2126 * c[0] + .7152 * c[1] + .0722 * c[2]


def kontrast(a, b):
    a, b = sorted((lum(a), lum(b)), reverse=True)
    return (a + .05) / (b + .05)


def var(s, tm, ci):
    """Pevné barvy nahradí proměnnými."""
    return s.replace(f'fill="{sy.INK}"', f'style="fill:var({tm})"').replace(f'fill="{sy.CIHLA}"', f'style="fill:var({ci})"').replace(f'stroke="{sy.INK}"', f'style="stroke:var({tm})"')


def main():
    b64 = lambda c, t: f"data:{t};base64," + base64.b64encode((NAV / c).read_bytes()).decode()
    d = json.loads((ZDE / "barvy.json").read_text("utf-8")); d.pop("_popis")
    logo = re.sub(r"\s*<title>.*?</title>", "", (NAV / "system/v1/logo/logo.svg").read_text("utf-8")).strip()
    vb = re.search(r'viewBox="([^"]+)"', logo)[1]; vnitrek = re.sub(r"^<svg[^>]*>|</svg>$", "", logo)
    u = "".join(re.findall(r"<path[^>]*>", logo)[:2])
    sym = f'<symbol id="logo" viewBox="{vb}">{var(vnitrek, "--l1", "--l2")}</symbol><symbol id="u" viewBox="0 0 90 50"><g transform="translate(8 -45.06) scale(.34007)">{var(u, "--a", "--b")}</g></symbol>'
    for i, v in (("GE", 700), ("GR", 460)):
        if i not in sy.v2.P:
            sy.v2._nacti(sy.v4.GEIST) if v == 700 else None
    predni = '<svg class="kp" viewBox="0 0 90 50" role="img" aria-label="Přední strana vizitky"><use href="#u" width="90" height="50"/></svg>'
    T = lambda x, y, h, s, k="start", w=500: f'<text x="{x}" y="{y}" font-size="{h}" text-anchor="{k}" font-weight="{w}">{s}</text>'
    zadni = '<svg class="kz" viewBox="0 0 90 50" role="img" aria-label="Zadní strana vizitky"><use href="#logo" x="5" y="5" width="27" height="4.36"/>' + T(85, 7.7, 3.35, "Jan Novák", "end") + f'<g letter-spacing="-.33">{T(4.7, 37.4, 7.4, "123 456 789")}</g>' + T(5, 44.6, 2.68, "novak@unicastav.cz", w=400) + T(85, 44.6, 2.68, "Rekonstrukce bytů", "end", 400) + "</svg>"
    kv = lambda b: f"--p:{b['p']};--a:{b['a']};--b:{b['b']};--z:{b['z']};--t:{b['t']};--c:{b['c']};--w:{b.get('w', b['p'])};--wa:{b.get('wa', b['a'])};--wb:{b.get('wb', b['b'])};--k:{b.get('k', b['b'])}"
    volby = mriz = ""
    for sk, bb in d.items():
        volby += f'<fieldset><legend>{sk}</legend><div>'
        mriz += f"<h2>{sk}</h2><div class=\"mriz\">"
        for b in bb:
            k = {"text na zadní straně": kontrast(b["z"], b["t"]), "bílý text na tlačítku": kontrast(b.get("wb", b["b"]), "#FFFFFF"), "druhý díl loga na papíře": kontrast(b["p"], b["b"])}
            print(f"{b['nazev']:24}", {q: round(v, 1) for q, v in k.items()})
            assert k["text na zadní straně"] >= 4.5 and k["bílý text na tlačítku"] >= 4.5 and k["druhý díl loga na papíře"] >= 3, b["nazev"]
            volby += f'<label style="{kv(b)}"><input type="radio" name="b" value="{b["id"]}"{" checked" if b["id"] == "obloha" else ""} data-co="{b["co"]}" data-kod="{" ".join(dict.fromkeys((b["b"], b["a"], b["z"], b["p"])))}"><i><s></s><s></s><s></s></i><span>{b["nazev"]}</span></label>'
            mriz += f'<button type="button" data-id="{b["id"]}" style="{kv(b)}"><span class="dv">{predni}{zadni}</span><b>{b["nazev"]}</b></button>'
        volby += "</div></fieldset>"; mriz += "</div>"
    auto = re.sub(r"<\?xml.*?\?>", "", AUTO())
    t = (ZDE / "sablona.html").read_text("utf-8")
    for a, b in {"SYM": sym, "PREDNI": predni, "ZADNI": zadni, "VOLBY": volby, "MRIZ": mriz, "AUTO": auto, "F4": b64("homepage/v2/pisma/geist-400.woff2", "font/woff2"), "F5": b64("homepage/v2/pisma/geist-500.woff2", "font/woff2"), "FOTO": b64("barvy/v2/pokoj.webp", "image/webp"), "MASKA": b64("barvy/v2/maska.webp", "image/webp")}.items():
        t = t.replace("{{" + a + "}}", b)
    assert "{{" not in t and "\u2014" not in t
    (ZDE / "index.html").write_text(t, "utf-8"); print(len(t) // 1024, "kB")


def AUTO():
    """Dodávka z první verze loga, karoserie v barvě papíru."""
    p = f'<use href="#logo" x="205" y="92" width="300" height="48.4"/>'
    return sy.v1.auto("s", "KAROSERIE", p, sy.INK).replace('"KAROSERIE"', '"var(--p)"')


if __name__ == "__main__":
    main()
