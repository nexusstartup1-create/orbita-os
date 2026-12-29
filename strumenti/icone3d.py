"""Icone delle app di Orbita: oggetti veri in 3D (stessa mano del camion della spazzatura) che escono da una piastrella.
  blender -b -P strumenti/icone3d.py -- USCITA [nome…]        (disegni originali, 512×512 con fondo trasparente)"""
import bpy, bmesh, math, os, sys
from mathutils import Vector, Matrix
OUT, *ONLY = sys.argv[sys.argv.index("--") + 1:]
os.makedirs(OUT, exist_ok=True)


def lin(h): return [((v / 255) / 12.92 if v / 255 <= .04045 else ((v / 255 + .055) / 1.055) ** 2.4) for v in bytes.fromhex(h)] + [1]


def new():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    w = bpy.data.worlds.new("w"); s.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links
    e = N.new("ShaderNodeTexEnvironment"); e.image = bpy.data.images.load(os.path.join(bpy.utils.resource_path("LOCAL"), "datafiles/studiolights/world/studio.exr"))
    L.new(e.outputs[0], N["Background"].inputs[0]); N["Background"].inputs[1].default_value = 0.65

    def area(loc, size, p, c=(1, 1, 1)):
        d = bpy.data.lights.new("l", "AREA"); d.size = size; d.energy = p; d.color = c; o = bpy.data.objects.new("l", d); s.collection.objects.link(o)
        o.location = loc; o.rotation_euler = (-Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    area((-1.6, 3.4, 4.2), 1.5, 200); area((2.6, -2.4, 3), 2.5, 60, (.8, .88, 1)); area((0, 0, 9), 5, 95); s.collection.objects[-1].visible_glossy = False      # schiarisce senza specchiarsi
    c = bpy.data.objects.new("c", bpy.data.cameras.new("c")); s.collection.objects.link(c); s.camera = c
    c.data.type = "ORTHO"; c.data.ortho_scale = 2.0; c.location = (0, 0, 10)
    s.render.engine = "CYCLES"; s.render.film_transparent = True; s.render.resolution_x = s.render.resolution_y = int(os.environ.get("LATO", 512))
    s.render.image_settings.file_format = "PNG"; s.render.image_settings.color_mode = "RGBA"
    s.cycles.samples = int(os.environ.get("CAMPIONI", 160)); s.cycles.use_denoising = True; s.cycles.max_bounces = 10; s.view_settings.view_transform = "Standard"
    p = bpy.context.preferences.addons["cycles"].preferences; p.compute_device_type = "METAL"; p.get_devices()
    for d in p.devices: d.use = d.type == "METAL"
    s.cycles.device = "GPU"


def mat(color, rough=.25, coat=1.0, glass=0.0, metal=0.0, to=None, emit=0.0, ior=1.35):
    m = bpy.data.materials.new("m"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]
    b.inputs["Base Color"].default_value = lin(color); b.inputs["Roughness"].default_value = rough; b.inputs["Coat Weight"].default_value = coat; b.inputs["Coat Roughness"].default_value = .04
    b.inputs["Metallic"].default_value = metal; b.inputs["Transmission Weight"].default_value = glass; b.inputs["IOR"].default_value = ior
    if emit: b.inputs["Emission Color"].default_value = lin(color); b.inputs["Emission Strength"].default_value = emit
    if to:      # sfumatura dall'alto (color) al basso (to)
        g = N.new("ShaderNodeNewGeometry"); x = N.new("ShaderNodeSeparateXYZ"); r = N.new("ShaderNodeMapRange"); r.inputs[1].default_value = .85; r.inputs[2].default_value = -.85
        k = N.new("ShaderNodeMix"); k.data_type = "RGBA"; k.inputs["A"].default_value = lin(color); k.inputs["B"].default_value = lin(to)
        L.new(g.outputs["Position"], x.inputs[0]); L.new(x.outputs["Y"], r.inputs[0]); L.new(r.outputs[0], k.inputs["Factor"]); L.new(k.outputs["Result"], b.inputs["Base Color"])
    return m


def plate(pts, z, h, m, bev=.035):
    """forma piatta spessa h, con i bordi stondati, appoggiata a z"""
    c = bpy.data.curves.new("c", "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"
    sp = c.splines.new("POLY"); sp.points.add(len(pts) - 1); sp.use_cyclic_u = True
    for q, (x, y) in zip(sp.points, pts): q.co = (x, y, 0, 1)
    c.bevel_depth = bev; c.bevel_resolution = 6; c.extrude = max(0.001, h / 2 - bev); c.offset = -bev
    o = bpy.data.objects.new("p", c); bpy.context.collection.objects.link(o); o.location.z = z + h / 2; c.materials.append(m); return o


def rrect(x0, y0, x1, y1, r, n=14):
    out = []
    for cx, cy, a in ((x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180), (x1 - r, y0 + r, 270)):
        out += [(cx + r * math.cos(math.radians(a + 90 * i / n)), cy + r * math.sin(math.radians(a + 90 * i / n))) for i in range(n + 1)]
    return out


def disc(x, y, r, n=72): return [(x + r * math.cos(math.tau * i / n), y + r * math.sin(math.tau * i / n)) for i in range(n)]
def turn(pts, a, c=(0, 0)): a = math.radians(a); return [(c[0] + (x - c[0]) * math.cos(a) - (y - c[1]) * math.sin(a), c[1] + (x - c[0]) * math.sin(a) + (y - c[1]) * math.cos(a)) for x, y in pts]


def tube(pts, r, m, z, radii=None, cyc=False):
    c = bpy.data.curves.new("t", "CURVE"); c.dimensions = "3D"; c.bevel_depth = r; c.bevel_resolution = 10; c.use_fill_caps = True
    sp = c.splines.new("POLY"); sp.points.add(len(pts) - 1); sp.use_cyclic_u = cyc
    for i, (q, p) in enumerate(zip(sp.points, pts)): q.co = (p[0], p[1], p[2] if len(p) > 2 else 0, 1); q.radius = radii[i] if radii else 1
    o = bpy.data.objects.new("t", c); bpy.context.collection.objects.link(o); o.location.z = z; c.materials.append(m)
    for p, k in (((pts[0]), 0), ((pts[-1]), -1)):
        if not cyc: ball((p[0], p[1], z + (p[2] if len(p) > 2 else 0)), r * (radii[k] if radii else 1), m)
    return o


def ball(c, r, m):
    if r < .002: return
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, location=c, segments=64, ring_count=32); o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o


def bent(pts, n=10, rad=.12):
    """spezzata con gli angoli arrotondati"""
    out = [pts[0]]
    for a, b, c in zip(pts, pts[1:], pts[2:]):
        a, b, c = map(Vector, (a, b, c)); p, q = b + (a - b).normalized() * rad, b + (c - b).normalized() * rad
        out += [tuple(p * (1 - t) ** 2 + b * 2 * t * (1 - t) + q * t * t) for t in [i / n for i in range(n + 1)]]
    return out + [pts[-1]]


def base(a, b):
    n, R = 160, .93; e = 4.6
    f = lambda v: math.copysign(abs(v) ** (2 / e), v)
    pts = [(R * f(math.cos(math.tau * i / n)), R * f(math.sin(math.tau * i / n))) for i in range(n)]
    plate(pts, -.3, .3, mat(a, .3, 1, to=b), .075)


WHITE = lambda: mat("FFFFFF", .22, .8)
GLASS = lambda c="FFFFFF", r=.16: mat(c, r, 1, glass=.92)


class gira:
    """tutto quello che si crea qui dentro e' un oggetto solo, girato di tre quarti e staccato dalla piastrella"""
    aperti = 0

    def __init__(s, x=-14, y=22, z=-4, k=1.0, at=(0, 0, .34)): s.a = (x, y, z); s.k = k; s.at = at
    def __enter__(s): s.dentro = gira.aperti > 0; gira.aperti += 1; s.prima = set(bpy.data.objects); return s
    def __exit__(s, *_):
        gira.aperti -= 1
        e = bpy.data.objects.new("gruppo", None); bpy.context.collection.objects.link(e)
        for o in set(bpy.data.objects) - s.prima:
            if o is not e and not o.parent: o.parent = e
        e.rotation_euler = [math.radians(v) for v in s.a]; e.location = s.at; e.scale = (s.k * (1.1 if s.at[2] >= .2 and not s.dentro else 1),) * 3


def vernice(c, rough=.3, coat=.8, metal=0.0, grana=.08, usura=.25, fine=9, to=None):
    """vernice o plastica vera: un filo di buccia d'arancia, piu' scura e opaca negli angoli"""
    m = mat(c, rough, coat, metal=metal, to=to); N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]
    g = N.new("ShaderNodeTexCoord"); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = fine; n.inputs["Detail"].default_value = 6; L.new(g.outputs["Object"], n.inputs["Vector"])
    u = N.new("ShaderNodeBump"); u.inputs["Strength"].default_value = grana; u.inputs["Distance"].default_value = .05; L.new(n.outputs[0], u.inputs["Height"]); L.new(u.outputs[0], b.inputs["Normal"])
    a = N.new("ShaderNodeAmbientOcclusion"); a.inputs["Distance"].default_value = .22; a.samples = 8
    f = N.new("ShaderNodeMath"); f.operation = "SUBTRACT"; f.inputs[0].default_value = 1; L.new(a.outputs["AO"], f.inputs[1])
    h = N.new("ShaderNodeMath"); h.operation = "MULTIPLY"; h.use_clamp = True; h.inputs[1].default_value = usura * 1.8; L.new(f.outputs[0], h.inputs[0])
    x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; q = lin(c); x.inputs["A"].default_value = q; x.inputs["B"].default_value = [q[0] * .3, q[1] * .33, q[2] * .42, 1]
    if to: L.new(b.inputs["Base Color"].links[0].from_socket, x.inputs["A"])
    L.new(h.outputs[0], x.inputs["Factor"]); L.new(x.outputs["Result"], b.inputs["Base Color"]); return m


CROMO = lambda: mat("E8EDF4", .14, 0, metal=1)
ACCIAIO = lambda: vernice("B4BFCE", .3, .2, metal=.9, grana=.015, fine=40)
CARTA = lambda c="FBFBF8": vernice(c, .6, .1, grana=.12, usura=.12, fine=22)
ARANCIO = lambda: vernice("FF8A1E", .28, .9)
BLU = lambda: vernice("1F6FF0", .28, .9)
CIELO = lambda: vernice("5DB4FF", .28, .9)
NAVY = lambda: vernice("122A66", .3, .9)
AVORIO = lambda: vernice("F1EDE2", .38, .6)


def cilindro(x, y, z0, z1, r, m, bev=.02): return plate(disc(x, y, r), z0, z1 - z0, m, bev)


def vite(x, y, z, r=.035):
    cilindro(x, y, z, z + .02, r, CROMO(), .006); plate(turn(rrect(x - r * .7, y - .006, x + r * .7, y + .006, .004), 35, (x, y)), z + .012, .012, mat("30384A", .5, 0), .001)


def terminale():
    """un piccolo monitor d'altri tempi"""
    base("2B55B8", "0C1E57")
    with gira(-12, 26, 0, .92, (-.02, .03, .3)):
        c = AVORIO(); w = vernice("CFC9BA", .45, .4)
        plate(rrect(-.34, -.78, .34, -.6, .05), -.06, .5, w, .04); plate(rrect(-.14, -.66, .14, -.48, .03), .08, .24, w, .02)     # piede
        plate(rrect(-.5, -.38, .5, .5, .12), -.42, .4, w, .1)                                                               # retro
        plate(rrect(-.66, -.52, .66, .62, .13), -.08, .42, c, .07)
        plate(rrect(-.55, -.3, .55, .52, .1), .32, .035, vernice("2A3140", .4, .5), .015)
        plate(rrect(-.5, -.25, .5, .47, .1), .335, .05, mat("06122E", .08, 1, to="0E2A66"), .024)
        g = mat("7FD0FF", .3, 0, emit=2.6)
        tube(bent([(-.34, .3), (-.13, .12), (-.34, -.06)], rad=.04), .04, g, .395); tube([(-.02, -.07), (.24, -.07)], .036, g, .395)
        for i in range(5): plate(rrect(-.54 + i * .075, -.46, -.5 + i * .075, -.37, .015), .335, .012, mat("4A4A48", .6, 0), .004)
        ball((.34, -.415, .345), .042, mat("FF8A1E", .2, 1, emit=.7)); cilindro(.49, -.415, .33, .4, .058, ACCIAIO())


def file():
    """una cartella vera, con dentro i fogli"""
    base("FFFFFF", "CFE4FB")
    with gira(-16, 24, -3, .95, (0, .0, .3)):
        b = vernice("2F86F5", .32, .8, to="1450CC"); a = rrect(-.68, -.52, .68, .42, .1)
        t = rrect(-.68, 0, -.06, .6, .1); plate(a[:15] + [(.08, .42)] + t[:30] + a[30:], -.18, .07, b, .03)
        plate(turn(rrect(-.54, -.44, .5, .56, .03), 3), -.06, .02, CARTA("DDEBFB"), .006)
        plate(turn(rrect(-.52, -.44, .56, .5, .03), -3), .0, .02, CARTA(), .006); 
        for i, x in enumerate((.1, .34)): tube(turn([(-.38, .4 - i * .1), (x, .4 - i * .1)], -3), .013, mat("8FB4E4", .5, 0), .026)
        plate(rrect(-.72, -.58, .72, .3, .1), .1, .1, vernice("55AEFF", .24, 1, to="1F6FF0"), .045)
        plate(rrect(-.5, -.42, .06, -.2, .035), .195, .02, CARTA(), .008); tube([(-.42, -.31), (-.08, -.31)], .018, mat("8FB4E4", .5, 0), .218)
        plate(rrect(.36, -.6, .5, -.3, .02), .19, .025, ARANCIO(), .01)


def cometa():
    """una cometa che e' anche un pianeta con l'anello: la testa davanti, la coda di tre getti che si assottigliano"""
    n = 70
    for off, w, c, z, a in ((.19, .16, "FF9A2E", -.02, .92), (-.17, .18, "6CC4FF", .02, .88), (.0, .3, "2F7BFF", .1, 1.0)):
        t = [(-.86 * a + (.34 + .86 * a) * i / n - off * .75, -.8 * a + (.28 + .8 * a) * i / n + off + .1 * math.sin(math.pi * i / n), 0) for i in range(n + 1)]
        tube(t, w, vernice(c, .5, 0, usura=.2, grana=.03), z, radii=[.12 + .88 * (i / n) ** .85 for i in range(n + 1)])
    C = (.3, .26, .42)
    ball(C, .47, vernice("EAF3FF", .5, 0, grana=.35, usura=.4, fine=4, to="5C9BFF"))
    for a, d, q in ((95, .3, .07), (170, .25, .05), (35, .2, .045), (215, .1, .06)):
        x, y = C[0] + d * math.cos(math.radians(a)), C[1] + d * math.sin(math.radians(a)); ball((x, y, C[2] + math.sqrt(.47 ** 2 - d * d) - q * .74), q, vernice("A9C8F4", .6, 0))
    r = tube([(.68 * math.cos(math.tau * i / 200), .2 * math.sin(math.tau * i / 200), -.65 * math.sin(math.tau * i / 200)) for i in range(200)], .05, vernice("FF8A1E", .5, 0, usura=.2), 0, cyc=True)
    r.location = C; r.rotation_euler.z = math.radians(28)


def negozio():
    """la borsa della spesa"""
    base("FFFFFF", "D8E7F8")
    with gira(-10, 28, 0, .95, (.0, -.04, .3)):
        b = vernice("2F86F5", .34, .8, to="124BC8"); s = vernice("0F3FA8", .45, .5)
        plate([(-.5, .3), (.5, .3), (.56, -.66), (-.56, -.66)], -.24, .48, b, .03)
        plate([(-.46, .315), (.46, .315), (.46, .24), (-.46, .24)], -.2, .4, mat("0A1F55", .7, 0), .005)
        for z in (-.2, .235):
            tube([(-.24, .18, 0)] + [(.24 * math.cos(math.radians(a)), .36 + .3 * math.sin(math.radians(a)), 0) for a in range(180, -1, -9)] + [(.24, .18, 0)], .034, CARTA("F4F6FA"), z + .02)
        for x in (-.24, .24): cilindro(x, .18, .235, .262, .055, CROMO(), .01)
        w = vernice("FFFFFF", .3, .8); plate(rrect(-.055, -.3, .055, .04, .03), .23, .07, w, .02); plate([(-.21, -.24), (.21, -.24), (0, -.48)], .23, .07, w, .02)
        with gira(0, 0, -16, 1, (.36, -.02, .3)): plate([(-.1, -.16), (.1, -.16), (.1, .1), (0, .18), (-.1, .1)], 0, .025, ARANCIO(), .008); cilindro(0, .09, .02, .032, .025, mat("FFFFFF", .4, 0), .004)


def paesaggio(z):
    plate(rrect(-.42, -.24, .42, .44, .02), z, .02, mat("6FC0FF", .3, to="E4F3FF"), .005)
    ball((.2, .24, z + .03), .085, mat("FFA02E", .25, emit=.5))
    plate([(-.42, -.24), (-.42, -.02), (-.16, .22), (.14, -.12), (.2, -.24)], z + .02, .03, vernice("2F6BE8", .5, .3), .008); plate([(-.25, .14), (-.16, .225), (-.07, .125), (-.12, .09), (-.16, .13), (-.2, .09)], z + .04, .02, vernice("FFFFFF", .4, .3), .005)
    plate([(-.12, -.24), (.16, .06), (.42, -.14), (.42, -.24)], z + .045, .03, vernice("123C9C", .5, .3), .008)


def immagini():
    """due stampe istantanee"""
    base("58B0FF", "1756DC")
    with gira(-12, 20, 0, .98, (0, 0, .24)):
        plate(turn(rrect(-.6, -.62, .44, .6, .04), 13), -.1, .035, CARTA("E6EDF7"), .01)
        plate(turn(rrect(-.5, -.34, .34, .5, .02), 13), -.07, .012, mat("0F2E7A", .25, 1), .003)
    with gira(-14, 22, -7, .98, (.08, -.03, .48)):
        plate(rrect(-.52, -.6, .52, .56, .04), 0, .045, CARTA(), .014); paesaggio(.045)
        tube([(-.3, -.43, 0), (-.12, -.4, 0), (.02, -.45, 0), (.2, -.41, 0)], .014, mat("1F6FF0", .4, 0), .05)


def ritocca():
    """una stampa e il pennello che la colora"""
    base("FFFFFF", "D3E4F7")
    with gira(-14, 20, 4, .95, (-.05, .02, .28)): plate(rrect(-.54, -.6, .54, .58, .04), 0, .045, CARTA("F7F9FC"), .014); paesaggio(.045); tube([(-.36, -.43, 0), (-.2, -.37, 0), (-.04, -.45, 0), (.1, -.4, 0)], .035, ARANCIO(), .05)
    with gira(-8, 12, -42, 1, (.3, -.14, .74)):
        plate(rrect(-.075, .02, .075, .82, .06), -.07, .14, NAVY(), .055); plate(rrect(-.085, -.18, .085, .06, .02), -.08, .16, CROMO(), .045)
        plate([(-.085, -.16), (.085, -.16), (.075, -.3), (0, -.46), (-.075, -.3)], -.07, .14, ARANCIO(), .05)


def matita(k=1):
    v = lambda x0, y0, x1, y1, m, r=.02: plate(rrect(x0, y0, x1, y1, r), -.1, .2, m, .05)
    v(-.1, -.34, .1, .5, BLU()); v(-.105, .46, .105, .6, CROMO(), .01); v(-.1, .58, .1, .74, vernice("FF8FA3", .5, .3), .06)
    c = bpy.data.objects.new("x", None)
    for r0, r1, a, b, m in ((.1, .03, -.34, -.56, vernice("F2CF9E", .6, .1)), (.034, .004, -.54, -.62, mat("1A2233", .4, 0))):
        bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r0, radius2=r1, depth=a - b, location=(0, (a + b) / 2, 0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth()


def note():
    base("FFB247", "F07E08")
    with gira(-16, 22, -4, .95, (-.05, -.02, .28)):
        plate(rrect(-.52, -.64, .52, .6, .07), -.14, .06, NAVY(), .025)
        for i in range(4): plate(rrect(-.49 + i * .004, -.61, .49, .56, .05), -.075 + i * .036, .03, CARTA(), .008)
        for i, x in enumerate((.3, .34, .34, .0)): tube([(-.34, .28 - i * .19), (x, .28 - i * .19)], .017, mat("7FAEEA" if i else "1F6FF0", .5, 0), .075)
        for i in range(7):
            x = -.39 + i * .13; cilindro(x, .46, .06, .078, .036, mat("2A3140", .6, 0), .004)
            tube([(x, .46 + .13 * math.sin(math.radians(a)) + .06, .0 + .16 * math.cos(math.radians(a)) - .02) for a in range(-28, 200, 12)], .02, CROMO(), .0)
    with gira(-10, 10, -40, .98, (.33, -.14, .72)): matita()


def programmi():
    """un dischetto: dentro ci sono i programmi degli altri sistemi"""
    base("F4F9FF", "A9CBF2")
    with gira(-13, 24, -3, .93, (0, 0, .32)):
        p = rrect(-.68, -.68, .68, .68, .07); p = [(x, y) for x, y in p if not (x > .5 and y > .5)]; i = max(range(len(p)), key=lambda q: p[q][0] + (p[q][1] > 0) * .001)
        plate([(.68, .52), (.52, .68)] + rrect(-.68, -.68, .68, .68, .07)[15:], -.1, .2, vernice("1E57D6", .34, .8, to="0E2F92"), .035)
        plate(rrect(-.36, .16, .4, .67, .03), .09, .035, ACCIAIO(), .012); plate(rrect(.12, .23, .28, .6, .02), .115, .012, mat("0B1A44", .5, 0), .003)
        plate(rrect(-.52, -.66, .52, .02, .04), .09, .025, CARTA(), .008); plate(rrect(-.52, -.1, .52, .02, .02), .112, .012, ARANCIO(), .003)
        t = bpy.data.curves.new("t", "FONT"); t.body = ".exe"; t.size = .42; t.extrude = .012; t.bevel_depth = .004; t.align_x = "CENTER"; t.offset = .008
        t.font = bpy.data.fonts.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/share/fonts/truetype/orbita-bundled/RobotoMono-700.ttf"))
        o = bpy.data.objects.new("t", t); bpy.context.collection.objects.link(o); o.location = (0, -.45, .125); t.materials.append(mat("122A66", .4, .3))


def aggiornamenti():
    """il pianeta e due frecce che gli girano intorno"""
    base("FFFFFF", "CFE2F8")
    with gira(-24, 20, 0, 1, (0, 0, .36)):
        ball((0, 0, 0), .33, vernice("4AA8FF", .28, 1, to="0D2F8F", grana=.2))
        for s, m in ((0, BLU()), (180, ARANCIO())):
            R = .6; a = [math.radians(s + d) for d in range(38, 172, 4)]
            pts = [(R * math.cos(t), R * math.sin(t)) for t in a]; inn = [(.44 * math.cos(t), .44 * math.sin(t)) for t in a]
            plate(pts + inn[::-1], -.09, .18, m, .05)
            e = math.radians(s + 36); c = Vector((.52 * math.cos(e), .52 * math.sin(e))); d = Vector((math.sin(e), -math.cos(e))); n = Vector((math.cos(e), math.sin(e)))
            plate([tuple(c + n * .24), tuple(c + d * .34), tuple(c - n * .24)], -.09, .18, m, .05)


def backup():
    """una piccola cassaforte"""
    base("4AA2FA", "1448C6")
    with gira(-12, 27, 0, .92, (-.01, .02, .28)):
        for x in (-.44, .44): plate(rrect(x - .12, -.76, x + .12, -.6, .03), -.2, .4, vernice("2A3140", .5, .4), .03)
        plate(rrect(-.66, -.66, .66, .62, .09), -.36, .56, vernice("EEF3FA", .34, .8, to="B9CAE0"), .06)
        plate(rrect(-.54, -.54, .54, .5, .06), .19, .05, vernice("5C6E8C", .4, .5), .015); plate(rrect(-.5, -.5, .5, .46, .06), .21, .09, vernice("F7FAFE", .3, .9, to="CBD9EB"), .035)
        cilindro(.08, -.02, .29, .33, .3, ACCIAIO()); cilindro(.08, -.02, .32, .39, .23, NAVY(), .025)
        for i in range(12): a = math.tau * i / 12; plate(turn(rrect(.075, .15, .085, .19, .003), i * 30, (.08, -.02)), .385, .01, WHITE(), .002)
        for i in range(3): tube(turn([(-.16, -.02), (.32, -.02)], i * 60 + 12, (.08, -.02)), .026, CROMO(), .46); 
        cilindro(.08, -.02, .39, .51, .075, CROMO())
        for y in (-.32, .28): plate(rrect(-.6, y - .1, -.47, y + .1, .03), .2, .12, CROMO(), .03)
        ball((.38, .34, .305), .035, mat("FF8A1E", .2, emit=1.2))


def calcolatrice():
    """una calcolatrice da tavolo d'altri tempi: legno, schermo verde a pixel, tasti bombati e lo scontrino che esce"""
    with gira(-15, 22, 0, .92, (.02, -.03, .1)):
        l = vernice("A96B3D", .5, 0, grana=.25, usura=.5, fine=5, to="6E3F22"); n = vernice("2A2420", .6, 0, usura=.5)
        plate(rrect(-.42, .5, .42, 1.02, .02), -.2, .025, CARTA("FFFDF4"), .006)                        # scontrino
        for k, (x0, x1, c) in enumerate(((-.3, .06, "A79C86"), (.02, .3, "3A3128"), (-.3, -.02, "A79C86"))): plate(rrect(x0, .9 - k * .075, x1, .925 - k * .075, .01), -.176, .008, mat(c, .8, 0), .002)
        plate(rrect(-.64, -.86, .64, .74, .15), -.3, .42, l, .09); plate(rrect(-.54, -.76, .54, .64, .09), .1, .05, n, .018)
        plate(rrect(-.48, .22, .48, .58, .06), .14, .035, vernice("14110F", .6, 0), .012); plate(rrect(-.44, .26, .44, .54, .035), .165, .02, mat("B9D97C", .7, 0, emit=.16, to="8FB552"), .007)
        D = {"4": ("101", "101", "111", "001", "001"), "2": ("111", "001", "111", "100", "111")}; q = .043; k1 = mat("21330F", .8, 0)
        for c, ch in enumerate("42"):
            for r, row in enumerate(D[ch]):
                for x, v in enumerate(row):
                    if v == "1": X, Y = .08 + c * .175 + x * q, .5 - r * q; plate(rrect(X, Y - q, X + q, Y, .001), .184, .012, k1, .001)
        b = lambda: vernice("F4ECDF", .5, 0, usura=.4)
        for r in range(3):
            for c in range(4):
                x, y = -.48 + c * .247, .1 - r * .28
                if c == 3 and r > 1: continue
                h = .52 if c == 3 and r == 1 else .24
                plate(rrect(x, y - h, x + .22, y, .055), .13, .11, vernice("FF8A1E", .5, 0, usura=.4) if c == 3 and r else vernice("8A5530", .5, 0, usura=.4) if c == 3 else b(), .038)


def ruota(n, r0, r1, foro, z, h, m, a0=0, c=(0, 0), bev=.03):
    p = []
    for i in range(n):
        g = 360 / n
        for d, r in ((-.33 * g, r0), (-.2 * g, r1), (.2 * g, r1), (.33 * g, r0)): t = math.radians(a0 + i * g + d); p.append((c[0] + r * math.cos(t), c[1] + r * math.sin(t)))
    o = plate(p, z, h, m, bev)
    sp = o.data.splines.new("POLY"); q = disc(c[0], c[1], foro); sp.points.add(len(q) - 1); sp.use_cyclic_u = True
    for a, (x, y) in zip(sp.points, q[::-1]): a.co = (x, y, 0, 1)
    return o


def impostazioni():
    """ingranaggi di metallo"""
    base("FFFFFF", "BBD2EE")
    with gira(-16, 24, 0, .98, (0, 0, .34)):
        ruota(10, .46, .62, .27, -.12, .24, vernice("C3CEDD", .27, .3, metal=.92, grana=.015, fine=40), 8, (-.1, .1), .045)
        cilindro(-.1, .1, -.1, .1, .29, NAVY(), .02); cilindro(-.1, .1, .08, .14, .2, BLU(), .03); cilindro(-.1, .1, .13, .18, .075, CROMO(), .02)
        for i in range(5): a = math.radians(i * 72 + 20); vite(-.1 + .37 * math.cos(a), .1 + .37 * math.sin(a), .115, .034)
        ruota(8, .22, .32, .09, -.02, .2, ARANCIO(), 4, (.47, -.42), .035); cilindro(.47, -.42, 0, .24, .1, CROMO(), .03)


def mac():
    """un disco d'installazione .dmg"""
    base("7A8AA8", "2B3A5C")
    with gira(-14, 24, -3, .95, (0, 0, .32)):
        plate(rrect(-.6, -.7, .6, .7, .12), -.16, .32, vernice("EEF2F8", .3, .8, to="C2CFE0"), .06); cilindro(0, .14, .15, .165, .47, ACCIAIO(), .005); cilindro(0, .14, .16, .185, .43, vernice("DDE6F2", .16, 1, metal=.8, grana=.01), .01); cilindro(0, .14, .18, .22, .13, BLU(), .015)
        tube([(.46, -.52, 0), (.3, -.34, 0), (.1, .0, 0)], .035, NAVY(), .24); cilindro(.46, -.52, .15, .29, .09, CROMO()); plate(rrect(-.5, -.6, .1, -.42, .04), .15, .02, ARANCIO(), .006)
        t = bpy.data.curves.new("t", "FONT"); t.body = ".dmg"; t.size = .17; t.extrude = .006; t.align_x = "CENTER"; t.offset = .004
        t.font = bpy.data.fonts.load(os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/share/fonts/truetype/orbita-bundled/RobotoMono-700.ttf"))
        o = bpy.data.objects.new("t", t); bpy.context.collection.objects.link(o); o.location = (-.2, -.555, .18); t.materials.append(WHITE())


def appunti():
    """una cartellina con la molla"""
    base("6CBBFF", "2468E8")
    with gira(-14, 24, -3, .95, (0, -.03, .3)):
        plate(rrect(-.56, -.68, .56, .62, .09), -.1, .1, vernice("16317A", .4, .7, to="0C1D52"), .035)
        plate(turn(rrect(-.46, -.58, .46, .46, .025), -2), .0, .018, CARTA("DCE6F3"), .005); plate(rrect(-.46, -.58, .46, .46, .025), .022, .018, CARTA(), .005)
        plate(rrect(-.27, .42, .27, .6, .04), .03, .1, CROMO(), .035); plate(rrect(-.14, .54, .14, .74, .07), .04, .07, CROMO(), .03); cilindro(0, .65, .1, .125, .045, mat("0C1D52", .5, 0), .005)
        for i, x in enumerate((.32, .32, .1)):
            y = .22 - i * .24; plate(rrect(-.36, y - .055, -.25, y + .055, .02), .04, .02, ARANCIO() if i == 0 else CIELO(), .006); tube([(-.16, y), (x, y)], .022, mat("A9BEDB", .5, 0), .045)



def soffietto(m1, m2, z0, z1, a, b, cy=0, n=7):
    """pieghe che si stringono da a (mezza larghezza, mezza altezza) a b venendo avanti"""
    for k in range(n):
        t = k / (n - 1); w, h = a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t; z = z0 + (z1 - z0) * t; p = (z1 - z0) / (n - 1)
        plate(rrect(-w, cy - h, w, cy + h, .07), z, p * .62, m1, min(.03, p * .3)); plate(rrect(-w * .93, cy - h * .93, w * .93, cy + h * .93, .06), z - .01, p + .02, m2, .008)


def ottica(cy, z, k=1.0):
    ferro = vernice("DCE2EA", .2, .3, metal=.92, grana=.01, fine=40); scuro = vernice("2B313C", .35, .6)
    cilindro(0, cy, z, z + .1 * k, .37 * k, scuro, .02); cilindro(0, cy, z + .06 * k, z + .24 * k, .335 * k, ferro, .035); cilindro(0, cy, z + .2 * k, z + .262 * k, .265 * k, scuro, .015)
    plate(disc(0, cy, .245 * k), z + .235 * k, .06, mat("0B1838", .03, 1, to="2E6BEA"), .028); cilindro(0, cy, z + .28 * k, z + .3 * k, .15 * k, mat("1D3F9A", .05, 1, to="6FB6FF"), .009)
    plate(disc(0, cy, .115 * k), z + .29 * k, .025, mat("060B1C", .03, 1, to="16307A"), .01)
    cilindro(-.1 * k, cy + .11 * k, z + .295 * k, z + .305 * k, .034 * k, mat("BFDCFF", .6, 0), .004)


def cattura():
    """una folding a soffietto, senza treppiede: piu' grande e piu' leggibile da piccola"""
    g = lambda: vernice("D3DAE3", .3, .8, to="98A2B2"); s = lambda: vernice("5A6370", .5, .3); n = lambda: vernice("333A46", .6, .2)
    with gira(-13, 21, 0, 1.06, (.117, .0, .1)):
        plate(rrect(-.82, -.6, .82, .56, .17), -.5, .34, g(), .08); plate(rrect(-.7, -.48, .7, .45, .1), -.175, .03, n(), .01)
        plate(rrect(-.24, .5, .24, .76, .07), -.46, .24, vernice("D5DBE4", .25, .7), .05); plate(rrect(-.13, .57, .13, .69, .03), -.23, .03, mat("5C93E8", .05, 1, to="0A1633"), .01)
        with gira(-90, 0, 0, 1, (-.56, .54, -.33)): cilindro(0, 0, 0, .1, .11, ARANCIO(), .025)
        with gira(-90, 0, 0, 1, (.56, .54, -.33)): cilindro(0, 0, 0, .08, .13, ACCIAIO(), .02)
        plate(rrect(-.42, -.56, .42, -.47, .03), -.2, .56, g(), .025)                       # la ribaltina su cui scorre
        soffietto(s(), n(), -.17, .2, (.6, .41), (.42, .36), -.02); plate(rrect(-.45, -.44, .45, .4, .1), .22, .08, g(), .03); ottica(-.02, .29, 1.06)
        for x, y in ((-.36, .31), (.36, .31), (-.36, -.35), (.36, -.35)): vite(x, y, .3, .032)



def traccia():
    """un pennino grande che lascia una curva coi suoi punti"""
    m = lambda c: mat(c, .6, 0); B = lambda a, b, c, d, t: tuple(a[i] * (1 - t) ** 3 + 3 * b[i] * t * (1 - t) ** 2 + 3 * c[i] * t * t * (1 - t) + d[i] * t ** 3 for i in (0, 1))
    with gira(-16, 14, 0, .84, (-.04, -.1, .3)):
        a, b, c, d = (-.74, .30), (-.62, -.62), (.02, -.98), (.70, -.58)
        tube([(*B(a, b, c, d, i / 60), 0) for i in range(61)], .062, m("FF8A1E"), 0)
        for x, y in (a, d): plate(rrect(x - .15, y - .15, x + .15, y + .15, .05), -.13, .26, m("5DB4FF"), .045)
        with gira(-6, 10, -38, 1, (.12, .12, .34)):
            sin = [B((-.07, -.74), (-.13, -.52), (-.40, -.34), (-.30, .16), i / 24) for i in range(25)]; pts = [(.07 * math.sin(math.radians(v)), -.74 - .07 * math.cos(math.radians(v))) for v in range(75, -76, -15)] + sin + [(-x, y) for x, y in reversed(sin)]
            plate(pts, -.12, .24, m("E6EDF8"), .05); plate(disc(0, -.20, .085), .1, .05, m("14286A"), .015); plate(rrect(-.016, -.74, .016, -.2, .014), .1, .035, m("14286A"), .008)
            plate(rrect(-.34, .12, .34, .34, .07), -.2, .4, m("14286A"), .07); plate(rrect(-.29, .30, .29, .92, .13), -.18, .36, m("1F6FF0"), .12)


def opaco():
    """niente lucido: via lo strato trasparente e i riflessi, resta un materiale satinato come plastica vera"""
    for m in bpy.data.materials:
        if not m.node_tree or "Principled BSDF" not in m.node_tree.nodes: continue
        b = m.node_tree.nodes["Principled BSDF"].inputs
        b["Coat Weight"].default_value = 0; b["Roughness"].default_value = max(.72, b["Roughness"].default_value); b["Metallic"].default_value *= .25; b["Specular IOR Level"].default_value = .22
OPACHE = ("terminale", "cattura", "calcolatrice", "cometa", "traccia")


for f in (terminale, file, cometa, negozio, immagini, ritocca, note, programmi, aggiornamenti, backup, calcolatrice, impostazioni, cattura, mac, appunti, traccia):
    if ONLY and f.__name__ not in ONLY: continue
    new(); f(); f.__name__ in OPACHE and opaco(); bpy.context.scene.render.filepath = os.path.join(OUT, f.__name__ + ".png"); bpy.ops.render.render(write_still=True)
