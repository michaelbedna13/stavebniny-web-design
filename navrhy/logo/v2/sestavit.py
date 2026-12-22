#!/usr/bin/env python3
"""Sestaví SVG a stránku pro navrhy/logo/v2 (směry D až L, vzorník písem, skládačka).

Název se bere ze znacka.json. Značky A, B, C se přebírají z v1, ta se nemění.
Potřebuje: pip install fonttools brotli uharfbuzz skia-pathops
Spuštění:  python3 navrhy/logo/v2/sestavit.py
"""
import base64, importlib.util, io, json, math, random, re
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import pathops
import uharfbuzz as hb
from fontTools import subset
from fontTools.merge import Merger
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.svgLib.path import parse_path
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ZDE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("v1", ZDE.parent / "v1" / "sestavit.py")
v1 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(v1)
n, svg, cesta, NAZEV, FONTY = v1.n, v1.svg, v1.cesta, v1.NAZEV, v1.FONTY
TITUL = NAZEV.capitalize()

# kód, jméno, soubor, osy, poznámka
PISMA = [
    ("01", "Archivo široké", "archivo-latin-standard-normal", {"wght": 800, "wdth": 125}, "Široké, sebejisté. Dobře drží na autě."),
    ("02", "Rubik", "rubik-latin-wght-normal", {"wght": 800}, "Měkčí rohy, přátelské a těžké."),
    ("03", "Hanken Grotesk", "hanken-grotesk-latin-wght-normal", {"wght": 800}, "Nejneutrálnější. Za ť nechává mezeru, tu by bylo nutné srovnat ručně."),
    ("04", "Instrument Sans", "instrument-sans-latin-standard-normal", {"wght": 700, "wdth": 100}, "Použité ve směru A."),
    ("05", "Bricolage Grotesque", "bricolage-grotesque-latin-standard-normal", {"wght": 800, "wdth": 100, "opsz": 96}, "Použité ve směru B."),
    ("06", "Familjen Grotesk", "familjen-grotesk-latin-wght-normal", {"wght": 700}, "Použité ve směru C."),
    ("07", "Big Shoulders", "big-shoulders-display-latin-wght-normal", {"wght": 800}, "Úzké a vysoké jako cedule na lešení."),
    ("08", "Sofia Sans Extra Condensed", "sofia-sans-extra-condensed-latin-wght-normal", {"wght": 800}, "Úzké, ale klidnější."),
    ("09", "Barlow Condensed", "barlow-condensed-latin-700-normal", None, "Písmo štítků a značek."),
    ("10", "Unbounded", "unbounded-latin-wght-normal", {"wght": 800}, "Kulaté a široké, trochu sedmdesátky."),
    ("11", "Dela Gothic One", "dela-gothic-one-latin-400-normal", None, "Nejtěžší z celého vzorníku."),
    ("12", "Young Serif", "young-serif-latin-400-normal", None, "Teplé patky, blízko interiéru."),
    ("13", "DM Serif Display", "dm-serif-display-latin-400-normal", None, "Elegantní, tenké linky. Jen velké."),
    ("14", "Eczar", "eczar-latin-wght-normal", {"wght": 800}, "Ostré, řezané patky. Vydala Rosetta."),
    ("15", "Fraunces", "fraunces-latin-standard-normal", {"wght": 800, "opsz": 72}, "Měkké patky. Hodně používané jinde."),
    ("16", "Zilla Slab", "zilla-slab-latin-700-normal", None, "Hranaté patky, poctivý tón."),
    ("17", "Epunda Slab", "epunda-slab-latin-wght-normal", {"wght": 800}, "Hranaté patky, zaoblené tělo."),
    ("18", "Martian Mono", "martian-mono-latin-700-normal", None, "Strojové, výkresové."),
    ("19", "Handjet", "handjet-latin-wght-normal", {"wght": 700}, "Skládané z dílků jako obklad. Vydala Rosetta."),
    ("20", "Paytone One", "paytone-one-latin-400-normal", None, "Kulaté a hlučné."),
]
PALETY = [
    ("1", "Cihla", "#F3ECDD", "#1F1B16", "#C8502B", "#CFC3AE"),
    ("2", "Omítka", "#D9CFBE", "#2F3B2B", "#C8502B", "#F3ECDD"),
    ("3", "Dub", "#F6E9D0", "#3A2213", "#C8502B", "#CF9440"),
    ("4", "Růžový panelák", "#F1D5C8", "#4A1724", "#D2492A", "#E39A7E"),
    ("5", "Rozsvíceno", "#FBF7EE", "#1F1B16", "#F2B632", "#BDB4A4"),
    ("6", "Kachlička", "#DCE9E4", "#143F3A", "#D9622F", "#8FB3A6"),
    ("7", "Tma", "#1F1B16", "#F3ECDD", "#E0663C", "#6E6353"),
]
VAR = dict(bg="var(--bg)", p="var(--p)", s="var(--s)", t="var(--t)")


def paleta(kod):
    _, _, bg, p, s, t = next(x for x in PALETY if x[0] == kod)
    return dict(bg=bg, p=p, s=s, t=t)


# ---------- písma ----------
def _nacti(zaznam):
    kod, jmeno, soubor, osy, _ = zaznam
    sklad = ZDE / ".cache"; sklad.mkdir(exist_ok=True)
    klic = sklad / (soubor + "-" + "-".join(f"{a}{b}" for a, b in (osy or {}).items()))
    if klic.with_suffix(".ttf").exists() and klic.with_suffix(".woff2").exists():
        return kod, klic.with_suffix(".ttf").read_bytes(), klic.with_suffix(".woff2").read_bytes()
    casti = []
    for j in (soubor, soubor.replace("-latin-", "-latin-ext-")):
        f = TTFont(FONTY / f"{j}.woff2")
        if osy:
            f = instantiateVariableFont(f, osy)
        f.flavor = None
        b = io.BytesIO(); f.save(b); b.seek(0)
        casti.append(b)
    f = Merger().merge(casti)
    b = io.BytesIO(); f.save(b)
    znaky = "".join(map(chr, range(32, 127))) + "áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ„“–\u00a0²"
    o = subset.Options(); o.flavor = "woff2"; o.layout_features = ["kern", "liga", "mark", "mkmk", "ccmp", "locl"]
    s = subset.Subsetter(o); s.populate(text=znaky); s.subset(f); f.flavor = "woff2"
    w = io.BytesIO(); f.save(w)
    klic.with_suffix(".ttf").write_bytes(b.getvalue()); klic.with_suffix(".woff2").write_bytes(w.getvalue())
    return kod, b.getvalue(), w.getvalue()


class Pismo(v1.Pismo):
    def __init__(self, data):
        self.f = TTFont(io.BytesIO(data))
        self.hb = hb.Font(hb.Face(data))
        self.gs, self.poradi = self.f.getGlyphSet(), self.f.getGlyphOrder()
        self.upm = self.f["head"].unitsPerEm
        from fontTools.pens.boundsPen import BoundsPen
        bp = BoundsPen(self.gs); self.gs[self.f.getBestCmap()[ord("H")]].draw(bp)
        self.cap = bp.bounds[3]


P, WEB = {}, {}


def slovo(kod, text, vyska, x, y, barva, pr=0):
    _, lo, _ = P[kod].krivky(text, vyska, 0, y, pr)
    d, _, hi = P[kod].krivky(text, vyska, x - lo, y, pr)
    if kod == "19":  # Handjet je ze stovek překrytých čtverečků, tady se slijí do jednoho obrysu
        d = sluc(d)
    return cesta(d, barva), hi


_slouceno = {}


def sluc(d):
    if d not in _slouceno:
        cesta_ = pathops.Path()
        parse_path(d, cesta_.getPen())
        cesta_.simplify(fix_winding=True, keep_starting_points=False)
        pen = SVGPathPen(None, ntos=n); cesta_.draw(pen)
        _slouceno[d] = pen.getCommands()
    return _slouceno[d]


# ---------- značky na plátně 256, barvy: bg podklad, p hlavní, s akcent, t doplněk ----------
r = lambda x, y, w, h, c, rx=0: f'<rect x="{n(x)}" y="{n(y)}" width="{n(w)}" height="{n(h)}"{f" rx={chr(34)}{n(rx)}{chr(34)}" if rx else ""} fill="{c}"/>'
k = lambda x, y, q, c: f'<circle cx="{n(x)}" cy="{n(y)}" r="{n(q)}" fill="{c}"/>'
eo = lambda d, c: f'<path fill="{c}" fill-rule="evenodd" d="{d}"/>'
RR = lambda q: f"M{q} 0H{256-q}A{q} {q} 0 0 1 256 {q}V{256-q}A{q} {q} 0 0 1 {256-q} 256H{q}A{q} {q} 0 0 1 0 {256-q}V{q}A{q} {q} 0 0 1 {q} 0Z"
U_OTVOR = "M40 64H80V146a22 22 0 0 0 44 0V64H164V146a62 62 0 0 1 -124 0Z"


def zn_D(c, mono=False):
    if mono:
        return eo(RR(36) + U_OTVOR + "M178 176a30 30 0 1 0 60 0a30 30 0 1 0 -60 0Z", c["p"])
    return eo(RR(36) + U_OTVOR, c["p"]) + k(204, 176, 32, c["s"])


def zn_E(c, mono=False):
    ram = RR(48) + "M40 40V216H216V40Z"
    if mono:
        return eo(ram, c["p"]) + cesta("M56 136H200V200H56Z", c["p"])
    return eo(ram, c["p"]) + cesta("M64 58H192L200 128H56Z", c["t"]) + cesta("M56 128H200V200H56Z", c["s"])


def vlysy(sirka, vyska, m, g, posun=(0, 0), novy=(1, 1), barvy=("t", "t", "p")):
    """Stromeček z vlysů 3 : 1 oříznutý do obdélníku."""
    out = {"t": "", "p": "", "s": ""}
    R = int(max(sirka, vyska) / m) + 8
    for i in range(-R, R):
        for j in range(-R // 6 - 1, R // 6 + 2):
            for q, (x, y, w, h) in enumerate([(i + 6 * j, i, 3, 1), (i + 3 + 6 * j, i - 2, 1, 3)]):
                a, b = (x + posun[0]) * m, (y + posun[1]) * m
                x0, y0, x1, y1 = max(a, 0), max(b, 0), min(a + w * m - g, sirka), min(b + h * m - g, vyska)
                if x1 - x0 > 1 and y1 - y0 > 1:
                    b_ = "s" if (x, y) == novy else barvy[(i * 2 + q + j) % len(barvy)]
                    out[b_] += f"M{n(x0)} {n(y0)}H{n(x1)}V{n(y1)}H{n(x0)}Z"
    return out


def zn_F(c, mono=False):
    o = vlysy(256, 256, 68, 16)
    return "".join(cesta(d, c["p"] if mono else c[b]) for b, d in o.items() if d)


def zn_G(c, mono=False):
    s, g, o, jina = 58, 8, "", ""
    for y, rada in enumerate(("#..#", "#..o", "#..#", "q##w")):
        for x, z in enumerate(rada):
            X, Y = x * (s + g), y * (s + g)
            if z == "#": o += f"M{X} {Y}H{X+s}V{Y+s}H{X}Z"
            if z == "o": jina = f"M{X} {Y}H{X+s}V{Y+s}H{X}Z"
            if z == "q": o += f"M{X} {Y}H{X+s}V{Y+s}A{s} {s} 0 0 1 {X} {Y}Z"
            if z == "w": o += f"M{X} {Y}H{X+s}A{s} {s} 0 0 1 {X} {Y+s}Z"
    return cesta(o, c["p"]) + cesta(jina, c["p"] if mono else c["s"])


def zn_H(c, mono=False, uhel=90):
    if uhel != 90:
        a = math.radians(uhel)
        kridlo = f'<g transform="rotate({90-uhel} 40 216)">{cesta("M40 48H72V216H40Z", c["s"])}</g>' if uhel else cesta("M40 184H208V216H40Z", c["s"])
        x, y = 40 + 176 * math.cos(a), 216 - 176 * math.sin(a)
        vysec = f"M40 216H216A176 176 0 0 0 {n(x)} {n(y)}Z" if uhel else ""
        return cesta("M0 0H256V256H0Z", c["p"]) + (cesta(vysec, c["bg"]) if vysec else "") + kridlo
    if mono:
        return eo("M0 0H256V256H0ZM88 216H216A176 176 0 0 0 88 46.6Z M40 40V216H56V40Z", c["p"])
    return eo("M0 0H256V256H0ZM40 216H216A176 176 0 0 0 40 40Z", c["p"]) + cesta("M40 40H72V216H40Z", c["s"])


def paska_d(x0, y0, x1, y1, w, seed, zubu=6):
    rnd = random.Random(seed)
    L, a = math.hypot(x1 - x0, y1 - y0), math.atan2(y1 - y0, x1 - x0)
    A = [(rnd.uniform(-7, 7) if i % 2 else rnd.uniform(4, 12), -w / 2 + w * i / zubu) for i in range(zubu + 1)]
    B = [(L + (rnd.uniform(-7, 7) if i % 2 else rnd.uniform(-12, -4)), w / 2 - w * i / zubu) for i in range(zubu + 1)]
    t = lambda x, y: (x0 + x * math.cos(a) - y * math.sin(a), y0 + x * math.sin(a) + y * math.cos(a))
    return "M" + "L".join(f"{n(px)} {n(py)}" for px, py in (t(*q) for q in A[::-1] + B[::-1])) + "Z"


def zn_I(c, mono=False):
    svisle = paska_d(44, 4, 40, 226 if not mono else 166, 72, 5) + paska_d(210, 6, 215, 246 if not mono else 164, 72, 6)
    return cesta(svisle, c["p"] if mono else c["s"]) + cesta(paska_d(4, 215, 252, 210, 76, 7), c["p"])


def oblouk_st(pismo, text, vyska, x, y):
    """Oblouk mezi s a t. Vrací cestu, nebo prázdno, když název „st“ nemá."""
    i = text.lower().find("st")
    if i < 0:
        return ""
    f = P[pismo]
    _, _, konec_s = f.krivky(text[: i + 1], vyska, x, y)
    _, s0, s1 = f.krivky(text[i], vyska, 0, 0)
    _, t0, t1 = f.krivky(text[i + 1], vyska, 0, 0)
    _, _, konec_t = f.krivky(text[: i + 2], vyska, x, y)
    xs, xt = konec_s - (s1 - s0) * .2, konec_t - (t1 - t0) * .5
    ys, yt = y - vyska * .66, y - vyska * .9
    v, tl = y - vyska * 1.36, vyska * .085
    return (f"M{n(xs)} {n(ys)}C{n(xs)} {n(v)} {n(xt)} {n(v)} {n(xt)} {n(yt)}H{n(xt-vyska*.04)}"
            f"C{n(xt-vyska*.05)} {n(v+tl*1.33)} {n(xs+vyska*.05)} {n(v+tl*1.33)} {n(xs+vyska*.04)} {n(ys)}Z")


def zn_J(c, mono=False):
    v = 200
    _, lo, hi = P["13"].krivky("st", v, 0, 0)
    x = (256 - (hi - lo)) / 2 - lo
    d, _, _ = P["13"].krivky("st", v, x, 250)
    return cesta(d, c["p"]) + cesta(oblouk_st("13", "st", v, x, 250), c["p"] if mono else c["s"])


def zn_K(c, mono=False, mala=False):
    if mala:
        return eo("M0 0H256V256H0ZM32 32V224H224V32Z", c["p"]) + cesta("M64 64H96V160H160V64H192V192H64Z", c["s"] if not mono else c["p"])
    t = 10
    linky = (f"M12 12H244V244H12ZM{12+t} {12+t}V{178-t/2}H{244-t}V{12+t}ZM{12+t} {178+t/2}V{244-t}H{150-t/2}V{178+t/2}ZM{150+t/2} {178+t/2}V{244-t}H{244-t}V{178+t/2}Z")
    body = "".join(k(x, y, 12, c["p"]) for x, y in [(17, 17), (239, 17), (239, 239), (17, 239), (17, 178), (239, 178), (150, 178), (150, 239)])
    return eo(linky, c["p"]) + body + cesta("M72 44H102V108a26 26 0 0 0 52 0V44H184V108a56 56 0 0 1 -112 0Z", c["p"]) + r(168, 195, 56, 28, c["p"] if mono else c["s"])


def zn_L(c, mono=False):
    o, x = "", 0
    for t, b in ((36, "p"), (32, "s"), (28, "t")):
        tl = t - (10 if mono else 0)
        a = 128 - x; i = a - tl
        d = f"M{x} 0H{x+tl}V128A{i} {i} 0 0 0 {256-x-tl} 128V0H{256-x}V128A{a} {a} 0 0 1 {x} 128Z"
        o += cesta(d, c["p"] if mono else c[b]); x += t
    return o


def zn_A(c, mono=False): return v1.a_znak(c["p"], c["p"] if mono else c["s"], mono)
def zn_B(c, mono=False): return v1.b_znak(c["p"] if mono else c["s"])
def zn_C(c, mono=False): return v1.c_znak(c["p"], c["p"] if mono else c["s"])


# ---------- hlavní loga ----------
def vedle(zn, pismo, text, vyska, c, mono=False, mezera=60, pr=0):
    s, konec = slovo(pismo, text, vyska, 256 + mezera, (256 + vyska) / 2, c["p"], pr)
    return konec, 256, zn(c, mono) + s


def hl_D(c, mono=False):
    s, konec = slovo("09", TITUL, 150, 72, 203, c["p"])
    W = konec + 40 + 168
    stitek = f"M32 32H{n(konec+40)}V224H32Z"
    q = 34
    deska = f"M{q} 0H{n(W-q)}A{q} {q} 0 0 1 {n(W)} {q}V{256-q}A{q} {q} 0 0 1 {n(W-q)} 256H{q}A{q} {q} 0 0 1 0 {256-q}V{q}A{q} {q} 0 0 1 {q} 0Z"
    kx = W - 86
    knof = f"M{n(kx-50)} 128a50 50 0 1 0 100 0a50 50 0 1 0 -100 0Z"
    if mono:
        return W, 256, eo(deska + stitek + knof, c["p"]) + s
    return W, 256, eo(deska + stitek, c["p"]) + s + k(kx, 128, 50, c["s"])


def hl_I(c, mono=False):
    s, konec = slovo("07", NAZEV, 168, 70, 214, c["bg"], 4)
    if mono:  # název je v pásce skutečný otvor
        d = re.search(r' d="([^"]+)"', s).group(1)
        return konec + 70, 256, eo(paska_d(6, 134, konec + 64, 126, 236, 11, 10) + d, c["p"])
    return konec + 70, 256, cesta(paska_d(6, 134, konec + 64, 126, 236, 11, 10), c["s"]) + s


def hl_J(c, mono=False):
    v, y = 190, 290
    s, konec = slovo("13", TITUL, v, 0, y, c["p"])
    _, lo, _ = P["13"].krivky(TITUL, v, 0, y)
    return konec, 296, s + cesta(oblouk_st("13", TITUL, v, -lo, y), c["p"] if mono else c["s"])


def hl_K(c, mono=False):
    a = c["p"] if mono else c["s"]
    s, konec = slovo("18", NAZEV, 132, 62, 192, c["p"])
    W, t = konec + 62, 6
    p1, x1 = slovo("18", "rekonstrukce bytů", 34, 62, 317, c["p"])
    p2, _ = slovo("18", "1 : 1", 34, W - 300, 317, a)
    xs = W - 348
    ram = (f"M12 12H{n(W-12)}V368H12ZM{12+t} {12+t}V{252-t/2}H{n(W-12-t)}V{12+t}ZM{12+t} {252+t/2}V{368-t}H{n(xs-t/2)}V{252+t/2}Z"
           f"M{n(xs+t/2)} {252+t/2}V{368-t}H{n(W-12-t)}V{252+t/2}Z")
    body = "".join(k(x, y, 11, c["p"]) for x, y in [(15, 15), (W - 15, 15), (W - 15, 365), (15, 365), (15, 252), (W - 15, 252), (xs, 252), (xs, 365)])
    return W, 380, eo(ram, c["p"]) + body + s + p1 + p2


SMERY = {
    "D": dict(jm="Zvonek", sl="zvonek", pal="1", zn=zn_D, hl=hl_D, pi="09"),
    "E": dict(jm="Vypínač", sl="vypinac", pal="5", zn=zn_E, hl=lambda c, m=False: vedle(zn_E, "03", NAZEV.lower(), 196, c, m), pi="03"),
    "F": dict(jm="Parkety", sl="parkety", pal="3", zn=zn_F, hl=lambda c, m=False: vedle(zn_F, "12", TITUL, 186, c, m), pi="12"),
    "G": dict(jm="Obklad", sl="obklad", pal="6", zn=zn_G, hl=lambda c, m=False: vedle(zn_G, "19", NAZEV, 256, c, m), pi="19"),
    "H": dict(jm="Dveře", sl="dvere", pal="4", zn=zn_H, hl=lambda c, m=False: vedle(zn_H, "01", NAZEV, 150, c, m), pi="01"),
    "I": dict(jm="Páska", sl="paska", pal="2", zn=zn_I, hl=hl_I, pi="07"),
    "J": dict(jm="Spoj", sl="spoj", pal="1", zn=zn_J, hl=hl_J, pi="13"),
    "K": dict(jm="Razítko", sl="razitko", pal="1", zn=zn_K, hl=hl_K, pi="18"),
    "L": dict(jm="Vrstvy", sl="vrstvy", pal="4", zn=zn_L, hl=lambda c, m=False: vedle(zn_L, "10", NAZEV.lower(), 176, c, m), pi="10"),
}
INV = {"1": "7", "2": "7", "3": "7", "4": "7", "5": "7", "6": "7"}


def inverzni(kod):
    c, t = paleta(SMERY[kod]["pal"]), paleta("7")
    return dict(bg=c["p"], p=c["bg"] if kod != "I" else t["p"], s=c["s"], t=c["t"])


def fav(kod, c):
    return zn_K(c, mala=True) if kod == "K" else SMERY[kod]["zn"](c)


# ---------- ukázky ----------
def uk_D(c):
    W, H, o = 1200, 620, ""
    o += f'<rect width="{W}" height="{H}" rx="26" fill="{c["p"]}"/>'
    for i in range(10):
        x, y = 50 + (i % 2) * 560, 50 + (i // 2) * 106
        nas = i == 5
        o += r(x, y, 400, 78, c["bg"] if nas else c["t"], 4) + k(x + 470, y + 39, 30, c["s"] if nas else "#4A4238")
        o += slovo("09", TITUL if nas else f"byt {i+1}", 44 if nas else 32, x + 26, y + (61 if nas else 55), c["p"] if nas else "#5E5547")[0]
    return svg(W, H, o, "Zvonkové tablo, jedna jmenovka svítí")


def uk_F(c):
    o = vlysy(1200, 620, 62, 6, (2, 3), (8, 2), ("t", "t", "p", "t", "t"))
    return svg(1200, 620, r(0, 0, 1200, 620, c["bg"]) + "".join(cesta(d, c[b]) for b, d in o.items()), "Stromečkový vzor s jedním novým vlysem")


def uk_G(c):
    s, g, o = 58, 5, {"p": "", "t": "", "s": ""}
    mot = ("#..#", "#..#", "#..#", "q##w")
    for y in range(10):
        for x in range(20):
            X, Y = x * (s + g), y * (s + g)
            mx, my = (x - 1) % 5, (y - 1) % 5
            z = mot[my][mx] if mx < 4 and my < 4 else "."
            b = "t"
            d = f"M{X} {Y}H{X+s}V{Y+s}H{X}Z"
            if z != ".":
                b = "p"
                if (x, y) == (9, 7): b = "s"
                if z == "q": d = f"M{X} {Y}H{X+s}V{Y+s}A{s} {s} 0 0 1 {X} {Y}Z"
                if z == "w": d = f"M{X} {Y}H{X+s}A{s} {s} 0 0 1 {X} {Y+s}Z"
            o[b] += d
    return svg(1200, 620, r(0, 0, 1200, 640, c["bg"]) + "".join(cesta(d, c[b]) for b, d in o.items()), "Obložená stěna se znakem U")


def uk_H(c):
    o = "".join(f'<g transform="translate({i*300} 0)">{zn_H(c, uhel=u)}</g>' for i, u in enumerate((0, 30, 60, 90)))
    return svg(1156, 256, o, "Dveře se ve čtyřech krocích otevírají")


def uk_I(c):
    o, y = "", 80
    for i, (t, x, dy, b) in enumerate([("tady bude kuchyň", 60, -10, "s"), ("nesahat, schne", 470, 12, "p"), ("bourá se v úterý", 130, 8, "p"), ("hotovo", 700, -14, "s")]):
        s, konec = slovo("07", t.upper(), 66, x + 44, y + 33 + (dy / 2 if dy else 0), c["bg"] if b == "s" else c["bg"], 2)
        ang = math.degrees(math.atan2(dy, konec + 44 - x))
        o += cesta(paska_d(x, y - dy / 2 + 0, konec + 44, y + dy / 2, 118, 20 + i, 7), c[b])
        o += f'<g transform="rotate({ang:.2f} {n((x+konec+44)/2)} {y})">{slovo("07", t.upper(), 66, x + 44, y + 33, c["bg"], 2)[0]}</g>'
        y += 152
    return svg(1200, 620, o, "Pásky s nápisy ze stavby")


def uk_J(c):
    o, y = "", 128
    for t, x in (("stěna", 0), ("místnost", 640), ("prostor", 0), ("jistota", 640), ("stůl", 0), ("nový stav", 640)):
        s, _ = slovo("13", t, 104, x, y, c["p"])
        _, lo, _ = P["13"].krivky(t, 104, 0, y)
        o += s
        # oblouk u každého „st“ ve slově
        i = t.rfind("st")
        pred, zb = t[:i], t[i:]
        posun = P["13"].krivky(t[: i + 1], 104, x - lo, y)[2] - P["13"].krivky(zb[:1], 104, 0, y)[2]
        o += cesta(oblouk_st("13", zb, 104, posun, y), c["s"])
        if x: y += 190
    return svg(1330, 540, o, "Slova se spojeným st")


def uk_K(c):
    W, H, t = 1200, 560, 3
    ys, o = [2, 180, 300, 420, 558], ""
    L = f'stroke="{c["p"]}" stroke-width="{t}" fill="none"'
    o += f'<path d="M10 10H1190V550H10ZM10 190H1190M10 310H1190M10 430H1190M600 190V550M900 190V550" {L}/>'
    for x in (10, 600, 900, 1190):
        for y in (10, 190, 310, 430, 550):
            if not (y == 10 and x in (600, 900)): o += k(x, y, 7, c["p"])
    o += slovo("18", NAZEV, 74, 46, 138, c["p"])[0]
    bun = [(46, 190, "nabídka", "[DOPLNIT]"), (636, 190, "datum", "[DOPLNIT]"), (936, 190, "měřítko", "1 : 1"),
           (46, 310, "byt", "[DOPLNIT adresu]"), (636, 310, "plocha", "[DOPLNIT]"), (936, 310, "termín", "[DOPLNIT]"),
           (46, 430, "rozsah prací", "[DOPLNIT]"), (636, 430, "cena", "[DOPLNIT]"), (936, 430, "platí do", "[DOPLNIT]")]
    for x, y, a, b in bun:
        o += slovo("18", a, 15, x, y + 42, c["p"])[0] + slovo("18", b, 21, x, y + 88, c["s"] if b == "1 : 1" else c["p"])[0]
    return svg(W, H, o, "Hlavička cenové nabídky jako rohové razítko")


def uk_L(c):
    o = ""
    for y in range(3):
        for x in range(6):
            o += f'<g transform="translate({x*200} {y*200}) scale(.78125){" rotate(180 128 128)" if (x+y)%2 else ""}">{zn_L(c)}</g>'
    return svg(1200, 600, o, "Vzor z vrstvených oblouků")


# ---------- výstup ----------
def uloz(slozka, jmeno, w, h, obsah):
    d = ZDE / slozka; d.mkdir(exist_ok=True)
    (d / f"{jmeno}.svg").write_text(svg(w, h, obsah) + "\n", "utf-8")


def main():
    with ProcessPoolExecutor() as ex:
        for kod, plne, web in ex.map(_nacti, PISMA):
            P[kod], WEB[kod] = Pismo(plne), web
    H = {}
    cer = dict(bg="#FFFFFF", p="#000000", s="#000000", t="#000000")
    for kod, S in SMERY.items():
        c, ci, sl = paleta(S["pal"]), inverzni(kod), f"smer-{kod.lower()}-{S['sl']}"
        uloz(sl, "hlavni", *S["hl"](c)); uloz(sl, "hlavni-jednobarevna", *S["hl"](cer, True)); uloz(sl, "hlavni-inverzni", *S["hl"](ci))
        uloz(sl, "znacka", 256, 256, S["zn"](c)); uloz(sl, "znacka-jednobarevna", 256, 256, S["zn"](cer, True))
        uloz(sl, "znacka-inverzni", 256, 256, S["zn"](ci)); uloz(sl, "favicon", 256, 256, fav(kod, c))
        H[f"{kod}_HL"] = svg(*S["hl"](c)); H[f"{kod}_INV"] = svg(*S["hl"](ci))
        H[f"{kod}_MONO"] = svg(*S["hl"](dict(cer, p="#1F1B16"), True))
        H[f"{kod}_ZN"] = svg(256, 256, S["zn"](c)); H[f"{kod}_FAV"] = svg(256, 256, fav(kod, c))
        H[f"{kod}_BARVY"] = f'--bg:{c["bg"]};--p:{c["p"]};--s:{c["s"]};--t:{c["t"]}'
        H[f"{kod}_IP"] = ci["bg"]
        if f"uk_{kod}" in globals(): H[f"{kod}_UK"] = globals()[f"uk_{kod}"](c)
    c = paleta("5")
    H["E_VYP"] = svg(256, 256, zn_E(dict(c, p="#F3ECDD", bg="#1F1B16", s="#4A4238", t="#6E6353")))
    H["E_ZAP"] = svg(256, 256, zn_E(dict(c, s="#FFFFFF", bg="#F2B632", t="#C98F1A")))
    znacky = {z: svg(256, 256, f(VAR), z) for z, f in
              dict(A=zn_A, B=zn_B, C=zn_C, **{a: b["zn"] for a, b in SMERY.items()}).items()}
    jmena = dict(A="Nový stav", B="Na míru", C="Jádro", **{a: b["jm"] for a, b in SMERY.items()})
    vychozi = dict(A=("04", "1"), B=("05", "1"), C=("06", "2"), **{a: (b["pi"], b["pal"]) for a, b in SMERY.items()})
    H["DATA"] = json.dumps(dict(nazev=TITUL, znacky=znacky, jmena=jmena, vychozi=vychozi,
                                pisma=[[p[0], p[1]] for p in PISMA], palety=PALETY), ensure_ascii=False).replace("</", "<\\/")
    H["FONTFACE"] = "\n".join(f'@font-face{{font-family:"P{q}";font-display:swap;src:url(data:font/woff2;base64,{base64.b64encode(w).decode()}) format("woff2")}}' for q, w in WEB.items())
    H["PISMA_CSS"] = v1.pismo_css()
    H["VZORNIK"] = "".join(
        f'<li><button type="button" data-pismo="{q}" aria-label="Vyzkoušet písmo {q} {j} ve skládačce"><span class="cislo">{q}</span>'
        f'<span class="ukazka" style="font-family:P{q}">{TITUL}</span></button>'
        f'<p style="font-family:P{q}" class="kun">Příliš žluťoučký kůň</p><p><b>{j}.</b> {poz}</p></li>' for q, j, _, _, poz in PISMA)
    H["PREHLED"] = "".join(f'<a href="#{q.lower()}" style="background:{paleta(S["pal"])["bg"]};color:{paleta(S["pal"])["p"]}"><span>{q} {S["jm"]}</span>{H[q+"_HL"]}</a>' for q, S in SMERY.items())
    H["FAVICON"] = "data:image/svg+xml;base64," + base64.b64encode(svg(256, 256, zn_H(paleta("1"))).encode()).decode()
    H["NAZEV"] = NAZEV
    sab = (ZDE / "sablona.html").read_text("utf-8")
    for a, b in H.items():
        sab = sab.replace("{{" + a + "}}", b)
    assert "{{" not in sab, set(re.findall(r"\{\{\w+\}\}", sab))
    assert "\u2014" not in sab
    (ZDE / "index.html").write_text(v1.nbsp(sab), "utf-8")
    print("Hotovo:", ZDE / "index.html", round((ZDE / "index.html").stat().st_size / 1024), "kB")


if __name__ == "__main__":
    main()
