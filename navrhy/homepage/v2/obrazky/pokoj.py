"""Vyrenderuje stejný pokoj před rekonstrukcí a po ní (Blender, Cycles).

Potřebuje:  pip install bpy   (Python 3.13)
Spuštění:   python pokoj.py po|pred|detail vystup.png [sirka] [vyska] [vzorky]
Všechno je vymodelované tady, žádné stažené modely ani textury. Není to fotka skutečného bytu.
"""
import bpy, math, random, sys
from mathutils import Vector

stav, vystup = sys.argv[1], sys.argv[2]
SIR, VYS, VZ = (int(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((3, 1600), (4, 900), (5, 64)))
random.seed(4)
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def lin(h):
    h = h.lstrip("#")
    return tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))) + (1,)


def mat(jm, barva, drs=.6, sum_=0, meritko=6, vypuk=0, barva2=None, kov=0, spec=.4):
    """Jednoduchý materiál, volitelně se dvěma odstíny v šumu a jemným reliéfem."""
    m = bpy.data.materials.new(jm)
    try: m.use_nodes = True
    except Exception: pass
    t = m.node_tree; N = t.nodes; b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    b.inputs["Base Color"].default_value = lin(barva); b.inputs["Roughness"].default_value = drs; b.inputs["Metallic"].default_value = kov
    b.inputs["Specular IOR Level"].default_value = spec
    if sum_ or vypuk or barva2:
        co = N.new("ShaderNodeTexCoord"); no = N.new("ShaderNodeTexNoise")
        no.inputs["Scale"].default_value = meritko; no.inputs["Detail"].default_value = 8; no.inputs["Roughness"].default_value = .6
        t.links.new(co.outputs["Object"], no.inputs["Vector"])
        if barva2:
            r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = lin(barva); r.color_ramp.elements[1].color = lin(barva2)
            r.color_ramp.elements[0].position = .42; r.color_ramp.elements[1].position = .6
            t.links.new(no.outputs["Fac"], r.inputs["Fac"]); t.links.new(r.outputs["Color"], b.inputs["Base Color"])
        if vypuk:
            bu = N.new("ShaderNodeBump"); bu.inputs["Strength"].default_value = vypuk; bu.inputs["Distance"].default_value = .01
            t.links.new(no.outputs["Fac"], bu.inputs["Height"]); t.links.new(bu.outputs["Normal"], b.inputs["Normal"])
    return m


def drevo(jm, a, b_, drs=.45, osa=0):
    """Dřevo: protažený šum podél jedné osy, posunutý u každého dílu."""
    m = mat(jm, a, drs); t = m.node_tree; N = t.nodes; b = next(n for n in N if n.type == "BSDF_PRINCIPLED")
    co = N.new("ShaderNodeTexCoord"); mp = N.new("ShaderNodeMapping"); s = [26, 26, 26]; s[osa] = 1.1; mp.inputs["Scale"].default_value = s
    oi = N.new("ShaderNodeObjectInfo"); mu = N.new("ShaderNodeMath"); mu.operation = "MULTIPLY"; mu.inputs[1].default_value = 40
    t.links.new(oi.outputs["Random"], mu.inputs[0]); t.links.new(mu.outputs[0], mp.inputs["Location"])
    no = N.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = 1; no.inputs["Detail"].default_value = 6
    t.links.new(co.outputs["Object"], mp.inputs["Vector"]); t.links.new(mp.outputs[0], no.inputs["Vector"])
    r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = lin(a); r.color_ramp.elements[1].color = lin(b_); r.color_ramp.elements[0].position = .3; r.color_ramp.elements[1].position = .72
    hs = N.new("ShaderNodeHueSaturation"); mr = N.new("ShaderNodeMapRange"); mr.inputs["To Min"].default_value = .82; mr.inputs["To Max"].default_value = 1.12
    t.links.new(oi.outputs["Random"], mr.inputs["Value"]); t.links.new(mr.outputs[0], hs.inputs["Value"])
    t.links.new(no.outputs["Fac"], r.inputs["Fac"]); t.links.new(r.outputs["Color"], hs.inputs["Color"]); t.links.new(hs.outputs[0], b.inputs["Base Color"])
    return m


def kv(x0, y0, z0, x1, y1, z1, m, zk=.004):
    """Kvádr daný dvěma rohy, s drobně sraženou hranou."""
    me = bpy.data.meshes.new("k"); o = bpy.data.objects.new("k", me); sc.collection.objects.link(o)
    c = Vector(((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)); a, b, d = abs(x1 - x0) / 2, abs(y1 - y0) / 2, abs(z1 - z0) / 2
    v = [(sx * a, sy * b, sz * d) for sx in (-1, 1) for sy in (-1, 1) for sz in (-1, 1)]
    me.from_pydata(v, [], [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]); o.location = c
    me.materials.append(m)
    if zk:
        be = o.modifiers.new("b", "BEVEL"); be.width = min(zk, a * .9, b * .9, d * .9); be.segments = 2
    return o


def valec(x, y, z0, z1, r, m, r2=None, n=48):
    bpy.ops.mesh.primitive_cone_add(vertices=n, radius1=r, radius2=r if r2 is None else r2, depth=abs(z1 - z0), location=(x, y, (z0 + z1) / 2))
    o = bpy.context.object; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = len(p.vertices) == 4
    return o


def tyc(a, b, r, m):
    a, b = Vector(a), Vector(b); d = b - a
    bpy.ops.mesh.primitive_cylinder_add(vertices=20, radius=r, depth=d.length, location=(a + b) / 2, rotation=d.to_track_quat("Z", "Y").to_euler())
    o = bpy.context.object; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def koule(x, y, z, r, m, sq=1):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=40, ring_count=24, radius=r, location=(x, y, z)); o = bpy.context.object; o.scale.z = sq; o.data.materials.append(m)
    for p in o.data.polygons: p.use_smooth = True
    return o


def latka(x0, x1, y, z0, z1, m, vln=.045, n=9):
    """Závěs: zvlněná plocha."""
    K, me = 160, bpy.data.meshes.new("z"); v = []
    for i in range(K + 1):
        t = i / K; x = x0 + (x1 - x0) * t; yy = y + vln * math.sin(t * n * 2 * math.pi) + .012 * math.sin(t * 31)
        v += [(x, yy, z0), (x + .01 * math.sin(t * 17), yy * 1 + .0, z1)]
    me.from_pydata(v, [], [(2 * i, 2 * i + 2, 2 * i + 3, 2 * i + 1) for i in range(K)])
    o = bpy.data.objects.new("z", me); sc.collection.objects.link(o); me.materials.append(m)
    for p in me.polygons: p.use_smooth = True
    return o


# místnost: x zleva doprava, y od kamery k oknu, z nahoru (metry)
X, Y, Z = 5.4, 5.6, 2.72
OX0, OX1, OZ0, OZ1 = 1.75, 4.75, .42, 2.38   # okno v zadní stěně
nova = stav != "pred"

omitka = mat("omitka", "#F1ECE3", .92, vypuk=.12, meritko=38, spec=.15) if nova else mat("stara", "#D9D0B4", .95, barva2="#CBBF9C", meritko=1.6, vypuk=.35, spec=.1)
bila = mat("bila", "#F6F3EC", .5)
strop = mat("strop", "#F7F4EE", .95, spec=.1) if nova else mat("strops", "#DDD6C4", .95, barva2="#D2C8B1", meritko=1.2, spec=.1)
dub = drevo("dub", "#B98F62", "#D3AE82", .42, 1)
dubk = drevo("dubk", "#B48A5E", "#CFA97C", .4, 2)
dubx = drevo("dubx", "#B98F63", "#D2AD80", .38, 0)
cihla = mat("cihla", "#A93A1D", .55, spec=.25)
cerna = mat("cerna", "#1C1A18", .4)
kamen = mat("kamen", "#E9E4DA", .22, barva2="#DAD3C6", meritko=5, spec=.5)
ker = mat("ker", "#ECE6DB", .35)
lat = mat("lat", "#EFE9DD", .95, spec=.05)

# podlaha
if nova:
    s = .16
    for i in range(int(X / s) + 1):
        y = -3.2 - random.random() * 1.6
        while y < Y:
            d = random.choice((1.5, 1.9, 2.2)); kv(i * s + .0012, y + .001, -.02, (i + 1) * s - .0012, min(y + d, Y) - .001, 0, dub, .0014); y += d
else:
    lino = mat("lino", "#8C7355", .5, barva2="#7B6347", meritko=2.4)
    lino2 = mat("lino2", "#A58D6B", .5, barva2="#937A58", meritko=2.4)
    s = .3
    for i in range(int(X / s) + 1):
        for j in range(-11, int(Y / s) + 1):
            kv(i * s, j * s, -.02, (i + 1) * s - .002, (j + 1) * s - .002, 0, lino if (i + j) % 2 else lino2, .001)
kv(-.3, -3.4, -.2, X + .3, Y + .3, -.021, cerna, 0)

# stěny a strop
kv(-.3, -3.4, 0, 0, Y + .35, Z, omitka, 0); kv(X, -3.4, 0, X + .3, Y + .35, Z, omitka, 0)
kv(0, -3.7, 0, X, -3.4, Z, omitka, 0); kv(-.3, -3.4, Z, X + .3, Y + .35, Z + .2, strop, 0)
for q in ((0, Y, 0, OX0, Y + .35, Z), (OX1, Y, 0, X, Y + .35, Z), (OX0, Y, 0, OX1, Y + .35, OZ0), (OX0, Y, OZ1, OX1, Y + .35, Z)): kv(*q, omitka, 0)

# okno
ram = drevo("ram", "#B48A5E", "#CDA678", .45, 2) if nova else mat("ramb", "#D8D1BE", .55, barva2="#C4B898", meritko=7)
yo, t = Y + .2, .06 if nova else .09
kv(OX0, yo, OZ0, OX1, yo + .07, OZ0 + t, ram); kv(OX0, yo, OZ1 - t, OX1, yo + .07, OZ1, ram)
for x in ([OX0, (OX0 + OX1) / 2 + .45 - t / 2, OX1 - t] if nova else [OX0, OX0 + 1 - t / 2, OX0 + 2 - t / 2, OX1 - t]): kv(x, yo - .003, OZ0 + .001, x + t, yo + .073, OZ1 - .001, ram)
kv(OX0 - .0, Y - .03, OZ0 - .035, OX1 + .0, Y + .22, OZ0, dubx if nova else bila)
if not nova: kv(OX0, yo + .01, 1.86, OX1, yo + .062, 1.92, ram)

# venku: rozostřená zeleň a světlá obloha, jen plocha se svitem
ven = bpy.data.materials.new("ven")
try: ven.use_nodes = True
except Exception: pass
t_ = ven.node_tree; N_ = t_.nodes; N_.clear()
co = N_.new("ShaderNodeTexCoord"); no = N_.new("ShaderNodeTexNoise"); no.inputs["Scale"].default_value = .8; no.inputs["Detail"].default_value = 2.6
se = N_.new("ShaderNodeSeparateXYZ"); mu = N_.new("ShaderNodeMath"); mu.operation = "MULTIPLY_ADD"; mu.inputs[1].default_value = 7; ma = N_.new("ShaderNodeMapRange"); ma.inputs["From Min"].default_value = -.6; ma.inputs["From Max"].default_value = 7.6
r = N_.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = lin("#6F7F5C"); r.color_ramp.elements[1].color = lin("#F2F4F0"); r.color_ramp.elements[0].position = .25; r.color_ramp.elements[1].position = .8
e = r.color_ramp.elements.new(.55); e.color = lin("#B9C4A2")
em = N_.new("ShaderNodeEmission"); em.inputs[1].default_value = 1.5 if nova else 1.2; ou = N_.new("ShaderNodeOutputMaterial")
for a, b in ((co.outputs["Object"], no.inputs["Vector"]), (co.outputs["Object"], se.inputs[0]), (no.outputs["Fac"], mu.inputs[0]), (se.outputs[2], mu.inputs[2]), (mu.outputs[0], ma.inputs["Value"]), (ma.outputs[0], r.inputs["Fac"]), (r.outputs["Color"], em.inputs[0]), (em.outputs[0], ou.inputs[0])): t_.links.new(a, b)
vo = kv(-22, Y + 12, -8, 30, Y + 12.1, 14, ven, 0); vo.visible_shadow = False; vo.visible_diffuse = False

if nova:
    # vlevo kuchyňská linka: cihlové dvířka, kamenná deska, dubová police
    y0, y1 = .55, 4.75
    kv(0, y0, .0, .56, y1, .09, cerna, 0)
    n = 6; w = (y1 - y0) / n
    for i in range(n):
        kv(0, y0 + i * w + .002, .09, .6, y0 + (i + 1) * w - .002, .86, cihla, .003)
        kv(.6, y0 + i * w + .002, .815, .604, y0 + (i + 1) * w - .002, .86, cerna, 0)
    kv(0, y0 - .01, .86, .63, y1 + .01, .895, kamen, .003); kv(0, y0 - .01, .895, .018, y1 + .01, 1.38, kamen, .002)
    kv(0, y0 + .4, 1.62, .24, y1 - .1, 1.655, dubk, .003)
    # baterie, dřez, prkénko, nádobí
    tyc((.13, 3.55, .89), (.13, 3.55, 1.2), .012, cerna); tyc((.13, 3.55, 1.2), (.34, 3.55, 1.2), .012, cerna); tyc((.34, 3.55, 1.2), (.34, 3.55, 1.12), .012, cerna)
    kv(.16, 3.25, .893, .5, 3.85, .8965, cerna, .001)
    kv(.022, 2.2, .9, .045, 2.52, 1.32, dubk, .008)
    valec(.2, 2.72, .895, 1.1, .055, ker, .07); valec(.13, 1.5, 1.655, 1.83, .05, ker, .035); valec(.13, 1.75, 1.655, 1.75, .07, cihla, .08)
    for k in range(5): valec(.13, 2.3, 1.655 + k * .018, 1.668 + k * .018, .1, ker, .11)
    for k, (h, m) in enumerate(((.24, lat), (.21, cihla), (.26, bila), (.22, cerna), (.25, lat))): kv(.04, 2.75 + k * .035, 1.655, .2, 2.78 + k * .035, 1.655 + h, m, .002)
    for k in range(3): valec(.13, 3.5 + k * .16, 1.655, 1.76, .04, ker, .045)
    # stůl a židle
    tx0, tx1, ty0, ty1 = 2.35, 3.35, 1.75, 3.95
    kv(tx0, ty0, .715, tx1, ty1, .75, dub, .006)
    for x in (tx0 + .1, tx1 - .1):
        for y in (ty0 + .14, ty1 - .14): valec(x, y, 0, .715, .022, dubk, .032)
    kv(tx0 + .09, ty0 + .13, .65, tx1 - .09, ty0 + .155, .715, dubx); kv(tx0 + .09, ty1 - .155, .65, tx1 - .09, ty1 - .13, .715, dubx)

    opera = mat("opera", "#C09A6D", .4)

    def zidle(x, y, s):
        m = dubk
        for dx, dy in ((-.2, -.19), (-.2, .19), (.2, -.19), (.2, .19)):
            zad = dx * s > 0
            tyc((x + dx, y + dy, 0), (x + dx * (1.12 if zad else .95), y + dy, .78 if zad else .44), .014, m)
        kv(x - .22, y - .22, .43, x + .22, y + .22, .455, lat, .012)
        for k in range(7):
            u = [-1 + 2 * (k + j) / 7 for j in (0, 1)]
            tyc((x + s * (.225 + .05 * (1 - u[0] ** 2)), y + .21 * u[0], .77), (x + s * (.225 + .05 * (1 - u[1] ** 2)), y + .21 * u[1], .77), .018, opera)
    zidle(3.62, 2.25, 1); zidle(3.66, 3.3, 1); zidle(2.08, 3.35, -1); zidle(2.06, 2.4, -1)
    # na stole
    valec(2.8, 3.1, .75, .8, .11, cihla, .17); koule(2.77, 3.08, .82, .045, mat("citron", "#D9A93A", .5)); koule(2.86, 3.12, .82, .043, mat("citron2", "#CF9C35", .5))
    v = valec(2.95, 2.5, .75, .98, .06, ker, .04)
    list_ = mat("list", "#5E6B4A", .7); vet = mat("vet", "#6B5237", .8)
    for k in range(9):
        a = k * 2.4; r_ = .10 + .05 * (k % 3); h = 1.22 + .07 * (k % 4); e = (2.95 + r_ * math.cos(a), 2.5 + r_ * math.sin(a), h); tyc((2.95, 2.5, .95), e, .0025, vet)
        for j in range(5):
            f = .45 + j * .13; p = Vector((2.95, 2.5, .95)).lerp(Vector(e), f); l = koule(p.x + .02 * math.cos(a + j * 2), p.y + .02 * math.sin(a + j * 2), p.z, .022, list_, .25); l.rotation_euler = (a, j, a)
    # světlo nad stolem
    tyc((2.85, 2.85, Z), (2.85, 2.85, 1.78), .004, cerna); valec(2.85, 2.85, 1.58, 1.78, .21, bila, .05)
    # závěsy, koberec, křeslo vpravo
    latka(OX1 - .12, OX1 + .5, Y - .12, .02, Z - .04, lat); latka(OX0 - .5, OX0 - .02, Y - .12, .02, Z - .04, lat, n=7); tyc((.9, Y - .12, Z - .035), (X, Y - .12, Z - .035), .01, cerna)
    kv(4.62, 3.55, .3, 5.32, 4.35, .43, lat, .05); kv(5.2, 3.553, .31, 5.355, 4.347, .86, lat, .05)
    for yy in (3.52, 4.36):
        tyc((4.66, yy, 0), (4.66, yy, .56), .016, dubk); tyc((5.34, yy, 0), (5.34, yy, .56), .016, dubk); tyc((4.62, yy, .56), (5.38, yy, .56), .018, dubk)
    kv(X - .02, 1.5, 1.05, X, 2.5, 1.85, dubk, .002); kv(X - .024, 1.53, 1.08, X - .02, 2.47, 1.82, bila, 0); kv(X - .026, 1.85, 1.2, X - .024, 2.15, 1.65, cihla, 0)
    kv(0, 4.752, 0, .012, Y, .07, bila, 0); kv(X - .012, -3.4, 0, X, Y, .07, bila, 0)
else:
    # původní stav: obklad, stará linka, topení, flek po obrazu, vybourané kusy
    obk = mat("obk", "#C9CDB6", .25, barva2="#BCC0A5", meritko=9); hned = mat("umak", "#B7A98A", .5, barva2="#AC9C7A", meritko=4); hrana = mat("hrana", "#7A6B52", .6)
    for i in range(23):
        for j in range(4):
            if (i, j) in ((3, 3), (4, 3), (4, 2), (15, 3), (16, 3)): continue
            kv(0, 1.35 + i * .15, .9 + j * .15, .012, 1.498 + i * .15, 1.048 + j * .15, obk, .001)
    for i, (a, b) in enumerate(((1.35, 1.95), (1.95, 2.55), (3.35, 3.95), (3.95, 4.75))):
        kv(0, a + .004, .08, .56, b - .004, .84, hned); kv(.56, a + .03, .12, .572, b - .03, .66, bila); kv(.56, a + .03, .69, .572, b - .03, .82, bila); kv(.572, (a + b) / 2 - .05, .75, .585, (a + b) / 2 + .05, .765, hrana)
    kv(0, 1.33, .84, .6, 2.56, .875, hrana); kv(0, 3.34, .84, .6, 4.76, .875, hrana)
    kv(0, 2.6, .0, .58, 3.3, .85, mat("sporak", "#E6E1D3", .3)); kv(.58, 2.66, .15, .59, 3.24, .6, cerna)
    for a in (1.5, 3.4): kv(0, a, 1.62, .32, a + 1.15, 2.22, hned); kv(.32, a + .02, 1.64, .332, a + .56, 2.2, bila); kv(.32, a + .59, 1.64, .332, a + 1.13, 2.2, bila)
    rad = mat("rad", "#DAD3BF", .45)
    for i in range(16): kv(2.3 + i * .075, Y - .15, .08, 2.355 + i * .075, Y - .04, .38, rad, .02)
    kv(X - .003, 1.5, 1.05, X, 2.5, 1.85, mat("flek", "#E9E1C8", .95), 0)
    # kus příčky, která půjde pryč
    cihl = mat("cihl", "#9A5B41", .9, barva2="#80483a", meritko=9, vypuk=.6); mal = mat("mal", "#B9B0A0", .95)
    for r_ in range(34):
        pos = (.13 if r_ % 2 else 0); z = r_ * .08
        x = X - .27 - pos
        while x > 4.36 + .13 * (r_ % 2) + (.26 if r_ % 7 == 3 else 0):
            kv(x, 3.02, z + .006, x + .255, 3.13, z + .078, cihl, .005); x -= .265
    kv(4.62, 3.03, 0, X, 3.12, Z, mal, 0)
    for k in range(26):
        o = kv(0, 0, 0, .1 + random.random() * .14, .1, .06, cihl if k % 3 else mal, .008); o.location = (4.0 + random.random() * 1.1, 2.3 + random.random() * .65, .035 + (.06 if k > 18 else 0)); o.rotation_euler = (random.random() * .5, random.random() * .4, random.random() * 3)
    tyc((2.85, 2.85, Z), (2.85, 2.85, 2.2), .004, bila); koule(2.85, 2.85, 2.15, .04, bila)
    kv(3.0, 3.6, 0, 3.05, 4.0, .02, hrana)

# světlo: slunce oknem a obloha
sl = bpy.data.lights.new("s", "SUN"); sl.energy = 9 if nova else 2.6; sl.angle = math.radians(1.2); sl.color = (1, .91, .79) if nova else (1, .95, .86)
so = bpy.data.objects.new("s", sl); sc.collection.objects.link(so); so.rotation_euler = Vector((-.62, -1.0, -.62) if nova else (-.3, -1, -.9)).to_track_quat("-Z", "Y").to_euler()
w = bpy.data.worlds.new("w"); sc.world = w
try: w.use_nodes = True
except Exception: pass
bg = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); bg.inputs[0].default_value = (.86, .93, 1, 1); bg.inputs[1].default_value = 1.5 if nova else 1.7
ar = bpy.data.lights.new("o", "AREA"); ar.shape = "RECTANGLE"; ar.size = OX1 - OX0; ar.size_y = OZ1 - OZ0; ar.energy = 85 if nova else 95; ar.color = (.93, .96, 1)
ao = bpy.data.objects.new("o", ar); sc.collection.objects.link(ao); ao.location = ((OX0 + OX1) / 2, Y + .5, (OZ0 + OZ1) / 2); ao.rotation_euler = Vector((0, -1, -.12)).to_track_quat("-Z", "Y").to_euler(); ao.visible_camera = False
do = bpy.data.lights.new("d", "AREA"); do.size = 3; do.energy = 24 if nova else 30; do.color = (.96, .97, 1)
dd = bpy.data.objects.new("d", do); sc.collection.objects.link(dd); dd.location = (2.7, -2.6, 2.5); dd.rotation_euler = Vector((0, 1, -.35)).to_track_quat("-Z", "Y").to_euler(); dd.visible_camera = False

# kamera: svislice zůstávají svislé
ka = bpy.data.cameras.new("k"); ko = bpy.data.objects.new("k", ka); sc.collection.objects.link(ko); sc.camera = ko
ka.lens = 25; ko.location = (3.35, -2.05, 1.32); ko.rotation_euler = (math.radians(90), 0, math.radians(7)); ka.shift_y = -.02
if stav == "detail": ka.lens = 38; ko.location = (2.75, 1.0, 1.3); ko.rotation_euler = (math.radians(90), 0, math.radians(58)); ka.shift_y = -.03

sc.render.engine = "CYCLES"; cy = sc.cycles; cy.device = "CPU"; cy.samples = VZ; cy.use_adaptive_sampling = True; cy.adaptive_threshold = .03
cy.use_denoising = True; cy.denoiser = "OPENIMAGEDENOISE"; cy.max_bounces = 9; cy.diffuse_bounces = 6; cy.sample_clamp_indirect = 6; cy.caustics_reflective = cy.caustics_refractive = False
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = SIR, VYS, 100
sc.view_settings.view_transform = "AgX"
try: sc.view_settings.look = "AgX - Medium High Contrast"
except Exception: pass
sc.view_settings.exposure = .42 if nova else .62
sc.render.image_settings.file_format = "PNG"; sc.render.filepath = vystup
bpy.ops.render.render(write_still=True)
