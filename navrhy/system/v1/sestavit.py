#!/usr/bin/env python3
"""Sestaví grafický systém: loga v SVG, ukázky použití, proměnné pro web a přehled na jedné stránce.

Potřebuje: pip install fonttools brotli uharfbuzz skia-pathops
Spuštění:  python3 navrhy/system/v1/sestavit.py   (PNG a favicon.ico pak: node navrhy/system/v1/png.js)
"""
import base64, importlib.util, math
from pathlib import Path

ZDE = Path(__file__).resolve().parent
KOREN = ZDE.parents[2]
_s = importlib.util.spec_from_file_location("v4", KOREN / "navrhy/logo/v4/sestavit.py")
v4 = importlib.util.module_from_spec(_s)
_s.loader.exec_module(v4)
v2, v1, svg, cesta, n, TITUL, kontrast = v4.v2, v4.v1, v4.svg, v4.cesta, v4.n, v4.TITUL, v4.kontrast

# ---------- barvy na jednom místě ----------
INK, CIHLA, BILA, OMITKA, SEDA = "#141210", "#D6401B", "#FFFFFF", "#ECE9E3", "#6B6660"
TEL, WEB, MAIL, JMENO = "[DOPLNIT telefon]", "[DOPLNIT web]", "[DOPLNIT e-mail]", "[DOPLNIT jméno]"

# ---------- logo: mřížka 20 x 20, díl 6, spára 1, oblouky 10 a 4 ----------
U = 12.8


def pokos(w, h, t, R, g, a=INK, b=CIHLA, x=0, y=0):
    """Písmeno. Cihlový díl má plnou šířku t a končí přesně v rohu, spára se celá ubírá z černého dílu."""
    c, r, k = g * 1.4142, R - t, w - t
    cer = (f"M0 0H{n(t)}V{n(h-t-r)}A{n(r)} {n(r)} 0 0 0 {n(t+r)} {n(h-t)}H{n(k-c)}L{n(w-c)} {n(h)}H{n(R)}A{n(R)} {n(R)} 0 0 1 0 {n(h-R)}Z")
    o = cesta(cer, a) + cesta(f"M{n(k)} 0H{n(w)}V{n(h)}L{n(k)} {n(h-t)}Z", b)
    return dej(o, x, y) if x or y else o


znacka = lambda a=INK, b=CIHLA: pokos(20 * U, 20 * U, 6 * U, 10 * U, U, a, b)
favicon = lambda a=INK, b=CIHLA: pokos(20 * U, 20 * U, 6.5 * U, 10 * U, 2 * U, a, b)


def slovo(a=INK, b=CIHLA, spara=.8, a_n=None, d=True):
    """Logo. Začátek na x = 0, verzálky od y = 0 do y = 256. d=False: druhé U před názvem (jen ukázka chyby)."""
    s, x = v2.slovo("GE", TITUL[1:], 256, 17 * U + 33, 256, a_n or a, -7)
    return x, pokos(17 * U, 256, 4.5 * U, 8.4 * U, spara * U, a, b) + s


def logo(a=INK, b=CIHLA, spara=.8):
    x, o = slovo(a, b, spara)
    return x, 272, f'<g transform="translate(0 10)">{o}</g>'


def dej(o, x, y, m=1):
    return f'<g transform="translate({n(x)} {n(y)}) scale({m:.5f})">{o}</g>'


def logo_na(x, y, sirka, a=INK, b=CIHLA, spara=.8):
    """Logo dané šířky, y = účaří."""
    w, o = slovo(a, b, spara)
    return dej(o, x, y - 256 * sirka / w, sirka / w)


ob = lambda x, y, w, h, c: cesta(f"M{n(x)} {n(y)}h{n(w)}v{n(h)}h{n(-w)}Z", c)
mn = lambda b, c: cesta("M" + "L".join(f"{n(x)} {n(y)}" for x, y in b) + "Z", c)
cara = lambda x1, y1, x2, y2, c=INK, s=2, d="": f'<path d="M{n(x1)} {n(y1)}L{n(x2)} {n(y2)}" fill="none" stroke="{c}" stroke-width="{s}"{d}/>'


def T(t, h, x, y, c=INK, f="GE", kotva="l"):
    """Text v křivkách, h = výška verzálek."""
    s, x2 = v2.slovo(f, t, h, x, y, c, h * (-.03 if f == "GE" and h > 30 else 0))
    if kotva != "l":
        w = x2 - x
        s = dej(s, -w if kotva == "r" else -w / 2, 0)
    return s


# ---------- stavebnice ----------
def roh(w, h, t, g=None, a=INK, b=CIHLA, x=0, y=0):
    """Roh: dole černý díl, vpravo cihlový, potkají se na pokos."""
    c = (g or t / 6) * 1.4142
    return dej(mn([(0, h - t), (w - t - c, h - t), (w - c, h), (0, h)], a) + mn([(w - t, 0), (w, 0), (w, h), (w - t, h - t)], b), x, y)


def ram(w, h, t, g=None, novy="vpravo", a=INK, b=CIHLA, x=0, y=0):
    c = (g or t / 6) * .7072
    d = dict(nahore=[(c, 0), (w - c, 0), (w - t - c, t), (t + c, t)], vpravo=[(w, c), (w, h - c), (w - t, h - t - c), (w - t, t + c)],
             dole=[(w - c, h), (c, h), (t + c, h - t), (w - t - c, h - t)], vlevo=[(0, h - c), (0, c), (t, t + c), (t, h - t - c)])
    return dej("".join(mn(q, b if k == novy else a) for k, q in d.items()), x, y)


def kota(x1, x2, y, txt, c=INK, h=13, s=2, svisle=False, od=None, f="GE"):
    """Kóta s šikmými čárkami pod 45 stupni. svisle: x1, x2 jsou y souřadnice a y je x."""
    k = 7 * s / 2
    if svisle:
        o = cara(y, x1, y, x2, c, s) + "".join(cara(y - k, q + k, y + k, q - k, c, s * 1.6) for q in (x1, x2))
        o += "".join(cara(od, q, y + (k if y > od else -k), q, c, s * .6) for q in (x1, x2)) if od is not None else ""
        t = T(txt, h, 0, 0, c, f, "m")
        return o + f'<g transform="translate({n(y - h * .8)} {n((x1 + x2) / 2)}) rotate(-90)">{t}</g>'
    o = cara(x1, y, x2, y, c, s) + "".join(cara(q - k, y + k, q + k, y - k, c, s * 1.6) for q in (x1, x2))
    o += "".join(cara(q, od, q, y + (k if y > od else -k), c, s * .6) for q in (x1, x2)) if od is not None else ""
    return o + T(txt, h, (x1 + x2) / 2, y - h * .8, c, f, "m")


mm = lambda cm: f"{round(cm * 10):,}".replace(",", " ")


# půdorys, 1 jednotka = 1 cm; vnější rozměr 780 x 520
def pudorys(stav, koty=True, cislo=True):
    """stav: "pred", "po"."""
    z, W, Hh, t = "", 780, 520, 30
    # obvod s okny a vchodem
    for q in ((0, 0, 110, t), (270, 0, 200, t), (650, 0, 130, t), (0, 0, t, Hh), (W - t, 0, t, Hh), (0, Hh - t, 330, t), (420, Hh - t, 360, t)):
        z += ob(*q, INK)
    for x, w in ((110, 160), (470, 180)):
        z += cara(x, 3, x + w, 3, INK, 3) + cara(x, t - 3, x + w, t - 3, INK, 3) + cara(x, t / 2, x + w, t / 2, INK, 2)
    # nosná stěna zůstává
    z += ob(415, t, 15, 175, INK) + ob(415, 285, 15, 45, INK)
    if stav == "pred":
        p = ob(t, 285, 145, 12, INK) + ob(255, 285, 160, 12, INK) + ob(270, 297, 12, 60, INK) + ob(270, 437, 12, 53, INK) + ob(430, 318, 200, 12, INK) + ob(710, 318, 40, 12, INK) + ob(600, 330, 12, 160, INK)
    else:
        p = ob(t, 318, 105, 12, CIHLA) + ob(215, 318, 95, 12, CIHLA) + ob(298, 330, 12, 160, CIHLA) + ob(430, 318, 20, 12, CIHLA) + ob(530, 318, 220, 12, CIHLA) + ob(518, 330, 12, 160, CIHLA)
    # vchodové dveře
    p += cara(332, Hh - t, 332, Hh - t - 88, INK, 4) + f'<path d="M332 {Hh-t-88}A88 88 0 0 1 420 {Hh-t}" fill="none" stroke="{INK}" stroke-width="1.6"/>'
    o = z + p
    if koty:
        o += kota(0, W, -48, mm(W), h=17, od=-8) + kota(0, Hh, -48, mm(Hh), h=17, svisle=True, od=-8)
        if stav == "po":
            o += kota(310, 518, 560, mm(208), CIHLA, 17, od=528)
    return o


clip = lambda i, w, h, o: f'<defs><clipPath id="{i}"><path d="M0 0H{w}V{h}H0Z"/></clipPath></defs><g clip-path="url(#{i})">{o}</g>'


def vzor(w, h, t, a, b, nove=(1,), mezera=None):
    """Roh opakovaný směrem dovnitř. nove = kolikátý svislý díl zprava je nový. Nic se neotáčí, takže nevzniknou nechtěné tvary."""
    k, o, i = t + (mezera or t / 3), "", 0
    while h - i * k > 0 and w - i * k > t:
        o += roh(w - i * k, h - i * k, t, t / 6, a, b if i in nove else a)
        i += 1
    return clip(f"v{int(w)}{int(h)}{a[1:]}", w, h, o)


def stitek(t, h, x, y, a=INK, c=BILA):
    s, x2 = v2.slovo("GE", t, h, 0, 0, c, 0)
    w, v = x2 + h * 2.2, h * 2.3
    k = h * .7
    return dej(mn([(0, 0), (w, 0), (w, v - k), (w - k, v), (0, v)], a) + dej(s, h * 1.1, h * 1.65), x, y)




# ---------- ukázky ----------
def u_konstrukce():
    W, H, k = 700, 720, 26
    x0, y0 = 90, 80
    o = "".join(cara(x0 + i * k, y0, x0 + i * k, y0 + 20 * k, "#D8D4CC", 1) + cara(x0, y0 + i * k, x0 + 20 * k, y0 + i * k, "#D8D4CC", 1) for i in range(21))
    o += dej(znacka(), x0, y0, k / U)
    xx, yy = x0 + 20 * k, y0 + 20 * k
    o += kota(x0, x0 + 6 * k, y0 - 36, "6", h=17, od=y0 - 6) + kota(xx - 6 * k, xx, y0 - 36, "6", CIHLA, 17, od=y0 - 6)
    o += kota(x0, xx, yy + 62, "20", h=17, od=yy + 6) + kota(y0, yy, x0 - 50, "20", h=17, svisle=True, od=x0 - 6)
    # řez prodloužený ven z písmene
    a, b = xx - 6 * k, yy - 6 * k
    o += cara(a - 7.5 * k, b - 7.5 * k, a - .3 * k, b - .3 * k, INK, 2, ' stroke-dasharray="10 7"') + cara(xx + 6, yy + 6, xx + 66, yy + 66, INK, 2, ' stroke-dasharray="10 7"')
    return svg(W, H, o, "Konstrukce značky na mřížce 20 krát 20")


def u_ochrana():
    w, o = slovo()
    k = 17 * U * .5
    a = k * 1.0
    W, H = w + 2 * a + 20, 256 + 2 * a + 90
    r = f'<path d="M0 0H{n(w+2*a)}V{n(256+2*a)}H0Z" fill="{OMITKA}"/>' + ob(a, a, w, 256, BILA) + dej(o, a, a)
    r += kota(0, a, 256 + 2 * a + 62, "½ U", h=30, s=3, od=256 + 2 * a + 6) + kota(a, a + 17 * U, 256 + 2 * a + 62, "U", h=30, s=3, od=256 + 2 * a + 6)
    return svg(W, H, dej(r, 10, 0), "Ochranná zóna loga")


def karta_a():
    o = ob(0, 0, 900, 500, BILA) + pokos(440, 420, 132, 220, 22, INK, CIHLA, 460, 0) + logo_na(42, 82, 236, spara=1.2)
    for i, t in enumerate((JMENO, TEL, MAIL)):
        o += T(t, 18.5, 42, 392 + i * 34, INK, "GE" if i == 0 else "GR")
    return svg(900, 500, o, "Vizitka, přední strana")


def karta_b():
    return svg(900, 500, ob(0, 0, 900, 500, INK) + vzor(900, 500, 66, "#33302C", CIHLA, (2,)), "Vizitka, zadní strana")


def auto():
    p = roh(391, 206, 34, 6, INK, CIHLA, 197, 0) + logo_na(222, 118, 296) + T(TEL, 13, 222, 151)
    return v1.auto("s", BILA, p, INK)


def plachta():
    o = ob(0, 0, 2000, 1000, BILA) + roh(2000, 1000, 150, 25)
    o += T("Tady předěláváme", 118, 90, 250) + T("byt.", 118, 90, 420) + logo_na(90, 730, 640) + T(TEL, 58, 850, 730)
    return svg(2000, 1000, o, "Plachta na balkon nebo lešení")


def list_a4(o, nazev, i):
    return svg(2100, 2970, ob(0, 0, 2100, 2970, BILA) + o, nazev)


def oznameni():
    o = roh(2100, 2970, 126, 21) + logo_na(150, 250, 560, spara=1)
    for i, t in enumerate(("V domě", "předěláváme byt.")):
        o += T(t, 135, 150, 640 + i * 190)
    y = 1130
    for a, b in (("Kde", "[DOPLNIT patro a číslo bytu]"), ("Kdy", "[DOPLNIT od] až [DOPLNIT do]"), ("Hlučné práce", "[DOPLNIT dny a hodiny]"), ("Úklid chodby", "[DOPLNIT jak často]")):
        o += cara(150, y - 90, 1824, y - 90, INK, 5) + T(a, 40, 150, y, INK) + T(b, 40, 720, y, INK, "GR")
        y += 190
    o += cara(150, y - 90, 1824, y - 90, INK, 5)
    for i, t in enumerate(("Vadí vám něco?", "Zavolejte přímo na stavbu.")):
        o += T(t, 58, 150, y + 150 + i * 100)
    o += T(JMENO, 44, 150, y + 400, INK, "GR") + T(TEL, 44, 150, y + 480, INK, "GR")
    return list_a4(o, "Oznámení pro sousedy, A4", "oz")


POLOZKY = ["Bourání a odvoz suti", "Elektroinstalace", "Voda a odpady", "Příčky a omítky", "Obklady a dlažba", "Podlahy", "Malování", "Závěrečný úklid"]


def nabidka():
    m, r = 23, 1854
    o = roh(2100, 2970, 60, 10) + logo_na(150, 240, 480, spara=1)
    for i, t in enumerate((TEL, MAIL, WEB)):
        o += T(t, m, 1360, 190 + i * 48, INK, "GR")
    o += T("Cenová nabídka", 92, 150, 520) + T("Rekonstrukce bytu", 92, 150, 650, CIHLA)
    for i, (a, b) in enumerate((("Číslo", "[DOPLNIT]"), ("Datum", "[DOPLNIT]"), ("Platí do", "[DOPLNIT]"))):
        o += T(a, m, 1360, 470 + i * 60) + T(b, m, 1600, 470 + i * 60, INK, "GR")
    for i, (a, b) in enumerate((("Zákazník", "[DOPLNIT jméno a kontakt]"), ("Byt", "[DOPLNIT adresu, plochu a dispozici]"), ("Zaměření", "[DOPLNIT datum a kdo měřil]"))):
        o += T(a, m, 150, 830 + i * 62) + T(b, m, 480, 830 + i * 62, INK, "GR")
    y = 1110
    sl = (1130, 1490, r)
    o += T("Práce a materiál", m, 150, y)
    for x, t in zip(sl, ("Množství", "Za jednotku", "Celkem")):
        o += T(t, m, x, y, INK, "GE", "r")
    o += cara(150, y + 34, r, y + 34, INK, 6)
    for i, t in enumerate(POLOZKY):
        yy = y + 100 + i * 82
        o += T(t, m, 150, yy, INK, "GR") + "".join(T("[DOPLNIT]", m, x, yy, SEDA, "GR", "r") for x in sl) + cara(150, yy + 30, r, yy + 30, INK, 1.6)
    y += 100 + len(POLOZKY) * 82 + 20
    for i, (a, b) in enumerate((("Bez DPH", "[DOPLNIT]"), ("DPH", "[DOPLNIT]"))):
        o += T(a, m, 1130, y + i * 58, INK, "GR") + T(b, m, r, y + i * 58, INK, "GR", "r")
    o += cara(1130 - 0, y + 90, r, y + 90, INK, 6) + T("Celkem s DPH", 34, 1130, y + 160) + T("[DOPLNIT] Kč", 34, r, y + 160, INK, "GE", "r")
    y += 330
    for x, h, rr in ((150, "V ceně není", ("[DOPLNIT, co si zákazník", "zařizuje sám]")), (760, "Termín", ("[DOPLNIT začátek]", "[DOPLNIT předání]")), (1370, "Platby", ("[DOPLNIT zálohu]", "[DOPLNIT splátky]"))):
        o += T(h, 34, x, y) + "".join(T(t, m, x, y + 66 + i * 46, INK, "GR") for i, t in enumerate(rr))
    y += 330
    for x, t in ((150, "Za zákazníka"), (1010, "Za zhotovitele")):
        o += cara(x, y, x + 720, y, INK, 2) + T(t, m, x, y + 50, INK, "GR")
    return list_a4(o, "Šablona cenové nabídky, A4", "na")


def pred_po():
    """Dva stavy bytu rozdělené řezem pod 45 stupni."""
    W, H = 1200, 760
    p = lambda s: dej(pudorys(s, False), 135, 74, 1.19)
    x = 900
    return svg(W, H, (f'<defs><clipPath id="pp1"><path d="M0 0H{x-H-6}L{x-6} {H}H0Z"/></clipPath><clipPath id="pp2"><path d="M{x-H+6} 0H{W}V{H}H{x+6}Z"/></clipPath></defs>'
                      f'<g clip-path="url(#pp1)">{ob(0,0,W,H,OMITKA)}{p("pred")}</g><g clip-path="url(#pp2)">{ob(0,0,W,H,OMITKA)}{p("po")}</g>'
                      + stitek("Před", 20, 24, H - 70) + stitek("Po", 20, W - 90, 24, CIHLA)), "Půdorys bytu před a po rozdělený řezem")


def chyby():
    def pole(o, bg=BILA, m=None, w=None):
        w = w or slovo()[0]
        m = m or 420 / w
        return svg(560, 240, ob(0, 0, 560, 240, bg) + dej(o, 70, 120 - 128 * m, m))
    w, dobre = slovo()
    return [
        (pole(slovo(CIHLA, INK, a_n=INK)[1]), "Neprohazovat barvy. Nový díl je vždy vpravo."),
        (pole(f'<g transform="scale(1 1.7)">{dobre}</g>', m=.2, w=1), "Nenatahovat."),
        (pole(slovo(spara=.01)[1]), "Nezavírat spáru."),
        (pole(dobre, CIHLA), "Na cihlové nenechat cihlový díl, zmizí."),
        (pole(slovo(CIHLA, CIHLA)[1]), "Nebarvit celý název."),
        (svg(560, 240, ob(0, 0, 560, 240, BILA) + dej(znacka(), 60, 86, 70 / 256) + logo_na(150, 154, 350)), "Nedávat značku před název. U by tam bylo dvakrát."),
    ]


def main():
    kod, plne, w700 = v2._nacti(v4.GEIST)
    v2.P["GE"] = v2.Pismo(plne)
    _, plne4, w460 = v2._nacti(("G4", "", v4.GEIST[2], {"wght": 460}, ""))
    v2.P["GR"] = v2.Pismo(plne4)
    b64 = lambda w: base64.b64encode(w).decode()

    def uloz(cesta_, o):
        c = ZDE / cesta_; c.parent.mkdir(parents=True, exist_ok=True)
        c.write_text(o + "\n", "utf-8") if isinstance(o, str) else c.write_bytes(o)

    CERNA = "#000000"
    L = {"logo": svg(*logo()), "logo-inverzni": svg(*logo(BILA, CIHLA)), "logo-na-cihlove": svg(*logo(BILA, INK)), "logo-jednobarevne": svg(*logo(CERNA, CERNA)),
         "logo-jednobarevne-bile": svg(*logo(BILA, BILA)), "logo-male": svg(*logo(spara=1.6)), "logo-male-inverzni": svg(*logo(BILA, CIHLA, 1.6)),
         "znacka": svg(256, 256, znacka()), "znacka-inverzni": svg(256, 256, znacka(BILA, CIHLA)), "znacka-jednobarevna": svg(256, 256, znacka(CERNA, CERNA)),
         "favicon": svg(256, 256, favicon()), "ikona": svg(256, 256, ob(0, 0, 256, 256, INK) + v4.ram(znacka(BILA, CIHLA)))}
    for k, o in L.items():
        uloz(f"logo/{k}.svg", o)
    uk = {"vizitka-predni": karta_a(), "vizitka-zadni": karta_b(), "auto": auto(), "plachta": plachta(), "oznameni-sousedum": oznameni(), "cenova-nabidka": nabidka()}
    for k, o in uk.items():
        uloz(f"ukazky/{k}.svg", o)
    uloz("pisma/geist-700.woff2", w700); uloz("pisma/geist-400.woff2", w460)
    uloz("pisma/LICENSE-geist.txt", (KOREN / "pisma/LICENSE-geist.txt").read_text("utf-8"))
    promenne = (ZDE / "promenne.css").read_text("utf-8")
    for c in (INK, CIHLA, BILA, OMITKA, SEDA):
        assert c.lower() in promenne.lower(), f"{c} chybí v promenne.css"

    pism = "".join(f'@font-face{{font-family:Geist;font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{b64(d)}) format("woff2")}}\n' for w, d in ((700, w700), (400, w460)))
    c1 = lambda x: f"{x:.1f}".replace(".", ",")
    kontr = "".join(f'<tr><td><span class="vzk" style="background:{b};color:{a}">Aa</span></td><td>{t}</td><td class="cis">{c1(kontrast(a, b))} : 1</td><td>{p}</td></tr>' for a, b, t, p in (
        (INK, BILA, "černá na bílé", "všechen text"), (CIHLA, BILA, "cihlová na bílé", "nadpisy, odkazy, štítky"), (BILA, CIHLA, "bílá na cihlové", "tlačítka"), (SEDA, BILA, "šedá na bílé", "popisky"),
        (INK, OMITKA, "černá na omítce", "text v plochách"), (CIHLA, OMITKA, "cihlová na omítce", "jen velké nadpisy a tvary"), (CIHLA, INK, "cihlová na černé", "jen logo a tvary"), (INK, CIHLA, "černá na cihlové", "jen logo a tvary")))
    H = dict(PISMA=pism, PROMENNE=promenne.split("/* písma */")[0], LOGO=L["logo"], LOGOI=L["logo-inverzni"], LOGOC=L["logo-na-cihlove"], LOGOJ=L["logo-jednobarevne"], MALE=L["logo-male"],
             ZN=L["znacka"], FAV=L["favicon"], IKONA=L["ikona"], KONSTRUKCE=u_konstrukce(), OCHRANA=u_ochrana(), KONTRASTY=kontr,
             CHYBY="".join(f"<li>{o}<p>{t}</p></li>" for o, t in chyby()),
             ROH=svg(800, 520, ob(0, 0, 800, 520, OMITKA) + roh(800, 520, 72)), RAM=svg(800, 520, ob(34, 34, 732, 452, OMITKA) + ram(800, 520, 34) + T("[DOPLNIT fotku bytu]", 17, 400, 268, INK, "GR", "m")),
             KOTA=svg(800, 520, ob(0, 0, 800, 520, OMITKA) + kota(120, 680, 210, mm(560), h=34, s=4, od=300) + kota(120, 400, 380, mm(280), CIHLA, 34, 4, od=300) + cara(120, 300, 680, 300, INK, 14)),
             STITKY=svg(800, 520, ob(0, 0, 800, 520, OMITKA) + stitek("Stávající stav", 30, 90, 110) + stitek("Nový stav", 30, 90, 225, CIHLA) + stitek("Hotovo", 30, 90, 340, BILA, INK)),
             PUDORYS=svg(910, 690, dej(pudorys("po"), 100, 90)), VZOR=svg(1600, 640, vzor(1600, 640, 60, INK, CIHLA, (1, 5))), PREDPO=pred_po(),
             AUTO=uk["auto"], KARTAA=uk["vizitka-predni"], KARTAB=uk["vizitka-zadni"], PLACHTA=uk["plachta"], OZNAMENI=uk["oznameni-sousedum"], NABIDKA=uk["cenova-nabidka"],
             FAVICON="data:image/svg+xml;base64," + b64(L["favicon"].encode()))
    sab = (ZDE / "sablona.html").read_text("utf-8")
    for a, b in H.items():
        sab = sab.replace("{{" + a + "}}", b)
    assert "{{" not in sab and "\u2014" not in sab, sab[sab.find("{{"):][:60]
    (ZDE / "index.html").write_text(v1.nbsp(sab), "utf-8")
    print("Hotovo:", ZDE / "index.html", (ZDE / "index.html").stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main()
