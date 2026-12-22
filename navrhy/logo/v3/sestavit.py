#!/usr/bin/env python3
"""Sestaví SVG a stránku pro navrhy/logo/v3 (švýcarský minimalismus, směry M až R).

Potřebuje: pip install fonttools brotli uharfbuzz skia-pathops
Spuštění:  python3 navrhy/logo/v3/sestavit.py
"""
import base64, importlib.util, io, re
from pathlib import Path
from fontTools.ttLib import TTFont

ZDE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("v2", ZDE.parent / "v2" / "sestavit.py")
v2 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(v2)
v1, n, svg, cesta = v2.v1, v2.n, v2.svg, v2.cesta
NAZEV, TITUL = v2.NAZEV, v2.TITUL
C1, C2 = v1.C1.lower(), v1.C2.lower()
INK, CIHLA, BILA = "#141210", "#D9431E", "#FFFFFF"
G = 16

PISMA = [
    ("IT", "Inter Tight", "inter-tight-latin-wght-normal", {"wght": 700}, "Použité na celé stránce. Nejblíž klasické Helvetice."),
    ("GE", "Geist", "geist-latin-wght-normal", {"wght": 700}, "O chlup širší a techničtější."),
    ("AR", "Archivo", "archivo-latin-standard-normal", {"wght": 700, "wdth": 100}, "Hranatější, víc stavební."),
    ("RC", "Radio Canada Big", "radio-canada-big-latin-wght-normal", {"wght": 700}, "Otevřenější tvary, lidštější."),
    ("HG", "Host Grotesk", "host-grotesk-latin-wght-normal", {"wght": 700}, "Měkčí a současnější."),
]


def m(d, k=G, x=0, y=0):
    """Cestu psanou v jednotkách mřížky 16 x 16 převede na souřadnice (k = velikost jednotky)."""
    out, i = [], 0
    for z, arg in re.findall(r"([MLHVAZ])([^MLHVAZ]*)", d):
        a = [float(q) for q in arg.split()]
        if z in "ML": a = [a[0] * k + x, a[1] * k + y]
        if z == "H": a = [a[0] * k + x]
        if z == "V": a = [a[0] * k + y]
        if z == "A": a = [a[0] * k, a[1] * k, *a[2:5], a[5] * k + x, a[6] * k + y]
        out.append(z + " ".join(n(q) for q in a))
    return "".join(out)


ob = lambda *s: "".join(f"M{x} {y}H{X}V{Y}H{x}Z" for x, y, X, Y in s)
# tvary: (hlavní barva, akcent)
TVAR = {
    "M": (ob((0, 5, 11, 16)), ob((12, 0, 16, 4))),
    "N": ("M0 0H10V8H5V16H0Z", "M11 0H16V16H6V9H11Z"),
    "O": (ob((0, .5, 12, 3.5), (0, 8.5, 12, 11.5), (0, 12.5, 12, 15.5)), ob((4, 4.5, 16, 7.5))),
    "P": ("M0 0H4V9A3 3 0 0 0 7 12H11V16H7A7 7 0 0 1 0 9Z", ob((12, 0, 16, 16))),
    "Q": ("M0 0H6V8A2 2 0 0 0 10 8V0H16V16H0Z", ""),
    "R": ("M0 5H3V11.5A1.5 1.5 0 0 0 6 11.5V5H9V16H6V15A3.6 3.6 0 0 1 0 12Z", "M12 1H14V4H17V6H14V9H12V6H9V4H12Z"),
}


def znak(q, a=INK, b=CIHLA, k=G, x=0, y=0):
    d1, d2 = TVAR[q]
    if q == "R": k, y, a, b = k * 16 / 17, y + k * .3, b, a  # plus nesmí být červené na bílé
    return cesta(m(d1, k, x, y), a) + (cesta(m(d2, k, x, y), b) if d2 else "")


def text(t, h, x, y, c, pr=None, f="IT"):
    return v2.slovo(f, t, h, x, y, c, h * -.03 if pr is None else pr)


# ---------- hlavní loga: výška značky = výška verzálek ----------
def hl(q, a=INK, b=CIHLA):
    """Přidá nahoře a dole místo pro tečku nad i a pro dotah písmene y."""
    w, h, o = _hl(q, a, b)
    dole = 56 if q == "Q" else 4
    return w, h + 26 + dole, f'<g transform="translate(0 26)">{o}</g>'


def _hl(q, a=INK, b=CIHLA):
    if q == "M":  # čtverec sedí jako exponent za slovem
        s, x = text(TITUL, 256, 0, 256, a)
        return x + 22 + 82, 260, s + cesta(m(ob((0, 0, 1, 1)), 82, x + 22, 0), b)
    if q == "Q":
        s1, x1 = text(TITUL, 200, 0, 200, a)
        s2, x2 = text("rekonstrukce bytů", 200, 0, 480, b)
        return max(x1, x2), 484, s1 + s2
    if q == "R":
        s1, x1 = text(C1, 256, 0, 262, b)
        k = 112
        p = m("M1.1 0H1.9V1.1H3V1.9H1.9V3H1.1V1.9H0V1.1H1.1Z", k / 3 * 1.35, x1 + 14, 98)
        s2, x2 = text(C2, 256, x1 + 14 + k * 1.35 + 14, 262, b)
        return x2, 268, s1 + cesta(p, a) + s2
    s, x = text(TITUL, 256, 256 + 72, 256, a)
    return x, 260, znak(q, a, b) + s


# ---------- plakáty 1000 x 1414, okraj 60, čtyři sloupce ----------
def pata(c, y=1354):
    return text(TITUL, 25, 60, y, c, 0)[0] + text("[DOPLNIT telefon]", 25, 500, y, c, 0)[0]


def radky(ts, h, x, y, c, r=1.36):
    return "".join(text(t, h, x, y + i * h * r, c)[0] for i, t in enumerate(ts))


def plakat(q):
    W, H = 1000, 1414
    bg = lambda c: cesta(f"M0 0H{W}V{H}H0Z", c)
    if q == "M":
        o = bg(CIHLA) + cesta("M0 494H700V1194H0Z", INK) + cesta("M744 196H1000V452H744Z", BILA) + radky(["Každý byt", "má svoje metry."], 46, 60, 106, BILA) + pata(BILA)
    elif q == "N":
        o = (bg(BILA) + cesta("M0 0H640V707H290V1414H0Z", INK) + cesta("M676 0H1000V1414H326V743H676Z", CIHLA)
             + radky(["Zeď byla", "tady."], 62, 60, 122, BILA) + radky(["Teď je", "tady."], 62, 386, 866, BILA)
             + text(TITUL, 25, 386, 1354, BILA, 0)[0] + text("[DOPLNIT telefon]", 25, 640, 1354, BILA, 0)[0])
    elif q == "O":
        o, h, g = bg(BILA), 142, 36
        for i in range(6):
            y = 250 + i * (h + g)
            o += cesta(f"M{0 if i != 2 else 280} {y}H{700 if i != 2 else 1000}V{y+h}H{0 if i != 2 else 280}Z", INK if i != 2 else CIHLA)
        o += radky(["Předěláváme", "třetí patro."], 46, 60, 106, INK) + pata(INK, 1374)
    elif q == "P":
        k = 80
        o = bg(BILA) + f'<g>{znak("P", INK, CIHLA, k, -120, 330)}</g>'
        o = o.replace(m(TVAR["P"][1], k, -120, 330), m(ob((12, -4.2, 14.01, 16)), k, -120, 330))
        o = bg(BILA) + cesta("M-60 330H250V850A190 190 0 0 0 440 1040H640V1414H440A500 500 0 0 1 -60 850Z", INK) + cesta("M690 0H1000V1414H690Z", CIHLA)
        o += radky(["Tohle stálo."], 46, 60, 106, INK) + radky(["Tohle", "je nové."], 46, 730, 106, BILA) + text(TITUL, 25, 730, 1354, BILA, 0)[0]
    elif q == "Q":
        o = bg(INK) + radky([TITUL, "rekonstrukce", "bytů"], 104, 54, 164, BILA, 1.3) + text("[DOPLNIT lokalitu]", 25, 60, 1354, BILA, 0)[0] + text("[DOPLNIT telefon]", 25, 500, 1354, BILA, 0)[0]
    else:
        o = bg(BILA)
        for i, (a, b) in enumerate((("1", "kk"), ("2", "kk"), ("2", "1"), ("3", "1"), ("4", "1"))):
            y, h = 246 + i * 232, 186
            o += text(a, h, 54, y, CIHLA)[0] + cesta(m("M1.15 0H1.85V1.15H3V1.85H1.85V3H1.15V1.85H0V1.15H1.15Z", 46, 226, y - 162), INK) + text(b, h, 400, y, CIHLA)[0]
        o += pata(INK)
    return svg(W, H, f'<g clip-path="url(#pl)">{o}</g><defs><clipPath id="pl"><path d="M0 0H1000V1414H0Z"/></clipPath></defs>', "Plakát")


def karta(q):
    k = 500 / 16
    if q == "Q":
        o = cesta("M0 0H900V500H0Z", INK) + radky([TITUL, "rekonstrukce bytů"], 58, 42, 100, BILA, 1.4)
        c = BILA
    else:
        o, c = cesta("M0 0H900V500H0Z", BILA if q != "R" else CIHLA), INK
        if q == "M": o += cesta("M400 156H744V500H400Z", INK) + cesta("M775 0H900V125H775Z", CIHLA)
        elif q == "R": o += cesta(m("M1.1 0H1.9V1.1H3V1.9H1.9V3H1.1V1.9H0V1.1H1.1Z", 500 / 3, 400, 0), INK)
        elif q == "O": o += "".join(cesta(f"M{a} {y}H{b}V{y+101}H{a}Z", f) for y, a, b, f in ((0, 400, 775, INK), (133, 525, 900, CIHLA), (266, 400, 775, INK), (399, 400, 775, INK)))
        else: o += znak(q, INK, CIHLA, k, 400, 0)
        o += text(TITUL, 34, 42, 78, c)[0]
    for i, t in enumerate(("[DOPLNIT jméno]", "[DOPLNIT telefon]", "[DOPLNIT e-mail]")):
        o += text(t, 18.5, 42, 392 + i * 34, c, 0)[0]
    return svg(900, 500, o, "Vizitka")


SMERY = {
    "M": ("Metr", "metr", "Velký čtverec a malý čtverec nahoře. Metr čtvereční bez písmene m.",
          "Byt se kupuje, prodává i rekonstruuje na metry čtvereční. Stejný malý čtverec sedí i za názvem jako exponent. Na názvu nestojí a dva čtverce udělá každý řezač fólie.",
          "Je to tak jednoduché, že se to bude hůř chránit jako ochranná známka."),
    "N": ("Příčka", "pricka", "Dvě plochy a mezi nimi zeď, která se posunula.",
          "Nahoře stojí příčka vpravo, dole vlevo. To je celá rekonstrukce ve dvou tvarech. Bílá linka se dá vést přes plakát i web a dělit obsah. Na názvu nestojí.",
          "Bez věty „Zeď byla tady“ to zůstane abstraktní tvar."),
    "O": ("Patro", "patro", "Čtyři patra nad sebou. Na jednom se pracuje.",
          "Jeden pruh vyjede z řady jako zásuvka. Počet pruhů se může měnit podle domu, takže každá zakázka má svou variantu. Na názvu nestojí.",
          "V malém může připomenout ikonu menu nebo zarovnání textu."),
    "P": ("Dva díly", "dva-dily", "Malé u ze dvou kusů. Jeden stál, druhý je nový.",
          "Stejná myšlenka jako směr A, jen bez půdorysu. Zůstalo písmeno, jedna spára a jedna barva.",
          "Písmeno u má v logu hodně firem. Prověření podobnosti by tu bylo nejdůležitější."),
    "Q": ("Dva řádky", "dva-radky", "Žádný znak. Název a co firma dělá, stejně velké.",
          "Nejčistší možnost. Hned je jasné, o co jde, a logo zároveň funguje jako nadpis. Do ikony jde písmeno U jako čtverec s výřezem.",
          "Všechno drží sazba. Když ho někdo vysází jiným písmem, logo zmizí."),
    "R": ("Plus", "plus", "Název jako dispozice. Podobně jako 3+1.",
          "Plus zná každý, kdo někdy hledal byt. Rozdělí název na dvě části a na webu může uvádět velikost bytu: 1+kk, 2+1, 3+1.",
          "Funguje jen s názvem, který se dá rozdělit. Plus nesmí být nikdy červené na bílé, to je chráněný znak Červeného kříže. Proto je tu černé a barvu mají písmena."),
}


def main():
    pism = ""
    for z in PISMA:
        kod, plne, web = v2._nacti(z)
        v2.P[kod] = v2.Pismo(plne)
        pism += f'@font-face{{font-family:"{kod}";font-weight:700;font-display:swap;src:url(data:font/woff2;base64,{base64.b64encode(web).decode()}) format("woff2")}}\n'
    _, _, web = v2._nacti(("T4", "", "inter-tight-latin-wght-normal", {"wght": 450}, ""))
    pism += f'@font-face{{font-family:"IT";font-weight:400;font-display:swap;src:url(data:font/woff2;base64,{base64.b64encode(web).decode()}) format("woff2")}}\n'
    sekce, prehled, plakaty = "", "", ""
    for q, (jm, sl, veta, proc, pozor) in SMERY.items():
        d = ZDE / f"smer-{q.lower()}-{sl}"; d.mkdir(exist_ok=True)
        mono = lambda c: (c, c)
        for jmeno, (w, h, o) in {
            "hlavni": hl(q), "hlavni-jednobarevna": hl(q, "#000000", "#000000"), "hlavni-inverzni": hl(q, BILA, CIHLA),
            "znacka": (256, 256, znak(q)), "znacka-jednobarevna": (256, 256, znak(q, "#000000", "#000000")),
            "znacka-inverzni": (256, 256, znak(q, BILA, CIHLA)), "favicon": (256, 256, znak(q))}.items():
            (d / f"{jmeno}.svg").write_text(svg(w, h, o) + "\n", "utf-8")
        z = svg(256, 256, znak(q))
        prehled += f'<a href="#{q.lower()}">{z}<span>{q} {jm}</span></a>'
        sekce += f'''
<section class="smer" id="{q.lower()}">
  <h2>{q} {jm}</h2><p class="veta">{veta}</p>
  <div class="logo-p">{svg(*hl(q))}</div>
  <div class="plakat">{plakat(q).replace("#pl", "#pl" + q).replace('id="pl"', f'id="pl{q}"')}</div>
  <div class="pravy">
    <div class="texty"><p>{proc}</p><p><b>Pozor.</b> {pozor}</p></div>
    <div class="karta">{karta(q)}</div>
    <div class="male"><div style="width:96px">{z}</div><div style="width:32px">{z}</div><div style="width:16px">{z}</div><span>96, 32 a 16 px</span></div>
  </div>
  <div class="mono">{svg(*hl(q, INK, INK))}</div><div class="mono inv">{svg(*hl(q, BILA, CIHLA))}</div><div class="mono cih">{svg(*(hl(q, INK, BILA) if q == "R" else hl(q, BILA, INK)))}</div>
</section>'''
    vz = "".join(f'<li><span style="font-family:{k}">{TITUL}</span><p style="font-family:{k}">Příliš žluťoučký kůň</p><small><b>{j}.</b> {p}</small></li>' for k, j, _, _, p in PISMA)
    H = dict(PISMA=pism, NAZEV=NAZEV, PREHLED=prehled, SEKCE=sekce, VZORNIK=vz,
             NAVI="".join(f'<a href="#{q.lower()}">{q} {s[0]}</a>' for q, s in SMERY.items()),
             FAVICON="data:image/svg+xml;base64," + base64.b64encode(svg(256, 256, znak("M")).encode()).decode())
    sab = (ZDE / "sablona.html").read_text("utf-8")
    for a, b in H.items():
        sab = sab.replace("{{" + a + "}}", b)
    assert "{{" not in sab and "\u2014" not in sab
    (ZDE / "index.html").write_text(v1.nbsp(sab), "utf-8")
    print("Hotovo:", ZDE / "index.html", (ZDE / "index.html").stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main()
