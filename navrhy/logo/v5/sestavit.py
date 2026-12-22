#!/usr/bin/env python3
"""Sestaví SVG a stránku pro navrhy/logo/v5 (pokos, bílý podklad, černé písmo, dvanáct barev nového dílu).

Potřebuje: pip install fonttools brotli uharfbuzz skia-pathops
Spuštění:  python3 navrhy/logo/v5/sestavit.py
"""
import base64, importlib.util, math
from pathlib import Path

ZDE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("v4", ZDE.parent / "v4" / "sestavit.py")
v4 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(v4)
v2, v1, svg, K = v4.v2, v4.v1, v4.svg, "pokos"
INK, BILA = "#141210", "#FFFFFF"
kontrast = v4.kontrast

# klíč: (název, barva, poznámka); první šestice je blízko cihle
BLIZKO = {
    "cihla": ("Cihla", "#D9431E", "Vaše volba. Teplá, výrazná, mezi červenou a oranžovou."),
    "surik": ("Suřík", "#F2500F", "Oranžovější a hlasitější. Barva starého nátěru proti rzi."),
    "taska": ("Pálená taška", "#B33A1C", "Tmavší a klidnější cihla. Působí dospěleji."),
    "tuzka": ("Tesařská tužka", "#D3142A", "Čistá červená. Nejostřejší, ale nejmíň svoje."),
    "med": ("Měděná trubka", "#B0602C", "Hnědší a tišší. Nejblíž interiérovému studiu."),
    "okr": ("Fasádní okr", "#B87A0E", "Nejteplejší z řady. V malém už splývá víc než ostatní."),
}
JINAM = {
    "paska": ("Malířská páska", "#1F5BE0", "Jasná modrá. Důvěryhodná, ale ve stavebnictví ji čeká každý."),
    "deska": ("Zelená deska", "#1B7F52", "Zelený sádrokarton z minula, teď na bílé."),
    "kachle": ("Kachlová kamna", "#0B6A6C", "Petrolejová. Klidná a trochu starosvětská."),
    "linoleum": ("Linoleum", "#8E1F41", "Vínová. Elegantní, ale od černé se v malém liší méně."),
    "polystyren": ("Růžový polystyren", "#E0387A", "Nejodvážnější. U rekonstrukcí ji nikdo nečeká."),
    "sokl": ("Olejový sokl", "#66771B", "Olivová z chodeb starých domů. Nezvyklá, drží se zpátky."),
}
VSE = {**BLIZKO, **JINAM}


# ---------- odstín se stejným tónem, jen světlejší nebo tmavší (OKLCH) ----------
def _lch(h):
    r, g, b = [(c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))]
    l, m, s = [q ** (1 / 3) for q in (.4122214708 * r + .5363325363 * g + .0514459929 * b, .2119034982 * r + .6806995451 * g + .1073969566 * b, .0883024619 * r + .2817188376 * g + .6299787005 * b)]
    a, bb = 1.9779984951 * l - 2.428592205 * m + .4505937099 * s, .0259040371 * l + .7827717662 * m - .808675766 * s
    return .2104542553 * l + .793617785 * m - .0040720468 * s, math.hypot(a, bb), math.atan2(bb, a)


def _hex(L, C, h):
    a, b = C * math.cos(h), C * math.sin(h)
    l, m, s = [q ** 3 for q in (L + .3963377774 * a + .2158037573 * b, L - .1055613458 * a - .0638541728 * b, L - .0894841775 * a - 1.291485548 * b)]
    v = (4.0767416621 * l - 3.3077115913 * m + .2309699292 * s, -1.2684380046 * l + 2.6097574011 * m - .3413193965 * s, -.0041960863 * l - .7034186147 * m + 1.707614701 * s)
    v = [min(1, max(0, c)) for c in v]
    return "#" + "".join(f"{round(255 * (12.92 * c if c <= .0031308 else 1.055 * c ** (1 / 2.4) - .055)):02X}" for c in v)


def posun(barva, proti, cil, krok):
    """Mění světlost po krocích, dokud barva nemá proti podkladu požadovaný kontrast."""
    L, C, h = _lch(barva)
    x = barva
    while kontrast(x, proti) < cil and 0 < L < 1:
        L += krok
        x = _hex(L, C, h)
    return x


def sada(b):
    text = posun(b, BILA, 4.5, -.004)            # malý text a tlačítko na bílé
    tmava = posun(b, INK, 4.5, .004)             # nový díl na černé
    na_barve = INK if kontrast(INK, b) >= 3.4 else posun(b, b, 3, .004)  # nový díl na plné barvě
    return dict(b=b, t=text, b2=tmava, b3=na_barve)


carka = lambda x: f"{x:.1f}".replace(".", ",")


def main():
    kod, plne, web = v2._nacti(v4.GEIST)
    v2.P[kod] = v2.Pismo(plne)
    b64 = lambda w: base64.b64encode(w).decode()
    pism = "".join(f'@font-face{{font-family:GE;font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{b64(d)}) format("woff2")}}\n'
                   for w, d in ((700, web), (400, v2._nacti(("G4", "", v4.GEIST[2], {"wght": 460}, ""))[2])))
    S = {c: sada(q[1]) for c, q in VSE.items()}
    for c, s in S.items():
        d = ZDE / c; d.mkdir(exist_ok=True)
        for jm, (w, h, o) in {
            "hlavni": v4.logo(K, INK, s["b"]), "hlavni-inverzni": v4.logo(K, BILA, s["b2"]), "hlavni-na-barve": v4.logo(K, BILA, s["b3"]),
            "znacka": (256, 256, v4.znacka(K, INK, s["b"])), "favicon": (256, 256, v4.favicon(K, INK, s["b"]))}.items():
            (d / f"{jm}.svg").write_text(svg(w, h, o) + "\n", "utf-8")
    styl = "".join(f'[data-c="{c}"],.c-{c}{{--b:{s["b"]};--t:{s["t"]};--b2:{s["b2"]};--b3:{s["b3"]}}}\n' for c, s in S.items())
    L = svg(*v4.logo(K))
    F = svg(256, 256, v4.favicon(K))
    vz = lambda sk: "".join(f'<label title="{q[0]}"><input type="radio" name="c" value="{c}" data-kod="{q[0]} {q[1]}"{" checked" if c == "cihla" else ""}><span class="c-{c}"></span><i class="sr">{q[0]}</i></label>' for c, q in sk.items())
    zed = lambda sk: "".join(
        f'<li class="c-{c}"><button type="button" data-set="{c}" aria-label="Použít barvu {q[0]} na celou stránku">{L}</button><h3>{q[0]}</h3><p>{q[2]}</p>'
        f'<p class="hex">{q[1]}, na bílé {carka(kontrast(q[1], BILA))} : 1</p></li>' for c, q in sk.items())
    H = dict(PISMA=pism, STYL=styl, VZ1=vz(BLIZKO), VZ2=vz(JINAM), LOGO=L, PLAKAT=v4.plakat(K, "a"), KARTA=v4.karta(K), RUB=v4.karta_rub(K),
             AUTO=v4.auto(K), ZN=svg(256, 256, v4.znacka(K)), FAV=F, IKONA=svg(256, 256, v4.ram(v4.znacka(K))), ZED1=zed(BLIZKO), ZED2=zed(JINAM),
             RADA="".join(f'<div class="c-{c}" title="{q[0]}">{F}</div>' for c, q in VSE.items()),
             FAVICON="data:image/svg+xml;base64," + b64(svg(256, 256, v4.favicon(K, INK, S["cihla"]["b"])).encode()))
    sab = (ZDE / "sablona.html").read_text("utf-8")
    for a, b in H.items():
        sab = sab.replace("{{" + a + "}}", b)
    assert "{{" not in sab and "\u2014" not in sab
    sab = v1.nbsp(sab).replace("<body>", '<body data-c="cihla">', 1)
    (ZDE / "index.html").write_text(sab, "utf-8")
    print("Hotovo:", ZDE / "index.html", (ZDE / "index.html").stat().st_size // 1024, "kB")
    for c, s in S.items():
        print(f'{c:11}', s, "bílá na barvě", carka(kontrast(BILA, s["b"])), "díl na barvě", carka(kontrast(s["b3"], s["b"])))


if __name__ == "__main__":
    main()
