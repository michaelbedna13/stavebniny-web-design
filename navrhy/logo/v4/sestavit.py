#!/usr/bin/env python3
"""Sestaví SVG a stránku pro navrhy/logo/v4 (směr P: písmeno ze dvou dílů, pět spojů, osm barev).

Potřebuje: pip install fonttools brotli uharfbuzz skia-pathops
Spuštění:  python3 navrhy/logo/v4/sestavit.py
"""
import base64, importlib.util
from pathlib import Path
import pathops
from fontTools.pens.svgPathPen import SVGPathPen
from fontTools.svgLib.path import parse_path

ZDE = Path(__file__).resolve().parent
_s = importlib.util.spec_from_file_location("v3", ZDE.parent / "v3" / "sestavit.py")
v3 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(v3)
v2, v1, n, svg, cesta, TITUL = v3.v2, v3.v1, v3.n, v3.svg, v3.cesta, v3.TITUL
GEIST = next(z for z in v3.PISMA if z[0] == "GE")
A, B, BG = "var(--a)", "var(--b)", "var(--bg)"
KON = 9999


# ---------- písmeno: obrys a řez ----------
def _p(d):
    p = pathops.Path(); parse_path(d, p.getPen()); return p


def _d(p):
    q = SVGPathPen(None, ntos=n); p.draw(q); return q.getCommands()


def obrys(w, h, t, R, soumerne=False):
    r = max(R - t, 0)
    leva = f"M0 0H{t}V{h-t-r}A{r} {r} 0 0 0 {t+r} {h-t}"
    zpet = f"H{R}A{R} {R} 0 0 1 0 {h-R}Z"
    if soumerne:
        return leva + f"H{w-t-r}A{r} {r} 0 0 0 {w-t} {h-t-r}V0H{w}V{h-R}A{R} {R} 0 0 1 {w-R} {h}" + zpet
    return leva + f"H{w-t}V0H{w}V{h}" + zpet


mnoho = lambda *b: "M" + "L".join(f"{x} {y}" for x, y in b) + "Z"


def dily(druh, w, h, t, R, g):
    """Vrátí cesty (starý díl, nový díl). w, h = rozměr, t = tloušťka, R = vnější rádius, g = spára."""
    x, y, K = w - t, h - t, KON
    if druh == "spara":
        o, a, b = obrys(w, h, t, R), mnoho((-K, -K), (x - g, -K), (x - g, K), (-K, K)), mnoho((x, -K), (K, -K), (K, K), (x, K))
    elif druh == "pokos":
        c = g * .7072
        o = obrys(w, h, t, R)
        a = mnoho((-K, -K), (x - c, -K), (x - c, y), (x - c + K, y + K), (-K, K))
        b = mnoho((x + c, -K), (3 * K, -K), (3 * K, K), (x + c + K, y + K), (x + c, y))
    elif druh == "pulky":
        o = obrys(w, h, t, R, True)
        a, b = mnoho((-K, -K), (w / 2 - g / 2, -K), (w / 2 - g / 2, K), (-K, K)), mnoho((w / 2 + g / 2, -K), (K, -K), (K, K), (w / 2 + g / 2, K))
    elif druh == "podlaha":
        z = h - R
        o = obrys(w, h, t, R, True)
        a, b = mnoho((-K, -K), (K, -K), (K, z - g), (-K, z - g)), mnoho((-K, z), (K, z), (K, K), (-K, K))
    else:  # plat: díly se v patě překrývají na polovinu tloušťky
        m, k = h - t / 2, w - t * 1.7
        o = obrys(w, h, t, R)
        a = mnoho((-K, -K), (x - g, -K), (x - g, m - g / 2), (k - g, m - g / 2), (k - g, K), (-K, K))
        b = mnoho((x, -K), (K, -K), (K, K), (k, K), (k, m + g / 2), (x, m + g / 2))
    o = _p(o)
    return tuple(_d(pathops.op(o, _p(q), pathops.PathOp.INTERSECTION)) for q in (a, b))


def pis(druh, w, h, t, R, g, a=A, b=B, x=0, y=0):
    d1, d2 = dily(druh, w, h, t, R, g)
    s = cesta(d1, a) + cesta(d2, b)
    return f'<g transform="translate({n(x)} {n(y)})">{s}</g>' if x or y else s


znacka = lambda k, a=A, b=B: pis(k, 256, 256, 76, 124, 13, a, b)
favicon = lambda k, a=A, b=B: pis(k, 256, 256, 82, 120, 24, a, b)


def ram(zn):
    """Značka s ochranným okrajem na čtverci."""
    return f'<g transform="translate(56 56) scale(.5625)">{zn}</g>'


H = 256  # výška verzálek
W_U, T_U, R_U, G_U, MEZ = 216, 58, 107, 10, 33


def logo(k, a=A, b=B):
    """Písmeno ze dvou dílů je přímo první písmeno názvu. Jiný název než na U dostane značku před sebe."""
    if TITUL[0] == "U":
        s, x = v2.slovo("GE", TITUL[1:], H, W_U + MEZ, H, a, -7)
    else:
        s, x = v2.slovo("GE", TITUL, H, W_U + MEZ * 2.4, H, a, -7)
    return x, H + 16, f'<g transform="translate(0 10)">{pis(k, W_U, H, T_U, R_U, G_U, a, b)}{s}</g>'


def text(t, h, x, y, c=A):
    return v2.slovo("GE", t, h, x, y, c, h * -.03)[0]


SPOJE = {
    "spara": ("P1", "Spára", "Rovný řez, jen opravený původní návrh.",
              "Tenčí spára a delší oblouk, takže se to líp čte jako U.",
              "Je to pořád nejobyčejnější z pěti.", ["Tohle stálo.", "Tohle je nové."]),
    "pokos": ("P2", "Pokos", "Díly se potkají v rohu pod 45 stupni.",
              "Tak se řežou lišty, zárubně a rohy obkladu. Na pokosu se pozná řemeslo, protože když nesedí, vidí to každý. Písmeno drží tvar i v jedné barvě.",
              "Spára v rohu musí v malém zesílit. Favicona ji proto má širší.", ["Roh musí", "sednout."]),
    "pulky": ("P3", "Půlky", "Stejné písmeno rozříznuté uprostřed. Před a po.",
              "Nejčitelnější U ze všech. Půlky se dají na webu od sebe odtáhnout nad fotkami před a po.",
              "Půlené U je častý nápad. Podobnost by se musela prověřit nejpečlivěji.", ["Vlevo před.", "Vpravo po."]),
    "podlaha": ("P4", "Podlaha", "Stěny stojí, spodek je nový.",
                "Nejvíc barvy a nejměkčí tvar. Na velké ploše je nejvýraznější.",
                "Může připomenout magnet.", ["Nová podlaha,", "stejné zdi."]),
    "plat": ("P5", "Přeplátování", "Díly do sebe zapadají jako trámy.",
             "Tesařský spoj, kde jeden kus drží druhý. Vypráví, že nové navazuje na staré.",
             "Nejvíc detailů, v 16 px se schod ztrácí.", ["Nové drží", "na starém."]),
}
# název, odkud barva je, světlá sada (podklad, starý díl a text, nový díl), tmavá sada
BARVY = {
    "zeleny": ("Zelený sádrokarton", "Impregnovaná deska, která se dává do koupelen.", "#BFDCC4 #12352B #1B7F52", "#12352B #E4F2E6 #5CC48B"),
    "ruzovy": ("Růžový sádrokarton", "Protipožární deska.", "#F4B6C2 #4A0F22 #C80F3A", "#4A0F22 #F9D5DC #FF7F9B"),
    "monterky": ("Montérky", "Pracovní modrá.", "#1F44C7 #FFFFFF #9CC8FF", "#E6EEFF #12307F #2F6BFF"),
    "vodovaha": ("Vodováha", "Barva kapaliny v libele.", "#D7E83C #1C240C #2F7D32", "#1C240C #FFFFFF #D7E83C"),
    "drat": ("Zelenožlutý drát", "Ochranný vodič, který je v každé nové elektrice.", "#0B4F2C #FFFFFF #FFD60A", "#FFE14D #0B4F2C #1B8748"),
    "umakart": ("Umakart", "Stará bytová jádra a červená tesařská tužka.", "#BCD9E6 #10303F #B3202E", "#10303F #DDEEF4 #FF6B5E"),
    "beton": ("Beton", "Panel. Bez barvy, jen dvě šedé.", "#D9D8D4 #1A1A19 #6E6D69", "#1A1A19 #F3F2EF #8F8E88"),
    "cihla": ("Cihla", "Barvy z minulé verze, pro srovnání.", "#FFFFFF #141210 #D9431E", "#141210 #FFFFFF #E8552F"),
}
VYCHOZI = ("pokos", "zeleny")


def kontrast(x, y):
    def L(h):
        v = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
        v = [c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4 for c in v]
        return .2126 * v[0] + .7152 * v[1] + .0722 * v[2]
    a, b = sorted((L(x), L(y)))
    return (b + .05) / (a + .05)


def plakat(k, i):
    o = cesta("M0 0H1000V1414H0Z", BG) + pis(k, 1120, 1080, 320, 540, 40, x=-60, y=334)
    for j, t in enumerate(SPOJE[k][5]):
        o += text(t, 58, 60, 118 + j * 80)
    o += text(TITUL, 25, 640, 85) + text("[DOPLNIT telefon]", 25, 640, 121)
    return svg(1000, 1414, f'<defs><clipPath id="pl{i}"><path d="M0 0H1000V1414H0Z"/></clipPath></defs><g clip-path="url(#pl{i})">{o}</g>', "Plakát")


def karta(k):
    o = cesta("M0 0H900V500H0Z", BG) + pis(k, 440, 420, 128, 212, 18, x=460, y=0)
    o += text(TITUL, 34, 42, 78)
    for i, t in enumerate(("[DOPLNIT jméno]", "[DOPLNIT telefon]", "[DOPLNIT e-mail]")):
        o += text(t, 18.5, 42, 392 + i * 34)
    return svg(900, 500, o, "Vizitka, přední strana")


def karta_rub(k):
    w, h, o = logo(k)
    m = 560 / w
    return svg(900, 500, cesta("M0 0H900V500H0Z", BG) + f'<g transform="translate(42 {n(458 - (H + 10) * m)}) scale({m:.4f})">{o}</g>', "Vizitka, zadní strana")


def auto(k):
    w, h, o = logo(k)
    m = 330 / w
    p = f'<g transform="translate(222 78) scale({m:.4f})">{o}</g>' + text("[DOPLNIT telefon]", 12, 222, 162)
    return v1.auto(k, BG, p, A).replace(f'stroke="{v1.INK}"', f'stroke="{A}"')


def main():
    kod, plne, web = v2._nacti(GEIST)
    v2.P[kod] = v2.Pismo(plne)
    b64 = lambda w: base64.b64encode(w).decode()
    pism = f'@font-face{{font-family:GE;font-weight:700;font-display:swap;src:url(data:font/woff2;base64,{b64(web)}) format("woff2")}}\n'
    pism += f'@font-face{{font-family:GE;font-weight:400;font-display:swap;src:url(data:font/woff2;base64,{b64(v2._nacti(("G4", "", GEIST[2], {"wght": 460}, ""))[2])}) format("woff2")}}\n'

    # samostatná SVG
    def uloz(d, jm, w, h, o):
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{jm}.svg").write_text(svg(w, h, o) + "\n", "utf-8")

    sv, tm = (BARVY[VYCHOZI[1]][i].split() for i in (2, 3))
    for k, s in SPOJE.items():
        d = ZDE / f"{s[0].lower()}-{k}"
        uloz(d, "hlavni", *logo(k, *sv[1:])); uloz(d, "hlavni-inverzni", *logo(k, *tm[1:])); uloz(d, "hlavni-jednobarevna", *logo(k, "#000000", "#000000"))
        uloz(d, "znacka", 256, 256, znacka(k, *sv[1:])); uloz(d, "znacka-jednobarevna", 256, 256, znacka(k, "#000000", "#000000"))
        uloz(d, "favicon", 256, 256, favicon(k, *sv[1:]))
    for c, s in BARVY.items():
        q = s[2].split()
        w, h, o = logo(VYCHOZI[0], *q[1:])
        uloz(ZDE / "p2-pokos" / "barvy", c, w + 240, h + 240, cesta(f"M0 0H{n(w+240)}V{h+240}H0Z", q[0]) + f'<g transform="translate(120 120)">{o}</g>')

    # stránka
    styl = "".join(f'[data-c="{c}"],.c-{c}{{--bg:{q[0]};--a:{q[1]};--b:{q[2]};--bg2:{t[0]};--a2:{t[1]};--b2:{t[2]}}}\n'
                   for c, s in BARVY.items() for q, t in [(s[2].split(), s[3].split())])
    styl += "".join(f'[data-k="{k}"] .k:not(.k-{k}){{display:none}}' for k in SPOJE)
    vse = lambda f: "".join(f'<div class="k k-{k}">{f(k)}</div>' for k in SPOJE)
    L = lambda k: svg(*logo(k))
    Z = lambda k: svg(256, 256, znacka(k))
    F = lambda k: svg(256, 256, favicon(k))
    volt = "".join(f'<label title="{s[1]}"><input type="radio" name="k" value="{k}" data-kod="{s[0]} {s[1]}"{" checked" if k == VYCHOZI[0] else ""}><span>{F(k)}</span><i class="sr">{s[0]} {s[1]}</i></label>' for k, s in SPOJE.items())
    volb = "".join(f'<label title="{s[0]}"><input type="radio" name="c" value="{c}" data-kod="{s[0]}"{" checked" if c == VYCHOZI[1] else ""}><span class="vz c-{c}"></span><i class="sr">{s[0]}</i></label>' for c, s in BARVY.items())
    spoje = "".join(f'<li><button type="button" data-set-k="{k}" aria-label="Ukázat {s[0]} {s[1]} nahoře">{L(k)}</button><h3>{s[0]} {s[1]}</h3><p><b>{s[2]}</b></p><p>{s[3]}</p><p>Pozor: {s[4]}</p></li>' for k, s in SPOJE.items())
    barvy = ""
    for c, s in BARVY.items():
        q = s[2].split()
        barvy += (f'<li class="c-{c}"><button type="button" data-set-c="{c}" aria-label="Použít barvy {s[0]} na celou stránku">{vse(L)}</button>'
                  f'<h3>{s[0]}</h3><p>{s[1]}</p><p class="hex">{" ".join(q)}<br>nový díl na podkladu {f"{kontrast(q[0], q[2]):.1f}".replace(".", ",")} : 1</p></li>')
    H_ = dict(PISMA=pism, BARVY_CSS=styl, TVARY=volt, VZORKY=volb, LOGO=vse(L), PLAKAT=vse(lambda k: plakat(k, k)),
              KARTA=vse(karta), RUB=vse(karta_rub), AUTO=vse(auto), IKONA=vse(lambda k: svg(256, 256, ram(znacka(k)))), ZN=vse(Z), FAV=vse(F),
              SPOJE=spoje, BARVY=barvy, KOD=f"{SPOJE[VYCHOZI[0]][0]} {SPOJE[VYCHOZI[0]][1]} / {BARVY[VYCHOZI[1]][0]}",
              FAVICON="data:image/svg+xml;base64," + b64(svg(256, 256, favicon("pokos", *sv[1:])).encode()))
    sab = (ZDE / "sablona.html").read_text("utf-8")
    for a, b in H_.items():
        sab = sab.replace("{{" + a + "}}", b)
    assert "{{" not in sab and "\u2014" not in sab
    # atributy na body až po nbsp(), která hledá holé <body>
    sab = v1.nbsp(sab).replace("<body>", f'<body data-k="{VYCHOZI[0]}" data-c="{VYCHOZI[1]}">', 1)
    (ZDE / "index.html").write_text(sab, "utf-8")
    print("Hotovo:", ZDE / "index.html", (ZDE / "index.html").stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main()
