"""Vyrenderuje vizitky na stole (Blender, Cycles). Spuštění: python karty.py vystup.png [sirka] [vyska] [vzorky]"""
import bpy, math, sys
from pathlib import Path
from mathutils import Vector
N = Path(__file__).resolve().parent / "nahledy"
out = sys.argv[1]; SIR, VYS, VZ = (int(sys.argv[i]) if len(sys.argv) > i else d for i, d in ((2, 1000), (3, 600), (4, 24)))
bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
lin = lambda h: tuple((c / 12.92 if c <= .04045 else ((c + .055) / 1.055) ** 2.4) for c in (int(h[i:i + 2], 16) / 255 for i in (1, 3, 5))) + (1,)


def mat(barva, drs=.6, barva2=None, scale=(1, 1, 1), obr=None, sp=.3):
    m = bpy.data.materials.new("m")
    try: m.use_nodes = True
    except Exception: pass
    t = m.node_tree; b = next(n for n in t.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Base Color"].default_value = lin(barva); b.inputs["Roughness"].default_value = drs; b.inputs["Specular IOR Level"].default_value = sp
    if obr:
        i = t.nodes.new("ShaderNodeTexImage"); i.image = bpy.data.images.load(str(obr)); i.interpolation = "Cubic"; t.links.new(i.outputs[0], b.inputs["Base Color"])
    if barva2:
        c = t.nodes.new("ShaderNodeTexCoord"); p = t.nodes.new("ShaderNodeMapping"); p.inputs["Scale"].default_value = scale; n = t.nodes.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 1; n.inputs["Detail"].default_value = 7
        r = t.nodes.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].color = lin(barva); r.color_ramp.elements[1].color = lin(barva2); r.color_ramp.elements[0].position = .35; r.color_ramp.elements[1].position = .68
        for x, y in ((c.outputs["Object"], p.inputs[0]), (p.outputs[0], n.inputs["Vector"]), (n.outputs["Fac"], r.inputs[0]), (r.outputs[0], b.inputs["Base Color"])): t.links.new(x, y)
    return m


def deska(cx, cy, z, w, h, d, uh, m, horni=None, zk=.0):
    """Kvádr ležící na stole, volitelně s potištěnou horní stranou. Míry v centimetrech."""
    a, b = w / 2, h / 2
    me = bpy.data.meshes.new("d"); me.from_pydata([(x, y, q) for q in (0, d) for x, y in ((-a, -b), (a, -b), (a, b), (-a, b))], [], [(3, 2, 1, 0), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7), (4, 5, 6, 7)])
    me.materials.append(m)
    uv = me.uv_layers.new()
    if horni:
        me.materials.append(horni); me.polygons[5].material_index = 1
        for li, q in zip(me.polygons[5].loop_indices, ((0, 0), (1, 0), (1, 1), (0, 1))): uv.data[li].uv = q
    o = bpy.data.objects.new("d", me); sc.collection.objects.link(o); o.location = (cx, cy, z); o.rotation_euler.z = math.radians(uh)
    if zk: e = o.modifiers.new("b", "BEVEL"); e.width = zk; e.segments = 3
    return o


pap = mat("#F7F5F1", .8); K = {k: mat("#FFFFFF", .62, obr=N / f"{k}.png", sp=.08) for k in ("a1", "a2", "b1", "b2", "c1", "c2")}
kamen = mat("#DDD6CA", .55, "#CFC7B9", (.12, .12, .12)); dub = mat("#B98F62", .5, "#D0AA7D", (.06, 1.3, 1)); glaz = mat("#ECE7DD", .16); hrana = mat("#B5805F", .8)
deska(0, 0, -2, 120, 90, 2, 0, kamen)
deska(-17.2, 5.2, 0, 19.5, 34, 1.6, 0, dub, zk=.12)
D = .045
for i, (x, y, u) in enumerate(((.05, -.03, .6), (-.04, .05, -.5), (0, 0, 0))): deska(-14.2 + x, 5.6 + y, 1.6 + i * D, 9, 5, D, 8 + u, pap, K["a1"])
deska(-13.9, -.6, 1.6, 9, 5, D, 3, pap, K["a2"])
for i in range(7): deska(-1.3 + .03 * math.sin(i * 2), 5.3 + .03 * math.cos(i * 3), i * D, 9, 5, D, -4 + .3 * math.sin(i), pap, K["b1"])
deska(-.6, -1.2, 0, 9, 5, D, -9, pap, K["b2"])
# obkládačka 7,5 cm měřená vizitkou
deska(12.75 - .0, 1.9, 0, 7.5, 7.5, .75, 0, glaz, zk=.08)
deska(12.75 + .25, 1.9 + 3.75 + 2.86, 0, 9, 5, D, 0, pap, K["c1"])
deska(12.6, -5.2, 0, 9, 5, D, 6, pap, K["c2"])
su = bpy.data.lights.new("s", "SUN"); su.energy = 3.6; su.angle = math.radians(2.2); su.color = (1, .92, .8); so = bpy.data.objects.new("s", su); sc.collection.objects.link(so); so.rotation_euler = Vector((.75, -.6, -.75)).to_track_quat("-Z", "Y").to_euler()
# okenní příčle vrhají stín
tm = mat("#222222")
for x in (-52, -24): deska(x, 34, 40, 2.2, 90, 1, 0, tm)
w = bpy.data.worlds.new("w"); sc.world = w
try: w.use_nodes = True
except Exception: pass
g = next(n for n in w.node_tree.nodes if n.type == "BACKGROUND"); g.inputs[0].default_value = (.93, .96, 1, 1); g.inputs[1].default_value = .62
ka = bpy.data.cameras.new("k"); ko = bpy.data.objects.new("k", ka); sc.collection.objects.link(ko); sc.camera = ko
ka.lens = 70; ko.location = (-.4, -26, 78); ko.rotation_euler = (Vector((-.4, 1.0, 0)) - ko.location).to_track_quat("-Z", "Y").to_euler(); ka.clip_end = 500
sc.render.engine = "CYCLES"; c = sc.cycles; c.samples = VZ; c.use_denoising = True; c.denoiser = "OPENIMAGEDENOISE"; c.max_bounces = 5
sc.render.resolution_x, sc.render.resolution_y = SIR, VYS; sc.view_settings.view_transform = "Standard"; sc.view_settings.exposure = -.22
sc.render.filepath = out; bpy.ops.render.render(write_still=True)
