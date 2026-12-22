#!/usr/bin/env python3
"""Sestaví SVG soubory a prezentační stránku pro navrhy/logo/v1.

Název značky se bere ze znacka.json v kořeni repozitáře.
Potřebuje: pip install fonttools brotli uharfbuzz
Spuštění:  python3 navrhy/logo/v1/sestavit.py
"""
import base64, io, json, re
from pathlib import Path
import uharfbuzz as hb
from fontTools import subset
from fontTools.merge import Merger
from fontTools.pens.boundsPen import BoundsPen
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.pens.transformPen import TransformPen
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

ZDE = Path(__file__).resolve().parent
KOREN = ZDE.parents[2]
FONTY = KOREN / "pisma" / "zdroj"
Z = json.loads((KOREN / "znacka.json").read_text("utf-8"))
NAZEV, C1, C2 = Z["nazev"], Z["nazevCast1"], Z["nazevCast2"]

KREM, INK, CIHLA, CIHLA2, ZELENA, OMITKA = "#F3ECDD", "#1F1B16", "#C8502B", "#AD4322", "#4C5A45", "#D9CFBE"
CERNA, BILA = "#000000", "#FFFFFF"


def n(v):
    return f"{v:.2f}".rstrip("0").rstrip(".") or "0"


# ---------- písmo na křivky ----------
class Pismo:
    def __init__(self, soubor, osy):
        # základní a rozšířená latinka jsou dva soubory, tady se spojí kvůli háčkům a čárkám v názvu
        casti = []
        for jmeno in (soubor, soubor.replace("-latin-", "-latin-ext-")):
            f = instantiateVariableFont(TTFont(FONTY / jmeno), osy)
            f.flavor = None
            c = io.BytesIO()
            f.save(c)
            c.seek(0)
            casti.append(c)
        self.f = Merger().merge(casti)
        b = io.BytesIO()
        self.f.save(b)
        self.hb = hb.Font(hb.Face(b.getvalue()))
        self.gs, self.poradi = self.f.getGlyphSet(), self.f.getGlyphOrder()
        self.upm, self.cap = self.f["head"].unitsPerEm, self.f["OS/2"].sCapHeight

    def krivky(self, text, vyska, x=0, y=0, prostrkani=0):
        """Vrátí (cesta, levý okraj, pravý okraj). vyska = výška verzálek, y = účaří."""
        s = vyska / self.cap
        buf = hb.Buffer()
        buf.add_str(text)
        buf.guess_segment_properties()
        hb.shape(self.hb, buf, {"kern": True})
        d, cx, lo, hi = "", x, None, None
        for i, p in zip(buf.glyph_infos, buf.glyph_positions):
            g = self.poradi[i.codepoint]
            pen = SVGPathPen(self.gs, ntos=n)
            self.gs[g].draw(TransformPen(pen, (s, 0, 0, -s, cx + p.x_offset * s, y)))
            d += pen.getCommands()
            bp = BoundsPen(self.gs)
            self.gs[g].draw(bp)
            if bp.bounds:
                lo = cx + bp.bounds[0] * s if lo is None else lo
                hi = cx + bp.bounds[2] * s
            cx += p.x_advance * s + prostrkani
        return d, lo, hi


INSTR = Pismo("instrument-sans-latin-standard-normal.woff2", {"wght": 700, "wdth": 100})
BRICO = Pismo("bricolage-grotesque-latin-standard-normal.woff2", {"wght": 800, "wdth": 100, "opsz": 96})
FAMIL = Pismo("familjen-grotesk-latin-wght-normal.woff2", {"wght": 700})


def cesta(d, barva):
    return f'<path fill="{barva}" d="{d}"/>'


def svg(w, h, obsah, titul=NAZEV, atr="", x=0, y=0):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{n(x)} {n(y)} {n(w)} {n(h)}" '
            f'role="img" aria-label="{titul}"{(" " + atr) if atr else ""}>{obsah}</svg>')


# ---------- A: Nový stav ----------
A_ZDI = "M0 0H48V208H208V0H256V256H0Z"
A_NOVA = "M96 0H208V32H128V128H96Z"          # nová příčka se dotýká staré zdi
A_NOVA_MONO = "M96 0H192V32H128V128H96Z"     # jednobarevně ji drží spára 16


def a_znak(zdi=INK, nova=CIHLA, mono=False):
    return cesta(A_ZDI, zdi) + cesta(A_NOVA_MONO if mono else A_NOVA, nova)


def a_slovo(vyska, x, y, c1, c2):
    d1, lo, _ = INSTR.krivky(C1.lower(), vyska, 0, y)
    d1, _, _ = INSTR.krivky(C1.lower(), vyska, x - lo, y)
    # celé slovo kvůli vyrovnání mezi částmi
    _, _, konec = INSTR.krivky(NAZEV.lower(), vyska, x - lo, y)
    _, l2, h2 = INSTR.krivky(C2.lower(), vyska, 0, y)
    d2, _, _ = INSTR.krivky(C2.lower(), vyska, konec - h2, y)
    return cesta(d1, c1) + cesta(d2, c2), konec


def a_hlavni(c1=INK, c2=CIHLA, mono=False):
    s, konec = a_slovo(204, 332, 238, c1, c2)
    return konec, 256, a_znak(c1, c2, mono) + s


# ---------- B: Na míru ----------
B_T, B_H, B_R = 62.8, 256, 84      # dřík podle písma, výška, poloměr


def b_u(w, h=B_H, t=None, r=None):
    k = h / B_H
    t, r = t or B_T * k, r or B_R * k
    ri = r - t * .62
    b = h - t * .9
    return (f"M0 0H{n(t)}V{n(b-ri)}Q{n(t)} {n(b)} {n(t+ri)} {n(b)}H{n(w-t-ri)}Q{n(w-t)} {n(b)} {n(w-t)} {n(b-ri)}V0H{n(w)}"
            f"V{n(h-r)}C{n(w)} {n(h-r*.36)} {n(w-r*.36)} {n(h)} {n(w-r)} {n(h)}H{n(r)}C{n(r*.36)} {n(h)} 0 {n(h-r*.36)} 0 {n(h-r)}Z")


def b_kota(x1, x2, y, tl, r):
    kruh = lambda cx: f"M{n(cx-r)} {n(y)}a{n(r)} {n(r)} 0 1 0 {n(2*r)} 0a{n(r)} {n(r)} 0 1 0 {n(-2*r)} 0Z"
    a, b = x1 + r * 1.35, x2 - r * 1.35
    return kruh(a) + kruh(b) + f"M{n(a)} {n(y-tl/2)}V{n(y+tl/2)}H{n(b)}V{n(y-tl/2)}Z"


def b_znak(barva=CIHLA, w=256, h=192):
    t = B_T * h / B_H
    return f'<g transform="translate(0 {n((256-h)/2)})">{cesta(b_u(w, h) + b_kota(t, w - t, h * .36, 10, 14), barva)}</g>'


def b_favicon(barva=CIHLA, kota=None):
    # vlastní kresba na mřížce 16 px, bez bodů
    return cesta("M0 32H48V176H208V32H256V224H0Z", barva) + cesta("M64 80H192V112H64Z", kota or barva)


def b_zbytek(h):
    """Zbytek slova za U: cesta od x=0, šířka. h = výška verzálek."""
    _, lo, hi = BRICO.krivky(NAZEV[1:], h, 0, h, h * -.012)
    d, _, hi = BRICO.krivky(NAZEV[1:], h, -lo, h, h * -.012)
    return d, hi


def b_hlavni(barva=CIHLA, u=560):
    d, w = b_zbytek(B_H)
    mez = 25
    # 6 jednotek nahoře a dole pro přesah oblých písmen
    return u + mez + w, 268, ('<g transform="translate(0 6)">' + cesta(b_u(u) + b_kota(B_T, u - B_T, 88, 9, 13), barva)
                              + f'<g transform="translate({n(u+mez)} 0)">{cesta(d, barva)}</g></g>')


# ---------- C: Jádro ----------
# jedna spojená plocha; druhá část cesty je spára (zdi) kolem jádra
C_POKOJE = "M0 0H64V16H80V0H256V176H240V192H256V256H0Z M64 48V192H208V176H192V80H80V48Z"
C_JADRO = "M80 96H176V176H80Z"


def c_znak(p=ZELENA, j=CIHLA):
    return cesta(C_POKOJE, p) + cesta(C_JADRO, j)


def obd(sez, g=16, dx=0, dy=0):
    return "".join(f"M{n(x*g+dx)} {n(y*g+dy)}H{n(X*g+dx)}V{n(Y*g+dy)}H{n(x*g+dx)}Z" for x, y, X, Y in sez)


C_RODINA = [
    ([(0, 0, 9, 9), (9, 7, 16, 9), (0, 10, 5, 16), (6, 10, 16, 16), (1, 9, 3, 10), (12, 9, 14, 10)], [(10, 0, 16, 6)]),
    ([(0, 0, 6, 16), (7, 0, 16, 8), (7, 14, 16, 16), (6, 14, 7, 16), (6, 2, 7, 4)], [(7, 9, 16, 13)]),
    ([(0, 0, 10, 7), (0, 8, 10, 16), (11, 8, 16, 16), (2, 7, 4, 8), (10, 12, 11, 14)], [(11, 0, 16, 7)]),
]


def c_slovo(h, x, y, barva, text=None):
    t = text or NAZEV.capitalize()
    _, lo, _ = FAMIL.krivky(t, h, 0, y)
    d, _, hi = FAMIL.krivky(t, h, x - lo, y)
    return cesta(d, barva), hi


def c_hlavni(p=ZELENA, j=CIHLA, slovo=INK, text=None):
    s, konec = c_slovo(182, 324, 219, slovo, text)
    return konec, 256, c_znak(p, j) + s


# ---------- soubory ----------
def uloz(slozka, jmeno, w, h, obsah):
    p = ZDE / slozka
    p.mkdir(exist_ok=True)
    (p / f"{jmeno}.svg").write_text(svg(w, h, obsah) + "\n", "utf-8")


def soubory():
    a, b, c = "smer-a-novy-stav", "smer-b-na-miru", "smer-c-jadro"
    uloz(a, "hlavni", *a_hlavni())
    uloz(a, "hlavni-jednobarevna", *a_hlavni(CERNA, CERNA, True))
    uloz(a, "hlavni-inverzni", *a_hlavni(KREM, CIHLA))
    uloz(a, "znacka", 256, 256, a_znak())
    uloz(a, "znacka-jednobarevna", 256, 256, a_znak(CERNA, CERNA, True))
    uloz(a, "znacka-inverzni", 256, 256, a_znak(KREM, CIHLA))
    uloz(a, "favicon", 256, 256, a_znak())
    uloz(b, "hlavni", *b_hlavni())
    uloz(b, "hlavni-jednobarevna", *b_hlavni(CERNA))
    uloz(b, "hlavni-inverzni", *b_hlavni(KREM))
    uloz(b, "znacka", 256, 256, b_znak())
    uloz(b, "znacka-jednobarevna", 256, 256, b_znak(CERNA))
    uloz(b, "znacka-inverzni", 256, 256, b_znak(KREM))
    uloz(b, "favicon", 256, 256, b_favicon())
    uloz(c, "hlavni", *c_hlavni())
    uloz(c, "hlavni-jednobarevna", *c_hlavni(CERNA, CERNA, CERNA))
    uloz(c, "hlavni-inverzni", *c_hlavni(KREM, CIHLA, KREM))
    uloz(c, "znacka", 256, 256, c_znak())
    uloz(c, "znacka-jednobarevna", 256, 256, c_znak(CERNA, CERNA))
    uloz(c, "znacka-inverzni", 256, 256, c_znak(KREM, CIHLA))
    uloz(c, "favicon", 256, 256, c_znak())


# ---------- vizitky (jednotka = 0,1 mm, formát 90 x 50 mm) ----------
def txt(x, y, t, v, barva, trida="tx", kotva="start"):
    return f'<text class="{trida}" x="{x}" y="{y}" font-size="{v}" fill="{barva}" text-anchor="{kotva}">{t}</text>'


KONTAKT = ["[DOPLNIT jméno]", "[DOPLNIT telefon]", "[DOPLNIT e-mail]", "IČO [OVĚŘIT]"]


def kontakty(x, y, barva, r=40):
    return "".join(txt(x, y + i * r, t, 25 if i else 32, barva, "tb" if i == 0 else "tx") for i, t in enumerate(KONTAKT))


def karta_a():
    s, _ = a_slovo(74, 130, 392, INK, CIHLA)
    lic = (f'<rect width="900" height="500" fill="{KREM}"/>' + cesta("M0 0H60V440H840V0H900V500H0Z", INK)
           + cesta("M560 0H840V40H600V230H560Z", CIHLA) + s)
    rub = (f'<rect width="900" height="500" fill="{INK}"/><g transform="translate(700 70) scale(.5)">{a_znak(KREM, CIHLA)}</g>'
           + kontakty(70, 310, KREM))
    return lic, rub


def b_natazene(sirka, h, barva, kota_tl=4, kota_r=6):
    """Slovo natažené přesně na šířku. Vrací kresbu a světlou šířku U."""
    d, w = b_zbytek(h)
    k = h / B_H
    mez = 25 * k
    u = sirka - w - mez
    t = B_T * k
    return (cesta(b_u(u, h) + b_kota(t, u - t, h * .345, kota_tl, kota_r), barva)
            + f'<g transform="translate({n(u+mez)} 0)">{cesta(d, barva)}</g>'), u - 2 * t, t, u


def karta_b():
    g, svetla, t, u = b_natazene(780, 84, KREM, 3.4, 6)
    lic = (f'<rect width="900" height="500" fill="{CIHLA}"/><g transform="translate(60 350)">{g}</g>'
           + txt(n(60 + u / 2), 332, f"{svetla/10:.1f}".replace(".", ",") + " mm", 25, KREM, "tm", "middle"))
    rub = (f'<rect width="900" height="500" fill="{KREM}"/>'
           + cesta(b_kota(60, 840, 90, 3, 6), CIHLA)
           + f'<rect x="380" y="70" width="140" height="40" fill="{KREM}"/>' + txt(450, 98, "78 mm", 24, CIHLA2, "tm", "middle")
           + kontakty(60, 310, INK))
    return lic, rub


def karta_c():
    # půdorys na celou kartu, spára 14, okraj na spad
    pok = obd([(0, 0, 560, 170), (0, 184, 640, 500), (654, 184, 900, 500), (90, 170, 190, 184), (640, 330, 654, 420)], 1)
    s, _ = c_slovo(80, 60, 440, KREM)
    lic = (f'<rect width="900" height="500" fill="{KREM}"/>' + cesta(pok, ZELENA) + cesta("M574 0H900V170H574Z", CIHLA) + s)
    rub = (f'<rect width="900" height="500" fill="{OMITKA}"/><g transform="translate(700 70) scale(.5)">{c_znak()}</g>'
           + kontakty(60, 310, INK))
    return lic, rub


# ---------- auto (jednotka = 1 cm, obecná dodávka) ----------
KAROSERIE = ("M14 206L9 172Q8 144 30 136L82 118L130 50Q140 32 164 30L560 24Q583 24 585 46L588 206H512"
             "A44 44 0 0 0 424 206H142A44 44 0 0 0 54 206Z")


def kolo(x):
    return (f'<circle cx="{x}" cy="212" r="35" fill="{INK}"/><circle cx="{x}" cy="212" r="21" fill="{OMITKA}"/>'
            f'<circle cx="{x}" cy="212" r="5" fill="{INK}"/>')


def auto(idx, lak, polep, linka=INK):
    l = f'fill="none" stroke="{linka}" stroke-width="1.3" stroke-linejoin="round"'
    return svg(610, 262, (
        f'<defs><clipPath id="kar{idx}"><path d="{KAROSERIE}"/></clipPath></defs>'
        f'<path d="M0 247.5H610" stroke="{INK}" stroke-width="1.3"/>'
        f'<path d="{KAROSERIE}" fill="{lak}"/><g clip-path="url(#kar{idx})">{polep}</g>'
        f'<path d="M104 117L141 60Q146 52 156 52H190V117Z" fill="{INK}"/>'
        f'<path d="M97 124L98 168M197 40V206M97 124Q98 118 104 117" {l}/>'
        f'<path d="M172 134H189" stroke="{linka}" stroke-width="3" stroke-linecap="round"/>'
        f'<path d="M14 160L40 142L44 154L18 170Z" fill="{KREM}" stroke="{INK}" stroke-width="1.3"/>'
        f'<path d="{KAROSERIE}" fill="none" stroke="{INK}" stroke-width="2"/>' + kolo(98) + kolo(468)),
        "Boční pohled na dodávku s polepem")


def auto_a():
    s, _ = a_slovo(36, 238, 139, INK, CIHLA)
    p = (cesta("M197 0H215V190H570V0H600V210H197Z", INK) + cesta("M430 0H570V38H446V88H430Z", CIHLA) + s
         + txt(236.8, 166, "[DOPLNIT telefon]", 15, INK, "tb"))
    return auto("a", "#FBF7EE", p)


def auto_b():
    g, svetla, t, u = b_natazene(352, 37, KREM, 1.7, 2.8)
    p = (f'<g transform="translate(214 90)">{g}</g>'
         + txt(n(214 + u / 2), 82, f"{round(svetla)*10:,}".replace(",", " ") + " mm", 11, KREM, "tm", "middle")
         + txt(212.5, 154, "[DOPLNIT telefon]", 17, KREM, "tb"))
    return auto("b", CIHLA, p, KREM)


def auto_c():
    # půdorys přes zadní část vozu
    pok = [(410, 0, 505, 92), (410, 100, 530, 230), (538, 100, 600, 230), (430, 92, 452, 100), (530, 122, 538, 144)]
    s, _ = c_slovo(26.5, 213, 111, INK)
    p = (cesta(obd(pok, 1), ZELENA) + cesta("M513 0H600V92H513Z", CIHLA) + s
         + txt(211.8, 142, "[DOPLNIT telefon]", 15, INK, "tb"))
    return auto("c", "#FBF7EE", p)


# ---------- písma pro stránku ----------
def pismo_css():
    znaky = "".join(chr(c) for c in range(32, 127)) + "áčďéěíňóřšťúůýžÁČĎÉĚÍŇÓŘŠŤÚŮÝŽ„“‚‘…–×·²\u00a0"
    out = []
    for rodina, zaklad, osy, vaha in [
        ("Instrument Sans", "instrument-sans-{}-standard-normal", {"wdth": 100}, "400 700"),
        ("Bricolage Grotesque", "bricolage-grotesque-{}-standard-normal", {"wdth": 100, "opsz": 96, "wght": 800}, "800"),
        ("Familjen Grotesk", "familjen-grotesk-{}-wght-normal", {"wght": 700}, "700"),
        ("JetBrains Mono", "jetbrains-mono-{}-500-normal", None, "500"),
    ]:
        for cast in ("latin", "latin-ext"):
            f = TTFont(FONTY / (zaklad.format(cast) + ".woff2"))
            if osy:
                f = instantiateVariableFont(f, osy)
            maji = [c for c in znaky if ord(c) in f.getBestCmap()]
            o = subset.Options()
            o.flavor, o.layout_features = "woff2", ["*"]
            s = subset.Subsetter(o)
            s.populate(text="".join(maji))
            s.subset(f)
            f.flavor = "woff2"
            b = io.BytesIO()
            f.save(b)
            ur = ",".join(f"U+{ord(c):X}" for c in maji)
            out.append(f'@font-face{{font-family:"{rodina}";font-weight:{vaha};font-display:swap;unicode-range:{ur};'
                       f'src:url(data:font/woff2;base64,{base64.b64encode(b.getvalue()).decode()}) format("woff2")}}')
    return "\n".join(out)


def nbsp(html):
    """Nedělitelné mezery po jednopísmenných slovech a mezi číslem a jednotkou, jen v textu."""
    def oprav(m):
        t = m.group(0)
        for _ in range(2):
            t = re.sub(r"(?<![\w])([kvszouaiKVSZOUAI]) (?=\S)", "\\1\u00a0", t)
        return re.sub(r"(\d) (?=(px|mm|cm|m²|\d{3})\b)", "\\1\u00a0", t)
    hlava, telo = html.split("<body>", 1)
    telo, *skript = telo.split("<script>")
    telo = re.sub(r">[^<]+<", oprav, telo)
    return hlava + "<body>" + "<script>".join([telo, *skript])


def stranka():
    sab = (ZDE / "sablona.html").read_text("utf-8")
    ka, kb, kc = karta_a(), karta_b(), karta_c()
    karta = lambda o, t: svg(900, 500, o, t)
    zb, zbw = b_zbytek(B_H)
    H = {
        "PISMA": pismo_css(), "NAZEV": NAZEV,
        "A_HLAVNI": svg(*a_hlavni()), "A_MONO": svg(*a_hlavni(INK, INK, True)), "A_INV": svg(*a_hlavni(KREM, CIHLA)),
        "A_ZNAK": svg(256, 256, a_znak()), "A_FAV": svg(256, 256, a_znak()),
        "A_LIC": karta(ka[0], "Vizitka, líc"), "A_RUB": karta(ka[1], "Vizitka, rub"), "A_AUTO": auto_a(),
        "B_HLAVNI": svg(*b_hlavni(KREM, 900)), "B_KREM": svg(*b_hlavni(CIHLA)), "B_MONO": svg(*b_hlavni(INK)), "B_INV": svg(*b_hlavni(KREM)),
        "B_ZNAK": svg(256, 256, b_znak()), "B_FAV": svg(256, 256, b_favicon()),
        "B_LIC": karta(kb[0], "Vizitka, líc"), "B_RUB": karta(kb[1], "Vizitka, rub"), "B_AUTO": auto_b(),
        "B_ZBYTEK": zb, "B_ZBYTEK_W": n(zbw), "B_T": n(B_T), "B_R": n(B_R),
        "C_HLAVNI": svg(*c_hlavni()), "C_MONO": svg(*c_hlavni(INK, INK, INK)), "C_INV": svg(*c_hlavni(KREM, CIHLA, KREM)),
        "C_ZNAK": svg(256, 256, c_znak()), "C_FAV": svg(256, 256, c_znak()),
        "C_LIC": karta(kc[0], "Vizitka, líc"), "C_RUB": karta(kc[1], "Vizitka, rub"), "C_AUTO": auto_c(),
        "C_RODINA": "".join(svg(256, 256, x, "Ukázková dispozice") for x in
                            [c_znak()] + [cesta(obd(p), ZELENA) + cesta(obd(j), CIHLA) for p, j in C_RODINA]),
        "FAVICON": "data:image/svg+xml;base64," + base64.b64encode(svg(256, 256, a_znak()).encode()).decode(),
    }
    for k, v in H.items():
        sab = sab.replace("{{" + k + "}}", v)
    assert "{{" not in sab, re.findall(r"\{\{\w+\}\}", sab)
    sab = nbsp(sab)
    assert "\u2014" not in sab
    (ZDE / "index.html").write_text(sab, "utf-8")


if __name__ == "__main__":
    soubory()
    stranka()
    print("Hotovo:", ZDE / "index.html")
