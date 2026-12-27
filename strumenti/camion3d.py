"""Camion della spazzatura e cassonetto in 3D: li modella e ne fa i fotogrammi per Truck.qml e il dock.
  blender -b -P strumenti/camion3d.py -- USCITA [prova|tutto|cestino]
1 unità = 1 pixel del desktop. X = avanti (destra), Z = in alto, la strada è a z = 0.
Le braccia e le forche ruotano attorno al perno P, con il cassonetto appeso;
la salita e la discesa del cassonetto sono calcolate con le molle, 60 al secondo: il cassonetto dondola, il coperchio
sbatte e i rifiuti cadono davvero. Truck.qml le mostra a velocità giusta."""
import bpy, bmesh, json, math, os, random, sys
from mathutils import Vector, Matrix, noise

OUT, WHAT = (sys.argv[sys.argv.index("--") + 1:] + ["prova"])[:2]
os.makedirs(OUT, exist_ok=True)
YAW, PITCH = math.radians(24), math.radians(11)
W, H, K = 420, 350, 1.6                 # tela in pixel del desktop, ingrandimento
P = Vector((0, 0, 62))                  # perno delle braccia
DOWN, REST, DUMP = -38, 48, 118         # angoli: giù al cassonetto, viaggio, sopra il cassone
RW = 20                                 # raggio delle ruote
FPS = 60
BIN = Vector((119, 0, -37))             # centro del cassonetto quando è nel dock

bpy.ops.wm.read_factory_settings(use_empty=True)
S = bpy.context.scene
COL = S.collection


# ── materiali ──
def mat(name, color, rough=0.4, metal=0.0, coat=0.0, bump=0.0, bscale=0.6, dirt=0.0, emit=0.0, var=0.0, wrinkle=False, edge=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N.get("Principled BSDF") or N["Principled BSDF"]
    c = [((v / 255) / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for v in bytes.fromhex(color)] + [1]
    b.inputs["Base Color"].default_value = c
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Coat Weight"].default_value = coat
    b.inputs["Coat Roughness"].default_value = 0.08
    if emit:
        b.inputs["Emission Color"].default_value = c
        b.inputs["Emission Strength"].default_value = emit
    geo = N.new("ShaderNodeTexCoord")
    if dirt or var:
        n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = 0.09; n.inputs["Detail"].default_value = 8; n.inputs["Roughness"].default_value = 0.65
        L.new(geo.outputs["Object"], n.inputs["Vector"])
        mix = N.new("ShaderNodeMix"); mix.data_type = "RGBA"
        mix.inputs["A"].default_value = c
        mix.inputs["B"].default_value = [c[0] * .28 + .035, c[1] * .28 + .025, c[2] * .28 + .015, 1]
        ramp = N.new("ShaderNodeValToRGB"); ramp.color_ramp.elements[0].position = 0.46; ramp.color_ramp.elements[1].position = 0.78
        L.new(n.outputs[0], ramp.inputs[0])
        # più sporco in basso e negli angoli
        ao = N.new("ShaderNodeAmbientOcclusion"); ao.inputs["Distance"].default_value = 7; ao.samples = 6
        inv = N.new("ShaderNodeMath"); inv.operation = "SUBTRACT"; inv.inputs[0].default_value = 1.05; L.new(ao.outputs["AO"], inv.inputs[1])
        add = N.new("ShaderNodeMath"); add.operation = "ADD"; L.new(ramp.outputs[0], add.inputs[0]); L.new(inv.outputs[0], add.inputs[1])
        mul = N.new("ShaderNodeMath"); mul.operation = "MULTIPLY"; mul.use_clamp = True; mul.inputs[1].default_value = dirt or var
        L.new(add.outputs[0], mul.inputs[0]); L.new(mul.outputs[0], mix.inputs["Factor"]); L.new(mix.outputs["Result"], b.inputs["Base Color"])
        r = N.new("ShaderNodeMath"); r.operation = "MULTIPLY_ADD"; r.use_clamp = True; r.inputs[1].default_value = 0.35; r.inputs[2].default_value = rough
        L.new(mul.outputs[0], r.inputs[0]); L.new(r.outputs[0], b.inputs["Roughness"])
    if edge:                                       # vernice consumata sugli spigoli
        bv = N.new("ShaderNodeBevel"); bv.inputs["Radius"].default_value = 1.5; bv.samples = 4; g2 = N.new("ShaderNodeNewGeometry")
        dt = N.new("ShaderNodeVectorMath"); dt.operation = "DOT_PRODUCT"; L.new(bv.outputs[0], dt.inputs[0]); L.new(g2.outputs["Normal"], dt.inputs[1])
        en = N.new("ShaderNodeTexNoise"); en.inputs["Scale"].default_value = 0.35; en.inputs["Detail"].default_value = 6; L.new(geo.outputs["Object"], en.inputs["Vector"])
        am = N.new("ShaderNodeMath"); am.operation = "MULTIPLY_ADD"; am.inputs[1].default_value = -5; am.inputs[2].default_value = 4.55; L.new(dt.outputs["Value"], am.inputs[0])
        a3 = N.new("ShaderNodeMath"); a3.operation = "ADD"; a3.use_clamp = True; L.new(am.outputs[0], a3.inputs[0]); L.new(en.outputs[0], a3.inputs[1])
        a4 = N.new("ShaderNodeMath"); a4.operation = "MULTIPLY_ADD"; a4.use_clamp = True; a4.inputs[1].default_value = 3 * edge; a4.inputs[2].default_value = -2.1 * edge; L.new(a3.outputs[0], a4.inputs[0])
        m2 = N.new("ShaderNodeMix"); m2.data_type = "RGBA"; m2.inputs["B"].default_value = [min(1, v * .55 + .42) for v in c[:3]] + [1]; m2.inputs["A"].default_value = c
        if b.inputs["Base Color"].links: L.new(b.inputs["Base Color"].links[0].from_socket, m2.inputs["A"])
        L.new(a4.outputs[0], m2.inputs["Factor"]); L.new(m2.outputs["Result"], b.inputs["Base Color"])
    if bump:
        t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = bscale; t.inputs["Detail"].default_value = 4
        if wrinkle: t.inputs["Distortion"].default_value = 1.6
        L.new(geo.outputs["Object"], t.inputs["Vector"])
        bm = N.new("ShaderNodeBump"); bm.inputs["Strength"].default_value = bump; bm.inputs["Distance"].default_value = 1.0
        L.new(t.outputs[0], bm.inputs["Height"]); L.new(bm.outputs["Normal"], b.inputs["Normal"])
    return m


def stripes(name, a, b2, width=7):
    m = mat(name, a, 0.45, coat=0.4)
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]; g = N.new("ShaderNodeTexCoord"); s = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Object"], s.inputs[0])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; L.new(s.outputs["Y"], ad.inputs[0]); L.new(s.outputs["Z"], ad.inputs[1])
    a2 = N.new("ShaderNodeMath"); a2.operation = "ADD"; L.new(ad.outputs[0], a2.inputs[0]); L.new(s.outputs["X"], a2.inputs[1])
    pp = N.new("ShaderNodeMath"); pp.operation = "PINGPONG"; pp.inputs[1].default_value = width; L.new(a2.outputs[0], pp.inputs[0])
    gt = N.new("ShaderNodeMath"); gt.operation = "GREATER_THAN"; gt.inputs[1].default_value = width / 2; L.new(pp.outputs[0], gt.inputs[0])
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
    for k, h in (("A", a), ("B", b2)):
        mx.inputs[k].default_value = [(v / 255) ** 2.2 for v in bytes.fromhex(h)] + [1]
    L.new(gt.outputs[0], mx.inputs["Factor"]); L.new(mx.outputs["Result"], b.inputs["Base Color"])
    return m


ORANGE = mat("arancio", "F28A0A", 0.34, coat=0.7, bump=0.05, bscale=0.9, dirt=0.55, edge=.5)
WHITE = mat("bianco", "F3F1EA", 0.32, coat=0.8, bump=0.03, bscale=0.9, dirt=0.5)
STEEL = mat("acciaio", "59626E", 0.42, metal=0.85, bump=0.12, bscale=1.2, dirt=0.4)
DARK = mat("telaio", "1D222A", 0.6, metal=0.3, bump=0.1, bscale=0.8, var=0.3)
CHROME = mat("cromo", "E9EDF2", 0.12, metal=1.0)
RUBBER = mat("gomma", "15171B", 0.85, bump=0.35, bscale=1.6, var=0.4)
RIM = mat("cerchio", "D6DAE0", 0.3, metal=0.8, dirt=0.35)
GLASS = mat("vetro", "0B1826", 0.05, coat=1.0)
def clear(name, tint, a):
    """vetro: si vede dentro, con i riflessi sopra"""
    m = mat(name, tint, 0.04); N, L = m.node_tree.nodes, m.node_tree.links
    tr = N.new("ShaderNodeBsdfTransparent"); tr.inputs[0].default_value = (.86, .95, .98, 1); gl = N["Principled BSDF"]; gl.inputs["Coat Weight"].default_value = 1
    fr = N.new("ShaderNodeFresnel"); fr.inputs[0].default_value = 1.5; ad = N.new("ShaderNodeMath"); ad.use_clamp = True; ad.inputs[1].default_value = a; L.new(fr.outputs[0], ad.inputs[0])
    mx = N.new("ShaderNodeMixShader"); L.new(ad.outputs[0], mx.inputs[0]); L.new(tr.outputs[0], mx.inputs[1]); L.new(gl.outputs[0], mx.inputs[2])
    L.new(mx.outputs[0], N["Material Output"].inputs["Surface"]); return m


PANE = clear("vetro chiaro", "8FC4E8", -.02)
SEAT = mat("sedile", "2B4A86", 0.7, bump=.1)
SUIT = mat("tuta", "F4F6FA", 0.45, coat=.3)
VISOR = mat("visiera", "12337A", 0.06, coat=1.0)
BLACK = mat("interno", "08090B", 0.9)
YELLOW = mat("braccia", "F5B90F", 0.35, coat=0.6, bump=0.05, dirt=0.5)
AMBER = mat("lampeggiante", "FF8A00", 0.2, emit=0.9, coat=1.0)
LIGHT = mat("faro", "FFF3D0", 0.1, emit=4.0, coat=1.0)
RED = mat("stop", "E3261A", 0.2, emit=1.2, coat=1.0)
BLUE = mat("blu", "1F6FF0", 0.3, coat=0.8)
HAZ = stripes("strisce", "F6F3EA", "E0301E")
GREEN = mat("plastica verde", "22AD60", 0.36, coat=0.45, bump=0.07, bscale=2.2, dirt=0.5, edge=.55)
GREEN2 = mat("coperchio", "168A48", 0.32, coat=0.6, bump=0.06, bscale=2.2, dirt=0.4, edge=.55)
BAND = stripes("fascia", "FFFFFF", "F28A0A", 5)
BAGS = [mat("sacco nero", "20242C", 0.24, coat=0.6, bump=0.9, bscale=0.34, wrinkle=True), mat("sacco bianco", "ECEFF4", 0.32, coat=0.4, bump=0.8, bscale=0.34, wrinkle=True),
        mat("sacco azzurro", "4DA3F5", 0.28, coat=0.5, bump=0.8, bscale=0.34, wrinkle=True)]
CARD = mat("cartone", "B98754", 0.85, bump=0.2, bscale=2.0, var=0.4)


# ── forme ──
def link(o, m, parent=None, bev=0.0, seg=3, smooth=True):
    COL.objects.link(o)
    if m: o.data.materials.append(m)
    if bev:
        x = o.modifiers.new("smusso", "BEVEL"); x.width = bev; x.segments = seg; x.limit_method = "ANGLE"; x.angle_limit = math.radians(35); x.harden_normals = True
    if smooth:
        for p in o.data.polygons: p.use_smooth = True
        if not bev: o.data.set_sharp_from_angle(angle=math.radians(38))
    if parent: o.parent = parent
    return o


def mesh(name, verts, faces):
    me = bpy.data.meshes.new(name); me.from_pydata(verts, [], faces); me.update()
    bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free()
    return bpy.data.objects.new(name, me)


def box(x0, x1, y0, y1, z0, z1, m, parent=None, bev=1.2):
    v = [(x, y, z) for x in (x0, x1) for y in (y0, y1) for z in (z0, z1)]
    return link(mesh("scatola", v, [(0, 1, 3, 2), (4, 6, 7, 5), (0, 4, 5, 1), (2, 3, 7, 6), (0, 2, 6, 4), (1, 5, 7, 3)]), m, parent, bev)


def prism(pts, y0, y1, m, parent=None, bev=1.2):
    n = len(pts); v = [(x, y0, z) for x, z in pts] + [(x, y1, z) for x, z in pts]
    return link(mesh("profilo", v, [tuple(range(n)), tuple(range(n, 2 * n))] + [(i, (i + 1) % n, n + (i + 1) % n, n + i) for i in range(n)]), m, parent, bev)


def rod(a, b, r, m, parent=None, seg=28, bev=0.0, r2=None):
    a, b = Vector(a), Vector(b); d = b - a
    bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=True, segments=seg, radius1=r, radius2=r if r2 is None else r2, depth=d.length)
    me = bpy.data.meshes.new("asta"); bm.to_mesh(me); bm.free()
    me.transform(Matrix.Translation((a + b) / 2) @ d.to_track_quat("Z", "Y").to_matrix().to_4x4())
    return link(bpy.data.objects.new("asta", me), m, parent, bev)


def ball(c, r, m, parent=None, sub=4, squash=(1, 1, 1)):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=sub, radius=r); me = bpy.data.meshes.new("palla"); bm.to_mesh(me); bm.free()
    me.transform(Matrix.Translation(c) @ Matrix.Diagonal((*squash, 1)))
    return link(bpy.data.objects.new("palla", me), m, parent)


def empty(name, loc=(0, 0, 0), parent=None):
    o = bpy.data.objects.new(name, None); COL.objects.link(o); o.location = loc
    if parent: o.parent = parent
    return o


# ── camion ──
truck = empty("camion")
body = empty("cassa", parent=truck)
box(-152, 80, -25, 25, 13, 25, DARK, truck)
for y0, y1 in ((-35, -31), (31, 35)):
    box(-150, -8, y0, y1, 26, 112, ORANGE, body, 2.0)
box(-150, -8, -33, 33, 26, 32, ORANGE, body)
box(-12, -6, -35, 35, 26, 116, ORANGE, body, 2.0)
box(-150, -114, -35, 35, 107, 114, ORANGE, body, 2.5)
box(-24, -7, -35, 35, 110, 116, ORANGE, body, 2.0)
box(-148, -10, -31, 31, 33, 60, BLACK, body, 0)                       # fondo buio del cassone
for y in (-36.6, 36.6):                                               # bordo rinforzato e nervature
    box(-116, -22, min(y, y * .93), max(y, y * .93), 108, 115, STEEL, body, 1.2)
for x in (-145, -14):
    box(x - 3, x + 3, -38.4, -34, 28, 108, ORANGE, body, 1.8)
for z in (45, 101): box(-142, -17, -37.4, -34, z - 2, z + 2, ORANGE, body, 1.4)
for x in (-128, -103, -79, -55, -31): box(x - 1.6, x + 1.6, -37.0, -34, 47, 99, ORANGE, body, 1.2)
box(-150, -8, -38.6, -34, 28, 34, STEEL, body, 1.2)
prism([(-150, 24), (-160, 30), (-165, 60), (-163, 98), (-150, 114)], -36, 36, ORANGE, body, 2.5)    # portellone
box(-166.5, -163, -30, 30, 36, 44, HAZ, body, 0.8)
for y in (-29, 29): box(-168, -164, y - 4, y + 4, 48, 56, RED, body, 1)
# pannello bianco con il pianeta e la scritta
box(-139, -20, -39.2, -36, 55, 91, WHITE, body, 2.6)
box(-139, -20, -39.6, -38, 57.5, 60, BLUE, body, 0.3)
rod((-121, -41.4, 75), (-121, -38.6, 75), 7.6, BLUE, body, 40, 1.4)
bpy.ops.mesh.primitive_torus_add(major_radius=12.4, minor_radius=1.05, major_segments=64)
o = bpy.context.object; o.data.materials.append(BLUE); o.location = (-121, -40.4, 75); o.scale = (1.08, 0.42, 1); o.rotation_euler = (math.radians(90), math.radians(24), 0); o.parent = body
cu = bpy.data.curves.new("scritta", "FONT"); cu.body = "ORBITA"; cu.size = 21; cu.extrude = 0.7; cu.bevel_depth = 0.18; cu.align_x = "CENTER"
import glob
ft = sorted(glob.glob(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/share/fonts/truetype/orbita-bundled/orbita/*.ttf")))
ft = [x for x in ft if "anrope" in x]
if ft: cu.font = bpy.data.fonts.load(ft[-1])
cu.space_character = 1.16; cu.offset = 0.55                                                       # un po' più grassa
o = bpy.data.objects.new("scritta", cu); COL.objects.link(o); cu.materials.append(DARK); o.location = (-63, -39.8, 67.5); o.rotation_euler = (math.radians(90), 0, 0); o.parent = body
for x in range(-138, -18, 10):                                        # rivetti
    for z in (52.5, 93.5): ball((x, -36.4, z), .7, CHROME, body, 2)
box(-150, -8, -39.0, -34, 47.4, 50.6, BLUE, body, .6)                      # riga azzurra che continua sulla cabina
blade = box(-140, -128, -31, 31, 62, 112, STEEL, body, 2); blade.rotation_euler = (0, 0, 0)     # pala del compattatore
rod((-150, -20, 92), (-140, -20, 92), 2.6, CHROME, body, 28, .4); rod((-150, 20, 92), (-140, 20, 92), 2.6, CHROME, body, 28, .4)
# scala dietro, serbatoio e batteria sotto, luci di ingombro
for y in (-34, -20): rod((-168.5, y, 34), (-155, y, 112), 1.1, CHROME, body)
for i in range(7): rod((-167.5 + i * 1.95, -34, 41 + i * 11), (-167.5 + i * 1.95, -20, 41 + i * 11), 0.9, CHROME, body)
rod((-58, -31, 17), (-14, -31, 17), 8.4, CHROME, truck, 40, 1.6)
for x in (-49, -23): rod((x - 1.2, -31, 17), (x + 1.2, -31, 17), 9.0, DARK, truck, 40, 0.4)
for x in (-134, -100, -66, -32): rod((x, -39.6, 31), (x, -38, 31), 1.9, AMBER, body, 20, 0.4)
for y in (-31, 31): box(-153, -151, y - 7, y + 7, 5, 26, RUBBER, truck, 0.5)          # paraspruzzi
# cabina
def cutter(o): o.hide_render = True; o.display_type = "WIRE"; return o


cab = prism([(12, 22), (83, 22), (86, 54), (78, 95), (72, 101), (14, 101)], -34, 34, WHITE, truck, 0)
holes = [prism([(17, 47), (80, 47), (81, 56), (74, 95), (17, 95)], -30, 30, None, truck, 0),
         prism([(38, 57), (76.5, 57), (70, 92), (38, 92)], -60, 60, None, truck, 3), prism([(18, 60), (31, 60), (31, 92), (18, 92)], -60, 60, None, truck, 3),
         box(60, 110, -28.5, 28.5, 57.5, 92, None, truck, 3)]
for h in holes:
    x = cab.modifiers.new("foro", "BOOLEAN"); x.operation = "DIFFERENCE"; x.solver = "EXACT"; x.object = cutter(h)
x = cab.modifiers.new("smusso", "BEVEL"); x.width = 2.6; x.segments = 4; x.limit_method = "ANGLE"; x.angle_limit = math.radians(40); x.harden_normals = True
prism([(11.4, 22), (83.6, 22), (86.6, 45), (11.4, 45)], -34.9, 34.9, ORANGE, truck, 2.4)
for y in (-33.2, 32.4):
    prism([(37, 56), (77.5, 56), (71, 93), (37, 93)], y, y + .8, PANE, truck, 0); prism([(17, 59), (32, 59), (32, 93), (17, 93)], y, y + .8, PANE, truck, 0)
link(mesh("parabrezza", [(84.6, -29, 57), (84.6, 29, 57), (78.0, 29, 92.5), (78.0, -29, 92.5), (83.8, -29, 57), (83.8, 29, 57), (77.2, 29, 92.5), (77.2, -29, 92.5)],
          [(0, 1, 2, 3), (4, 7, 6, 5), (0, 4, 5, 1), (1, 5, 6, 2), (2, 6, 7, 3), (3, 7, 4, 0)]), PANE, truck)
prism([(70, 47), (81, 47), (82, 58), (74, 60)], -29, 29, DARK, truck, 1.5)                                # cruscotto
for y in (-13, 13): box(24, 32, y - 9, y + 9, 47, 78, SEAT, truck, 3); box(24, 46, y - 9, y + 9, 47, 54, SEAT, truck, 3)
# l'autista: un piccolo astronauta
ball((44, -16, 59), 9, SUIT, truck, 4, (1, 1.05, 1.15))
for y in (-23, -5): rod((42, y, 64), (62, y * .7 - 4, 65), 2.9, SUIT, truck, 24, 1.0); ball((63, y * .7 - 4, 65.5), 3.5, ORANGE, truck, 3)
bpy.ops.mesh.primitive_torus_add(major_radius=7.6, minor_radius=1.1, location=(66, -14, 65), rotation=(0, math.radians(-58), 0)); o = bpy.context.object; o.data.materials.append(BLACK); o.parent = truck
head = empty("testa", (48, -17, 76), truck)
ball((0, 0, 0), 11.6, SUIT, head, 5); ball((3.6, -1.6, 0.2), 9.6, VISOR, head, 5, (1, 1, .78)); rod((-2, -12.3, 0), (-2, 12.3, 0), 3.2, ORANGE, head, 28, 0.8)
rod((-2, 6, 9), (-3, 6, 14), .5, DARK, head); ball((-3, 6, 14.5), 1.3, RED, head, 3)
box(12.5, 83.5, -35.4, -34.4, 46.0, 49.2, BLUE, truck, .3)
rod((88.5, -30, 12.5), (88.5, 30, 12.5), 2.1, CHROME, truck, 32, .8)                                     # paraurti tubolare
for y in (-17, 17): rod((86, y, 12.5), (92.6, y, 24), 1.6, CHROME, truck, 24, .5)
for y in (-20, -13): rod((58, y, 107), (76, y, 107), 1.3, CHROME, truck, 28, .2, 3.1); rod((60, y, 102), (60, y, 107), .8, CHROME, truck)   # trombe
for x in (30, 37, 51, 58): ball((x, -27, 102.6), 1.7, AMBER, truck, 3)                                  # lucine sul tetto
for y in (-26, 26): rod((86.5, y - 7, 29), (88.4, y - 7, 29), 2.4, AMBER, truck, 28, .5)
rod((16, 28, 101), (13, 28, 131), .45, DARK, truck); ball((13, 28, 131.6), 1.5, ORANGE, truck, 3)
# visiera parasole, specchi, tergicristalli
prism([(70, 99), (84, 95.5), (84.4, 97.4), (72, 102)], -33, 33, ORANGE, truck, 0.8)
rod((86.6, -20, 59), (82.4, -3, 76), 0.7, BLACK, truck); rod((86.6, 6, 59), (82.4, 23, 76), 0.7, BLACK, truck)
box(34.0, 35.0, -35.4, -34, 26, 95, DARK, truck, 0)
box(38, 46, -36.6, -34.4, 49.5, 52.1, CHROME, truck, 0.8)                                                  # maniglia
for z in (34, 38, 42, 46): box(84, 88, -17, 17, z - 1.2, z + 1.2, DARK, truck, 0.6)                      # griglia
for y in (-26, 26):
    rod((80, y, 37), (88.2, y, 37), 7.2, CHROME, truck, 40, 1.0); rod((87, y, 37), (89.4, y, 37), 5.6, LIGHT, truck, 32, 0.8)
box(79, 92, -37, 37, 10, 22, HAZ, truck, 3)
box(14, 32, -38, -30, 14, 19, STEEL, truck, 1)                                                           # predellino
for z in (68, 86): rod((79, -33, z), (86, -43, z), 1.0, DARK, truck)
box(84.5, 88, -47, -39.5, 63, 90, ORANGE, truck, 2.0); box(84.0, 84.7, -46, -40.5, 65, 88, CHROME, truck, 0.2)
rod((4, -29, 30), (4, -29, 122), 3.0, CHROME, truck, 28, 0.4); rod((4, -29, 44), (4, -29, 92), 4.2, STEEL, truck, 28, 0.8)
box(28, 60, -24, 24, 100, 103.5, DARK, truck, 1)
for y in (-15, 15): rod((44, y, 103), (44, y, 105), 6.4, DARK, truck, 32, 0.6); rod((44, y, 104), (44, y, 112.5), 5.6, AMBER, truck, 32, 2.6)
# ruote: battistrada scolpito e cerchio a 5 fori
wheels = []
for x in (-124, -80, 50):
    for y in (-30, 30):
        w = empty("ruota", (x, y, RW), truck); wheels.append(w); s = -1 if y < 0 else 1
        rod((0, -7, 0), (0, 7, 0), RW, RUBBER, w, 72, 3.0)
        for i in range(32):
            a = i / 32 * math.tau; g = box(-1.2, 1.2, -6.6, 6.6, RW - 1, RW + .7, RUBBER, w, 0); g.rotation_euler = (0, a, 0)
        rod((0, s * 6, 0), (0, s * 7.6, 0), RW - 3.4, RUBBER, w, 60, 0.7)                 # fianco della gomma
        rod((0, s * 3, 0), (0, s * 8.0, 0), 12.6, RIM, w, 56, 1.4); rod((0, s * 7, 0), (0, s * 8.3, 0), 10.0, STEEL, w, 48, 0.4)
        rod((0, s * 6, 0), (0, s * 10.4, 0), 5.0, ORANGE, w, 40, 1.6)
        for i in range(6):
            a = i / 6 * math.tau; rod((7.6 * math.cos(a), s * 7, 7.6 * math.sin(a)), (7.6 * math.cos(a), s * 9.2, 7.6 * math.sin(a)), 1.25, CHROME, w, 20, 0.3)
            b = a + math.pi / 6; rod((11 * math.cos(b), s * 7.6, 11 * math.sin(b)), (11 * math.cos(b), s * 8.15, 11 * math.sin(b)), 1.0, BLACK, w, 16)
    arc = lambda q, d: [(x + q * math.cos(math.radians(a)), RW + q * math.sin(math.radians(a))) for a in range(0, 181, 9)][::d]
    if x > 0:
        for y in (-39.6, 25.6): prism(arc(RW + 5.4, 1) + arc(RW + 2.6, -1), y, y + 14, ORANGE, truck, 0.6)
# parafango unico per le due ruote dietro
giro = lambda x, q, a, b: [(x + q * math.cos(math.radians(t)), RW + q * math.sin(math.radians(t))) for t in range(a, b, 9 if b > a else -9)]
for y in (-39.6, 25.6): prism(giro(-124, RW + 6, 180, 89) + giro(-80, RW + 6, 90, -1) + giro(-80, RW + 2.8, 0, 172) + giro(-124, RW + 2.8, 9, 181), y, y + 14, ORANGE, truck, 0.6)

# ── braccia (disegnate nella posizione "giù", rispetto al perno) ──
arms = empty("braccia", P)


def arm_shape(pts, w):
    c = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(0, i - 1)], pts[i], pts[i + 1], pts[min(len(pts) - 1, i + 2)]
        for t in [k / 8 for k in range(8)]:
            c.append(tuple(.5 * (2 * p1[j] + (p2[j] - p0[j]) * t + (2 * p0[j] - 5 * p1[j] + 4 * p2[j] - p3[j]) * t * t + (3 * p1[j] - p0[j] - 3 * p2[j] + p3[j]) * t ** 3) for j in (0, 1)))
    c.append(pts[-1]); l, r = [], []
    for i, q in enumerate(c):
        a, b = c[max(0, i - 1)], c[min(len(c) - 1, i + 1)]; dx, dz = b[0] - a[0], b[1] - a[1]; n = math.hypot(dx, dz)
        k = w * (1 - .3 * i / len(c)) / 2; l.append((q[0] - dz / n * k, q[1] + dx / n * k)); r.append((q[0] + dz / n * k, q[1] - dx / n * k))
    return l + r[::-1]


ARM = [(0, 0), (40, 13), (80, 12), (101, -14), (103, -58), (97, -99)]
for y in (-43, 38):
    prism(arm_shape(ARM, 13), y, y + 5, YELLOW, arms, 1.2)
    for q in (ARM[0], ARM[3], ARM[5]): rod((q[0], y - 1, q[1]), (q[0], y + 6, q[1]), 4.4, STEEL, arms, 28, 0.8)
rod((97, -42, -99), (97, 42, -99), 3.6, STEEL, arms, 28, 0.6)
rod((0, -44, 0), (0, 44, 0), 4.2, STEEL, arms, 28, 0.6)
for y in (-26.5, 24):
    box(95, 142, y, y + 2.5, -102, -96, STEEL, arms, 0.8)
# pistoni
pistons = []
for y in (-46, 46):
    pistons.append((y, rod((0, 0, 0), (0, 0, 1), 4.0, DARK, truck, 28), rod((0, 0, 0), (0, 0, 1), 2.3, CHROME, truck, 28)))
    rod((26, y - 3, 34), (26, y + 3, 34), 5, STEEL, truck, 28, 0.8)

# ── cassonetto (attorno al suo centro) ──
can = empty("cassonetto")
bx, by, bz = 17.5, 22, 20


def tub():
    ring = lambda x, y, z: [(-x, -y, z), (x, -y, z), (x, y, z), (-x, y, z)]
    v = ring(bx - 3.4, by - 3, -bz) + ring(bx, by, bz - 2)
    o = link(mesh("vasca", v, [(3, 2, 1, 0)] + [(i, (i + 1) % 4, 4 + (i + 1) % 4, 4 + i) for i in range(4)]), GREEN, can)
    s = o.modifiers.new("spessore", "SOLIDIFY"); s.thickness = 1.8; s.offset = -1
    b = o.modifiers.new("smusso", "BEVEL"); b.width = 2.2; b.segments = 4; b.limit_method = "ANGLE"
    for p in o.data.polygons: p.use_smooth = True
    return o


tub()
def rim(z0, z1, o, i_):                                               # bordo in un pezzo solo, così gli angoli sono pieni
    r = lambda k, z: [(-bx - k, -by - k, z), (bx + k, -by - k, z), (bx + k, by + k, z), (-bx - k, by + k, z)]
    v = r(o, z0) + r(o, z1) + r(i_, z1) + r(i_, z0); f = []
    for q in range(4):
        n_ = (q + 1) % 4
        for a in range(4): b = (a + 1) % 4; f.append((a * 4 + q, a * 4 + n_, b * 4 + n_, b * 4 + q))
    return link(mesh("bordo", v, f), GREEN, can, 1.2)


rim(bz - 5, bz - 1, 2, -1.4)
for x in (-9, 0, 9): box(x - 1.3, x + 1.3, -by - .9, -by + 3, -bz + 4, bz - 5, GREEN, can, 0.8)
for y in (-13, 0, 13): box(bx - 3.2, bx + .5, y - 1.5, y + 1.5, -bz + 4, bz - 5, GREEN, can, 0.8)
for y in (-by - 2.2, by - 1.0):                                        # tasche per le forche, una per angolo
    for x in (-12.5, 12.5): box(x - 4.2, x + 4.2, y, y + 3.2, -13.2, -7.8, STEEL, can, 1.0); box(x - 2.8, x + 2.8, y - .15, y + 3.35, -12.1, -8.9, BLACK, can, .6)
box(-bx + 1.4, bx - 1.4, -by - .75, -by + 2.6, -5.6, -2.4, BAND, can, .3)      # fascia rifrangente
rod((0, -by - 1.5, 6.0), (0, -by + 1.2, 6.0), 7.0, WHITE, can, 48, 0.6); rod((0, -by - 2.3, 6.0), (0, -by, 6.0), 3.4, BLUE, can, 40, 0.9)
bpy.ops.mesh.primitive_torus_add(major_radius=5.5, minor_radius=.5, major_segments=56); o = bpy.context.object; o.data.materials.append(BLUE); o.location = (0, -by - 1.9, 6.0); o.scale = (1.0, .36, .3); o.rotation_euler = (math.radians(90), math.radians(24), 0); o.parent = can
for y in (-9, 9): rod((bx + 2.6, y - 5, 9), (bx + 2.6, y + 5, 9), 1.0, CHROME, can, 24, .3); [rod((bx - 1, y + q, 9), (bx + 2.6, y + q, 9), .9, CHROME, can, 20, .2) for q in (-5, 5)]
for x in (-11.5, 11.5):
    for y in (-15.5, 15.5):
        rod((x, y - 1.7, -bz - 1.8), (x, y + 1.7, -bz - 1.8), 3.5, RUBBER, can, 40, 0.9); rod((x, y - 2, -bz - 1.8), (x, y + 2, -bz - 1.8), 1.7, CHROME, can, 28, 0.4)
        for q in (-2.7, 2.1): box(x - 1.3, x + 1.3, y + q, y + q + .6, -bz - 2.6, -bz + 2, STEEL, can, 0.2)
        rod((x, y, -bz), (x, y, -bz + 2.6), 2.6, STEEL, can, 28, .4)
lid = empty("coperchio", (bx + 1, 0, bz - 0.5), can)
n = 9
prof = [(-(2 * bx + 3.5) * i / n, 0.6 + 4.2 * math.sin(math.pi * (.08 + .84 * i / n))) for i in range(n + 1)]
prism(prof + [(x, z - 2.2) for x, z in prof[::-1]], -by - 2.4, by + 2.4, GREEN2, lid, 0.7)
for y in (-13, 0, 13): prism([(x * .96 - 1, z + 1.0) for x, z in prof[1:-1]] + [(x * .96 - 1, z - 1) for x, z in prof[1:-1][::-1]], y - 1.5, y + 1.5, GREEN2, lid, 0.5)
rod((1, -by, 0), (1, by, 0), 1.7, STEEL, lid, 24, 0.4)
for y in (-10, 10): rod((-2 * bx - 5.5, y - 5, .2), (-2 * bx - 5.5, y + 5, .2), 1.1, ORANGE, lid, 24, .4); [rod((-2 * bx - 2, y + q, .2), (-2 * bx - 5.5, y + q, .2), 1.0, ORANGE, lid, 20, .2) for q in (-5, 5)]

# ── rifiuti ──
random.seed(4)
junk = []


def bag(c, r, m):
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=5, radius=1)
    for v in bm.verts:
        d = v.co.normalized(); k = 1 + .16 * noise.noise(d * 2.2 + Vector(c)) + .07 * noise.noise(d * 6 + Vector(c))
        if d.z > .8: k += (d.z - .8) * 2.3                          # il nodo in cima
        v.co = Vector((d.x, d.y, d.z * .86)) * k * r
    me = bpy.data.meshes.new("sacco"); bm.to_mesh(me); bm.free()
    o = link(bpy.data.objects.new("sacco", me), m); o.modifiers.new("liscio", "SUBSURF").render_levels = 1
    o.rotation_euler = (random.uniform(-.4, .4), random.uniform(-.4, .4), random.uniform(0, 6)); junk.append((o, Vector(c)))


bag((-6, -11, 13), 9.6, BAGS[1]); bag((7, -9, 12), 9.2, BAGS[0]); bag((-7, 8, 13), 9.6, BAGS[2]); bag((6, 10, 12), 9.4, BAGS[1]); bag((0, 0, 17), 8.6, BAGS[0]); bag((0, 1, 2), 11, BAGS[0])
c = box(-5, 5, -3.5, 3.5, -4, 4, CARD, None, 0.4); c.rotation_euler = (.5, .4, .7); junk.append((c, Vector((-9, 0, 19))))


# roba piccola: resta nel cassonetto finché non si rovescia
PAPER = mat("carta", "F7F8FB", 0.6, bump=.5, bscale=.7, wrinkle=True); TIN = mat("latta", "C9D3DF", .3, metal=.8); SKY = mat("azzurro", "3F97F6", .4, coat=.4); SUN = mat("giallo", "F6C73C", .5, coat=.3)
def gruppo(f):
    g = empty("cosina"); f(g); junk.append((g, Vector((random.uniform(-9, 9), random.uniform(-13, 13), 10)))); return g
def lattina(m):
    def f(g): rod((0, 0, -4.4), (0, 0, 4.4), 2.7, m, g, 32, .7); rod((0, 0, -4.7), (0, 0, 4.7), 2.2, TIN, g, 28, .4)
    return f
def bottiglia(g): rod((0, 0, -6), (0, 0, 2.6), 2.7, SKY, g, 32, 1.1); rod((0, 0, 2.4), (0, 0, 5), 2.4, SKY, g, 28, 0, 1.1); rod((0, 0, 4.8), (0, 0, 7), 1.35, WHITE, g, 24, .3)
def lisca(g):                                                     # la lisca di pesce dei cartoni animati
    rod((-6.5, 0, 0), (5.5, 0, 0), .75, WHITE, g, 16)
    for x, h in ((-3.2, 3.0), (-.4, 3.8), (2.4, 3.2)): rod((x, 0, -h), (x, 0, h), .65, WHITE, g, 16)
    prism([(5, -2.9), (10.6, 0), (5, 2.9)], -1.5, 1.5, WHITE, g, .9); ball((6.8, -1.4, .5), .75, BLACK, g, 2)
    prism([(-6, 0), (-10, 3.6), (-9, 0), (-10, -3.6)], -.8, .8, WHITE, g, .4)
def banana(g):
    v = [(7 * math.cos(t), 0, 7 * math.sin(t) - 5) for t in [math.radians(20 + 20 * i) for i in range(8)]]
    for i in range(7): rod(v[i], v[i + 1], [1, 1.7, 2.1, 2.2, 2.1, 1.7, 1.0][i], SUN, g, 20, .3, [1.7, 2.1, 2.2, 2.1, 1.7, 1.0, .6][i])
def palla(g): ball((0, 0, 0), 4.2, PAPER, g, 4, (1, .9, .85))
def scatola(g): box(-4, 4, -2.6, 2.6, -5.5, 5.5, SKY, g, .5); box(-4.1, 4.1, -2.7, 2.7, 0, 3.2, WHITE, g, .3)
GROSSI = len(junk)
for f in (lisca, lattina(ORANGE), palla, banana, bottiglia, lattina(BLUE), palla, scatola): gruppo(f)


# ── posa ──
def lerp(a, b, t): return a + (b - a) * max(0, min(1, t))
def smooth(a, b, x): t = max(0, min(1, (x - a) / (b - a))); return t * t * (3 - 2 * t)


JUNK_ROT = [o.rotation_euler.copy() for o, _ in junk]
FORCHE = Vector((97, 0, -99)) + P                                 # il cassonetto dondola attorno alle forche
VIA = Matrix.Translation((0, 0, -20000))                          # via dalla scena: nascondendoli Cycles scambia i materiali


def posto(theta, dondola=0.0):
    """dove sta il cassonetto con le braccia a quell'angolo"""
    R = Matrix.Rotation(-math.radians(theta - DOWN), 4, "Y")
    return Matrix.Translation(P) @ R @ Matrix.Translation(FORCHE - P) @ Matrix.Rotation(math.radians(-dondola), 4, "Y") @ Matrix.Translation(BIN - FORCHE)


def pose(theta, bin_=True, full=False, wheel=0.0, lidopen=0.0, show_truck=True, dondola=0.0, roba=None, morso=0.0, guarda=None):
    """roba = matrici dei rifiuti (None = al loro posto nel cassonetto); morso = quanto il cassone è schiacciato dal compattatore"""
    R = Matrix.Rotation(-math.radians(theta - DOWN), 4, "Y")            # antiorario visto di lato
    arms.matrix_world = Matrix.Translation(P) @ R
    M = posto(theta, dondola); can.matrix_world = M
    deg = theta - DOWN
    lid.rotation_euler = (0, math.radians(lidopen), 0)
    for i, (o, c) in enumerate(junk):
        if roba is not None: o.matrix_world = roba[i] or VIA
        else: o.matrix_world = M @ Matrix.Translation(c) @ JUNK_ROT[i].to_matrix().to_4x4() if full and bin_ and i < GROSSI else VIA
    q = deg if guarda is None else guarda
    head.rotation_euler = (0, math.radians(-lerp(0, 34, q / 110)), math.radians(-14 + lerp(0, 10, q / 90)))     # segue il cassonetto con lo sguardo
    for w in wheels: w.rotation_euler = (0, wheel, 0)
    body.scale = (1 + morso * .35, 1 + morso * .5, 1 - morso); body.location = (28 * morso, 0, 27 * morso)
    v = Vector((38, 0, 12.5)); hinge = P + R @ v
    for y, cyl, st in pistons:
        A, B = Vector((26, y, 34)), Vector((hinge.x, y, hinge.z)); d = B - A; q = d.to_track_quat("Z", "Y").to_matrix().to_4x4()
        L = d.length; cl = min(34, L * .62)
        cyl.matrix_world = Matrix.Translation(A) @ q @ Matrix.Diagonal((1, 1, cl, 1)); st.matrix_world = Matrix.Translation(A) @ q @ Matrix.Diagonal((1, 1, L, 1))
    if not bin_: can.matrix_world = VIA
    if not show_truck: truck.location.z = -20000; arms.matrix_world = VIA


# ── il tempo: molle vere, calcolate prima di disegnare ──
class Molla:
    def __init__(s, x, k, c): s.x, s.v, s.k, s.c = x, 0.0, k, c
    def passo(s, a, dt, spinta=0.0): s.a = (a - s.x) * s.k - s.v * s.c + spinta; s.v += s.a * dt; s.x += s.v * dt; return s.x
def jerk(t): t = max(0, min(1, t)); return t * t * t * (10 + t * (6 * t - 15))         # parte e arriva da ferma


SCOSSE = (1.58, 1.82, 2.06); SU = 2.72; GIU = 1.55
def salita():
    """aggancia con uno strappo, solleva, rovescia, tre scosse: [(angolo, dondolio, coperchio, rifiuti)]"""
    arm, don, cop = Molla(DOWN, 420, 34), Molla(0, 190, 8), Molla(0, 150, 9); out = []; N_ = 8; dt = 1 / FPS / N_
    rnd = random.Random(11); lib = [None] * len(junk)                    # quando si stacca: (posto, velocità, giro)
    quando = [SCOSSE[0] - .06, SCOSSE[1] + .05, SCOSSE[0] + .09, SCOSSE[1] - .03, SCOSSE[2] - .02, SCOSSE[2] + .06, SCOSSE[0] - .12] + [SCOSSE[0] - .10 + .066 * i for i in range(len(junk) - GROSSI)]
    for i in range(round(SU * FPS) + 1):
        for j in range(N_ if i else 0):
            t = (i - 1 + (j + 1) / N_) / FPS
            a = DOWN + 7 * jerk((t - .08) / .12) - 4 * jerk((t - .22) / .14) + (DUMP - DOWN - 3) * jerk((t - .36) / 1.06)
            for q in SCOSSE: a += 11 * math.sin(math.pi * max(0, min(1, (t - q + .06) / .17)))
            arm.passo(a, dt); don.passo(0, dt, -1.25 * arm.a); don.x = max(-10, min(10, don.x))
            deg = arm.x - DOWN + don.x; riposo = 80 * smooth(88, 140, deg)
            cop.passo(riposo, dt, .22 * arm.a - .3 * don.a)
            if cop.x < 0: cop.x = 0; cop.v = abs(cop.v) * .35
            cop.x = min(cop.x, 104)
        t = i / FPS; M = posto(arm.x, don.x); roba = []
        coda = smooth(SU - .3, SU, t); th, dd, cc = lerp(arm.x, DUMP, coda), don.x * (1 - coda), cop.x
        if t > 0: cc = max(cc, 40 * smooth(.0, .1, t) * (1 - smooth(1.9, 2.3, t))) if deg < 100 else cc
        for n, (o, c) in enumerate(junk):
            rot = JUNK_ROT[n].to_matrix().to_4x4()
            if t < quando[n]:
                salto = max(0, 120 * (t - .19) - 380 * (t - .19) ** 2) if t > .19 and n in (0, 3, 6) else 0      # lo strappo fa saltare i sacchi di sopra
                roba.append(M @ Matrix.Translation(c + Vector((0, 0, salto))) @ rot if n < GROSSI else None); continue
            if lib[n] is None:
                grosso = n < GROSSI; p0 = M @ (Vector((c.x * .6, c.y * .75, c.z)) if grosso else Vector((c.x, -26, 20)))
                meta = Vector((rnd.uniform(-104, -46), rnd.uniform(-15, 15), 60)) if grosso else Vector((rnd.uniform(-132, -104) if n % 2 else rnd.uniform(-46, -18), -20, 60)); vz = rnd.uniform(20, 60) if grosso else rnd.uniform(70, 150); G_ = 900 if grosso else 720
                T_ = (vz + math.sqrt(vz * vz + 2 * G_ * max(1, p0.z - meta.z))) / G_
                lib[n] = (p0, Vector(((meta.x - p0.x) / T_, (meta.y - p0.y) / T_, vz)), Vector((rnd.uniform(-7, 7), rnd.uniform(5, 13) * rnd.choice((-1, 1)), rnd.uniform(-5, 5))) * (.5 if grosso else 1), M.to_quaternion().to_matrix().to_4x4() @ rot, quando[n], T_)
            p0, v0, w0, R0, t0, T_ = lib[n]; g = t - t0
            if g > T_: roba.append(None); continue
            p = p0 + v0 * g + Vector((0, 0, -(450 if n < GROSSI else 360) * g * g))
            roba.append(Matrix.Translation(p) @ Matrix.Rotation(w0.x * g, 4, "X") @ Matrix.Rotation(w0.y * g, 4, "Y") @ Matrix.Rotation(w0.z * g, 4, "Z") @ R0 @ Matrix.Scale(1 if n < GROSSI else 1.4, 4))
        # quello che è già caduto fa sobbalzare il cassone
        colpi = sum(.028 * math.exp(-9 * (t - l[4] - l[5])) * math.sin(34 * (t - l[4] - l[5])) * (1 if n < GROSSI else .35) for n, l in enumerate(lib) if l and t > l[4] + l[5])
        out.append((th, dd, cc, roba, max(-.03, min(.045, colpi))))
    print("SALITA dondolio", round(max(abs(x[1]) for x in out), 1), "angoli", round(min(x[0] for x in out), 1), round(max(x[0] for x in out), 1), "ultimo rifiuto", round(max(l[4] + l[5] for l in lib), 2)); return out, max(l[4] + l[5] for l in lib)


def discesa():
    """lo riporta giù veloce, frena, lo posa; il coperchio si chiude sbattendo e il cassone schiaccia tutto"""
    arm, don, cop = Molla(DUMP, 420, 36), Molla(0, 190, 8), Molla(80, 130, 7); out = []; N_ = 8; dt = 1 / FPS / N_; cop.x = salita_[-1][2]; botto = 0
    for i in range(round(GIU * FPS) + 1):
        for j in range(N_ if i else 0):
            t = (i - 1 + (j + 1) / N_) / FPS
            arm.passo(DUMP + 5 * math.sin(math.pi * max(0, min(1, t / .2))) + (DOWN + 9 - DUMP) * jerk((t - .08) / .98) - 9 * jerk((t - 1.08) / .22), dt)
            don.passo(0, dt, -1.25 * arm.a); don.x = max(-10, min(10, don.x)); cop.passo(80 * smooth(70, 140, arm.x - DOWN + don.x), dt, .22 * arm.a - .3 * don.a)
            if cop.x < 0:
                if not botto: botto = t
                cop.x = 0; cop.v = abs(cop.v) * .42
            cop.x = min(cop.x, 104)
        t = i / FPS; coda = smooth(GIU - .16, GIU, t)
        m = .075 * math.sin(math.pi * jerk((t - .30) / .5)) - .035 * math.exp(-7 * max(0, t - .8)) * math.sin(26 * max(0, t - .8))
        out.append((lerp(arm.x, DOWN, coda), don.x * (1 - coda), cop.x * (1 - coda), None, m))
    print("DISCESA dondolio", round(max(abs(x[1]) for x in out), 1), "angoli", round(min(x[0] for x in out), 1), round(max(x[0] for x in out), 1), "il coperchio sbatte a", round(botto, 2)); return out, botto


NR = 34
def abbassa(i):                                                   # le forche: prendono la rincorsa e scendono; all'inverso risalgono
    t = i / (NR - 1); return REST + 9 * math.sin(math.pi * min(1, t / .42)) * (1 - t) + (DOWN - REST) * jerk((t - .14) / .86)


salita_, caduti = salita(); discesa_, botto = discesa()


# ── luce, camera ──
w = bpy.data.worlds.new("cielo"); S.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links
bg = N.get("Background"); env = N.new("ShaderNodeTexEnvironment")
env.image = bpy.data.images.load(os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles/studiolights/world/interior.exr"))
L.new(env.outputs[0], bg.inputs[0]); bg.inputs[1].default_value = 0.75


def area(loc, target, size, power, color):
    d = bpy.data.lights.new("luce", "AREA"); d.size = size; d.energy = power; d.color = color
    o = bpy.data.objects.new("luce", d); COL.objects.link(o); o.location = loc
    o.rotation_euler = (Vector(target) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()


area((-140, -330, 420), (0, 0, 60), 170, 3.4e6, (1, .95, .87))
area((330, -190, 160), (60, 0, 40), 150, 1.0e6, (.75, .86, 1))
area((-60, 300, 330), (0, 0, 80), 200, 2.4e6, (.62, .78, 1))
pl = bpy.data.lights.new("abitacolo", "POINT"); pl.energy = 1.1e5; pl.shadow_soft_size = 8; pl.color = (1, .93, .82); po = bpy.data.objects.new("abitacolo", pl); COL.objects.link(po); po.location = (70, -20, 88); po.parent = truck
cam = bpy.data.objects.new("camera", bpy.data.cameras.new("camera")); COL.objects.link(cam); S.camera = cam; cam.data.type = "ORTHO"; cam.data.clip_end = 5000
D = Vector((math.sin(YAW) * math.cos(PITCH), -math.cos(YAW) * math.cos(PITCH), math.sin(PITCH)))
RIGHT = Vector((math.cos(YAW), math.sin(YAW), 0)); UP = Vector((-math.sin(YAW) * math.sin(PITCH), math.cos(YAW) * math.sin(PITCH), math.cos(PITCH)))
SHEAR = math.tan(YAW) * math.sin(PITCH)               # raddrizza la strada: lo fa camion-monta.py sulle immagini
cam.rotation_euler = D.to_track_quat("Z", "Y").to_euler()


def view(center, w, h, k):
    cam.location = Vector(center) + D * 1500; cam.data.ortho_scale = max(w, h)
    S.render.resolution_x, S.render.resolution_y = round(w * k), round(h * k); S.render.resolution_percentage = 100


S.render.engine = "CYCLES"; S.render.film_transparent = True; S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"
S.cycles.samples = 32; S.cycles.use_denoising = True; S.cycles.max_bounces = 6; S.render.use_persistent_data = True
S.view_settings.view_transform = "Standard"; S.view_settings.look = "None"; S.view_settings.exposure = -0.35
pr = bpy.context.preferences.addons["cycles"].preferences; pr.compute_device_type = "METAL"; pr.get_devices()
for d in pr.devices: d.use = d.type == "METAL"
S.cycles.device = "GPU"


def shot(name):
    S.render.filepath = os.path.join(OUT, name + ".png"); bpy.ops.render.render(write_still=True)


CENTER = Vector((6, 0, 92))
scr = lambda p: [round(v, 2) for v in ((Vector(p) - CENTER).dot(RIGHT) + W / 2, H / 2 - (Vector(p) - CENTER).dot(UP))]
json.dump({"w": W, "h": H, "k": K, "shear": SHEAR, "bin": scr(BIN), "road": scr((0, -30, 0)), "wheel": RW * math.cos(YAW), "fps": FPS, "np": len(salita_), "ne": len(discesa_), "nr": NR, "scosse": SCOSSE, "caduti": round(caduti, 2), "botto": round(botto, 2), "cassone": scr((-79, 0, 108)), "lampi": [scr((44, -15, 109)), scr((44, 15, 109))], "fari": [scr((90, -26, 37)), scr((90, 26, 37))], "nero": scr((4, -29, 122)), "sinistra": scr((-168, 0, 0)), "destra": scr((92, 0, 0))},
          open(os.path.join(OUT, "misure.json"), "w"))
if WHAT == "cestino":
    pass
view(CENTER, W, H, K)
if WHAT == "cabina":
    view((50, 0, 70), 120, 90, 6); pose(REST, False); shot("cab"); sys.exit()
def sali(i): t, d, c, r, m = salita_[i]; pose(t, True, True, lidopen=c, dondola=d, roba=r, morso=m)
def scendi(i): t, d, c, r, m = discesa_[i]; pose(t, True, lidopen=c, dondola=d, morso=m)
if WHAT == "prova":
    S.cycles.samples = 8; view(CENTER, W, H, .8)
    for i in range(0, len(salita_), 6): sali(i); shot(f"p{i:03d}")
    for i in range(0, len(discesa_), 6): scendi(i); shot(f"e{i:03d}")
    for i in range(0, NR, 6): pose(abbassa(i), False); shot(f"r{i:03d}")
elif WHAT.startswith("tutto"):
    PARTE = WHAT[5:]                       # tutto = ogni cosa; tutto:v,r oppure tutto:p, tutto:e = solo quelle fasi; tutto:p/0/3 = un fotogramma ogni tre, per farne di più insieme
    PARTE, DA, OGNI = (PARTE.split("/") + ["0", "1"])[:3] if PARTE else ("", "0", "1"); DA, OGNI = int(DA), int(OGNI)
    vuole = lambda c: not PARTE or c in PARTE
    for i in range(10 * vuole("v"))[DA::OGNI]: pose(REST, False, wheel=math.radians(72 * i / 10)); shot(f"v{i:02d}")
    for i in range(NR * vuole("r"))[DA::OGNI]: pose(abbassa(i), False); shot(f"r{i:03d}")
    for i in range(len(salita_) * vuole("p"))[DA::OGNI]: sali(i); shot(f"p{i:03d}")
    for i in range(len(discesa_) * vuole("e"))[DA::OGNI]: scendi(i); shot(f"e{i:03d}")
if WHAT not in ("cestino", "tutto"): sys.exit()
view(BIN + UP * 12, 84, 84, 4)             # 84 px: 68 il cassonetto, il resto e' posto per il coperchio aperto
S.cycles.samples = 128
TUTTI = [c.copy() for _, c in junk]
pose(DOWN, True, True, show_truck=False, lidopen=40); shot("cestino-pieno")
for i, (o, c) in enumerate(junk): c.z -= ([-1, -1, 60, 60, 60, 0, 60] + [60] * 20)[i]            # poca roba: due sacchi e basta
pose(DOWN, True, True, show_truck=False, lidopen=21); shot("cestino-poco")
for (o, c), v in zip(junk, TUTTI): c.z = v.z
pose(DOWN, True, False, show_truck=False); shot("cestino-vuoto")
pose(DOWN, True, False, show_truck=False, lidopen=68); shot("cestino-aperto")
