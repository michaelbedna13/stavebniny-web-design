#!/usr/bin/env python3
"""Sestaví úvodní stránku do jednoho souboru index.html.

Název se bere ze znacka.json v kořeni, kontakty z udaje.json, barvy a velikosti z promenne.css grafického systému.
Potřebuje: pip install fonttools brotli uharfbuzz skia-pathops
Spuštění:  python3 navrhy/homepage/v1/sestavit.py
"""
import base64, importlib.util, json, re
from pathlib import Path

ZDE = Path(__file__).resolve().parent
SYS = ZDE.parents[1] / "system" / "v1"
_s = importlib.util.spec_from_file_location("system", SYS / "sestavit.py")
sy = importlib.util.module_from_spec(_s)
_s.loader.exec_module(sy)
INK, CIHLA, BILA, OMITKA = sy.INK, sy.CIHLA, sy.BILA, sy.OMITKA
ob, cara, n = sy.ob, sy.cara, sy.n
STARA = "#D3CEC4"   # podklad stavu "před"
JEMNA = "#CFC9BE"   # podlahy

W, H, S = 1400, 620, 30   # vnější rozměr bytu a tloušťka obvodové zdi v centimetrech
IN, IH = W - 2 * S, H - 2 * S


def r(x, y, w, h, f="none", s=2, rx=0):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{f}" stroke="{INK}" stroke-width="{s}"' + (f' rx="{rx}"' if rx else "") + "/>"


kr = lambda x, y, q, f="none", s=2: f'<circle cx="{x}" cy="{y}" r="{q}" fill="{f}" stroke="{INK}" stroke-width="{s}"/>'


def dvere(x, y, d, smer):
    """Křídlo a oblouk dveří. smer: dvojice (kam vede křídlo, kam se zavírá)."""
    (ax, ay), (bx, by) = smer
    sw = 1 if ax * by - ay * bx > 0 else 0
    return cara(x, y, x + ax * d, y + ay * d, INK, 4) + f'<path d="M{x+ax*d} {y+ay*d}A{d} {d} 0 0 {sw} {x+bx*d} {y+by*d}" fill="none" stroke="{INK}" stroke-width="1.6"/>'


def nosne():
    o = ""
    okna = [(130, 170), (500, 110), (710, 180), (1090, 190)]
    x = 0
    for a, w in okna:
        o += ob(x, 0, a - x, S, INK) + cara(a, 3, a + w, 3, INK, 4) + cara(a, S - 3, a + w, S - 3, INK, 4) + cara(a, S / 2, a + w, S / 2, INK, 2)
        x = a + w
    o += ob(x, 0, W - x, S, INK) + ob(0, 0, S, H, INK) + ob(W - S, 0, S, H, INK)
    o += ob(0, H - S, 840, S, INK) + ob(930, H - S, W - 930, S, INK)
    # nosné zdi: zůstávají
    for x, mez in ((430, ((210, 295), (345, 430))), (960, ((205, 295),))):
        y = S
        for a, b in mez:
            o += ob(x, y, 20, a - y, INK); y = b
        o += ob(x, y, 20, H - S - y, INK)
    o += ob(S, 314, 400, 12, INK)
    o += dvere(840, H - S, 90, ((0, -1), (1, 0)))
    o += dvere(430, 210, 85, ((-1, 0), (0, 1))) + dvere(430, 430, 85, ((-1, 0), (0, -1))) + dvere(980, 205, 90, ((1, 0), (0, 1)))
    return o


def postel(x, y, w, h, n_=2):
    o = r(x, y, w, h, BILA)
    for i in range(n_):
        o += r(x + 10, y + 12 + i * (h - 12) / n_, 42, (h - 12) / n_ - 12, "none", 1.6)
    return o + cara(x + 74, y, x + 74, y + h, INK, 1.6)


def pred():
    o = ob(-300, -300, W + 600, H + 600, STARA) + ob(S, S, IN, IH, "#E1DDD5")
    zdi = [(660, S, 12, 270), (450, 300, 90, 12), (620, 300, 120, 12), (820, 300, 140, 12), (450, 400, 110, 12), (630, 400, 55, 12), (745, 400, 27, 12), (650, 412, 12, 178), (760, 412, 12, 178)]
    nab = r(596, 40, 58, 250, "none", 2) + kr(625, 80, 11) + kr(625, 110, 11) + r(608, 170, 34, 44, "none", 1.6, 5) + r(470, 70, 70, 90) + r(700, 50, 60, 150, "none", 2, 6) + r(860, 90, 70, 110)
    nab += r(458, 515, 170, 68, "none", 2) + r(466, 523, 154, 52, "none", 1.6, 24) + r(460, 425, 44, 36, "none", 1.6, 6) + r(692, 545, 40, 40, "none", 1.6, 14)
    nab += r(44, 90, 90, 200) + r(150, 90, 90, 200) + r(44, 460, 200, 90) + r(1000, 330, 70, 220, "none", 2, 6) + r(1160, 380, 130, 80) + r(1300, 60, 60, 230)
    return o + nab + "".join(ob(*z, INK) for z in zdi) + dvere(540, 312, 80, ((0, 1), (1, 0))) + dvere(740, 300, 80, ((0, -1), (1, 0))) + dvere(560, 412, 70, ((0, 1), (1, 0))) + nosne()


def po(popisky=True):
    o = ob(-300, -300, W + 600, H + 600, OMITKA) + ob(S, S, IN, IH, BILA)
    # prkna v obytné části, dlažba v koupelně
    o += "".join(cara(450, y, 960, y, JEMNA, 1.4) for y in range(50, 360, 20))
    o += "".join(cara(x, 50 + 20 * j, x, 70 + 20 * j, JEMNA, 1.4) for j in range(15) for x in range(480 + (j * 70) % 190, 960, 190))
    o += "".join(cara(752, y, 960, y, JEMNA, 1.4) for y in range(370, 590, 20))
    o += "".join(cara(450 + i * 30, 372, 450 + i * 30, 590, JEMNA, 1.4) for i in range(1, 10)) + "".join(cara(450, 372 + i * 30, 740, 372 + i * 30, JEMNA, 1.4) for i in range(1, 8))
    zdi = [(450, 360, 302, 12), (740, 372, 12, 88), (740, 540, 12, 50)]
    # kuchyně zády ke koupelně, ostrůvek, pohovka
    nab = r(540, 300, 200, 60, BILA) + "".join(kr(x, y, 9, "none", 1.8) for x in (672, 700) for y in (318, 342)) + r(590, 312, 46, 36, "none", 1.8, 6) + cara(580, 300, 580, 360, INK, 1.8)
    nab += r(560, 170, 190, 64, BILA) + "".join(kr(x, 254, 13, BILA, 1.8) for x in (600, 655, 710))
    nab += r(872, 56, 78, 140, BILA, 2, 8) + cara(930, 56, 930, 196, INK, 1.8) + r(808, 96, 40, 60, BILA, 1.8, 4)
    # koupelna
    nab += r(458, 512, 180, 70, BILA) + r(466, 520, 164, 54, "none", 1.8, 26) + r(462, 392, 44, 90, BILA, 2, 4) + kr(484, 416, 13, "none", 1.8) + kr(484, 458, 13, "none", 1.8) + r(560, 376, 90, 80, BILA, 2) + cara(560, 376, 650, 456, INK, 1.4) + r(690, 545, 40, 40, BILA, 1.8, 14)
    nab += r(772, 548, 60, 38, BILA) + r(904, 330, 56, 190, BILA) + cara(904, 393, 960, 393, INK, 1.4) + cara(904, 456, 960, 456, INK, 1.4)
    # pokoje
    nab += postel(44, 100, 200, 170) + r(44, 400, 200, 90, BILA) + r(320, 540, 100, 46, BILA) + postel(1130, 400, 200, 170) + r(1000, 330, 60, 200, BILA) + r(1290, 60, 72, 160, BILA)
    o += nab + "".join(ob(*z, CIHLA) for z in zdi) + dvere(752, 460, 80, ((1, 0), (0, 1))) + nosne()
    return o


def plocha(x, y, cm2, barva):
    """Popisek plochy místnosti, počítá se z kresby."""
    t = f"{cm2 / 10000:.1f}".replace(".", ",") + "\u00a0m²"
    return f'<text x="{x}" y="{y}" text-anchor="middle" font-family="Geist" font-weight="700" font-size="25" letter-spacing="-.4" fill="{barva}">{t}</text>'


RAMEC = (-80, -60, W + 160, H + 120)


def vykres(stav, popis):
    x, y, w, h = RAMEC
    if stav == "po":
        o = po() + plocha(806, 288, 510 * 560 - 302 * 230, CIHLA) + plocha(689, 502, 290 * 218, CIHLA)
    else:
        o = pred() + plocha(522, 284, 210 * 270, INK) + plocha(516, 500, 200 * 178, INK)
    return f'<svg viewBox="{x} {y} {w} {h}" preserveAspectRatio="xMidYMid slice" role="img" aria-label="{popis}">{o}</svg>'


def rozsah(kde):
    """Malý půdorys, kde cihlová ukazuje, čeho se práce týká."""
    pl = {"byt": ((S, S, IN, IH),), "jadro": ((450, 300, 510, 290),), "koupelna": ((450, 372, 290, 218),)}[kde]
    zdi = [(450, 360, 302, 12), (740, 372, 12, 88), (740, 540, 12, 50)]
    if kde == "jadro":
        pl = ((450, 290, 302, 300),)
    o = ob(S, S, IN, IH, BILA) + "".join(ob(*q, CIHLA) for q in pl) + "".join(ob(*z, INK) for z in zdi)
    return f'<svg viewBox="-4 -4 {W+8} {H+8}" aria-hidden="true">{o}{re.sub("<path[^>]*A[^>]*/>", "", nosne())}</svg>'


def main():
    u = json.loads((ZDE / "udaje.json").read_text("utf-8"))
    b64 = lambda c: base64.b64encode((SYS / c).read_bytes()).decode()
    pism = "".join(f'@font-face{{font-family:Geist;font-weight:{w};font-display:swap;src:url(data:font/woff2;base64,{b64(f"pisma/geist-{w}.woff2")}) format("woff2")}}\n' for w in (700, 400))
    prom = (SYS / "promenne.css").read_text("utf-8").split("/* písma */")[0]
    logo = lambda j: re.sub(r"\s*<title>.*?</title>", "", (SYS / f"logo/{j}.svg").read_text("utf-8")).strip()
    cislo = re.sub(r"[^\d+]", "", u["telefon"])
    H_ = {**{k.upper(): v for k, v in u.items()}, "TEL_ODKAZ": f"tel:{cislo}" if len(cislo) >= 9 else "#kontakt",
          "PISMA": pism, "PROMENNE": prom, "STYL": (ZDE / "styl.css").read_text("utf-8"), "SKRIPT": (ZDE / "skript.js").read_text("utf-8"),
          "NAZEV": sy.TITUL, "LOGO": logo("logo"), "LOGOI": logo("logo-inverzni"), "FAVICON": "data:image/svg+xml;base64," + b64("logo/favicon.svg"),
          "PRED": vykres("pred", "Půdorys bytu před rekonstrukcí: malá kuchyň, oddělený pokoj a bytové jádro"), "PO": vykres("po", "Půdorys po rekonstrukci: kuchyň spojená s obývacím pokojem a větší koupelna. Nové příčky jsou cihlové."),
          "R_BYT": rozsah("byt"), "R_JADRO": rozsah("jadro"), "R_KOUPELNA": rozsah("koupelna")}
    sab = (ZDE / "sablona.html").read_text("utf-8")
    for _ in range(2):
        for a, b in H_.items():
            sab = sab.replace("{{" + a + "}}", b)
    assert "{{" not in sab and "\u2014" not in sab, re.findall(r"{{\w+}}", sab)
    (ZDE / "index.html").write_text(sy.v1.nbsp(sab), "utf-8")
    print("Hotovo:", ZDE / "index.html", (ZDE / "index.html").stat().st_size // 1024, "kB")


if __name__ == "__main__":
    main()
