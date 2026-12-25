"""Il pianetino di Orbita: un mondo in miniatura visto di lato, che gira dietro la schermata di blocco e la prima configurazione.
  blender -b -P strumenti/pianetino3d.py -- USCITA [giorno] [notte]      poi  python3 strumenti/pianetino-monta.py USCITA
La luce arriva da tutto intorno al bordo: così l'immagine si può ruotare e ogni cosa resta illuminata dall'alto.
Angoli in senso orario da in alto: 0 razzo · 60 cartelli · 120 tastiera · 180 antenna · 240 casa · 300 rullo."""
import os, sys, math, random
_q = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_q, "app3d.py")).read().split("if __name__")[0].split("\nTUTTI")[0])
R = 6.0; MEZZO = 8.0                       # raggio del pianeta e metà del quadro
NOTTE_ORA = False
random.seed(4)
PRATO, PINO, TRONCO, GIALLO, VETRO = (lambda c=c, r=r: V(c, r) for c, r in (("3AB98A", .7), ("1C8A78", .7), ("7A5238", .8), ("FFC24B", .55), ("14286A", .3)))
def luce(c="FFD27A", f=5.0): return mat(c, .4, 0, emit=f if NOTTE_ORA else .15)
def finestra(): return luce("FFCB6B", 3.2) if NOTTE_ORA else V("8CC4FF", .3)


class posa:
    """quello che si crea qui dentro (base a y = T, di fronte) finisce sul pianeta all'angolo dato; lat = quanto verso chi guarda"""
    def __init__(s, ang, lat=0, k=.5, giro=0, alto=0, piega=11): s.p = (ang, lat, k, giro, alto, piega)
    def __enter__(s): s.prima = set(bpy.data.objects)
    def __exit__(s, *_):
        ang, lat, k, giro, alto, piega = s.p; r = math.radians
        e = bpy.data.objects.new("posa", None); bpy.context.collection.objects.link(e)
        for o in set(bpy.data.objects) - s.prima:
            if o is not e and not o.parent: o.parent = e
        e.matrix_world = Matrix.Rotation(-r(ang), 4, "Z") @ Matrix.Rotation(r(lat), 4, "X") @ Matrix.Translation((0, R + alto, 0)) @ Matrix.Rotation(r(piega), 4, "X") @ Matrix.Rotation(r(giro), 4, "Y") @ Matrix.Scale(k, 4) @ Matrix.Translation((0, -T, 0))


def pianta(x=0, z=0, k=1.0, m=None):
    m = m or PINO(); tube([(x, T - .1, z), (x, T + .3 * k, z)], .05 * k, TRONCO(), 0)
    for i, (r, y, h) in enumerate(((.36, .16, .5), (.29, .42, .46), (.2, .68, .42))):
        bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r * k, radius2=.02, depth=h * k, location=(x, T + (y + h / 2) * k, z), rotation=(math.radians(-90), 0, 0)); o = bpy.context.object
        o.data.materials.append(m); sotto(o, "BEVEL", width=.035 * k, segments=4); bpy.ops.object.shade_smooth()
def cespuglio(x=0, z=0, k=1.0, m=None):
    m = m or PRATO()
    for dx, dy, r in ((-.2, .1, .2), (.06, .2, .27), (.3, .08, .18)): ball((x + dx * k, T + dy * k, z), r * k, m)
def alberello(x=0, z=0, k=1.0, m=None): tube([(x, T - .1, z), (x, T + .55 * k, z)], .05 * k, TRONCO(), 0); ball((x, T + .78 * k, z), .34 * k, m or PRATO()); ball((x + .2 * k, T + .6 * k, z + .1), .2 * k, m or PRATO())
def lampione(x=0, z=0):
    tube([(x, T - .1, z), (x, T + 1.15, z), (x + .1, T + 1.25, z), (x + .28, T + 1.25, z)], .03, NOTTE(), 0); ball((x + .3, T + 1.17, z), .085, luce(f=14))
def monte(k, m): bpy.ops.mesh.primitive_uv_sphere_add(radius=1, segments=96, ring_count=48, location=(0, T - .35, 0)); o = bpy.context.object; o.scale = (k, k * .8, .6); o.data.materials.append(m); bpy.ops.object.shade_smooth()
def nuvola(k=1.0):
    m = V("FFFFFF" if not NOTTE_ORA else "8FA6D8", .9)
    for x, y, r in ((-.5, 0, .22), (-.18, .12, .34), (.24, .08, .28), (.54, -.02, .19)): o = ball((x * k, T + y * k, 0), r * k, m); o.scale.z = .6
    lastra(-.68 * k, T - .2 * k, .7 * k, T + .06 * k, .13 * k, -.12 * k, .24 * k, m, .09 * k)


def razzo():
    _disco(.62, T + .04, .1, NEVE()); _anello(.62, T + .08, .03, ARANCIO())
    pts = [(.0, .92), (.1, .82), (.2, .62), (.26, .36), (.27, .1), (.24, -.14), (.17, -.32)]; c = bpy.data.curves.new("c", "CURVE"); c.dimensions = "2D"
    me = bpy.data.meshes.new("r"); n = 64; me.from_pydata([(x * math.cos(math.tau * i / n), y, x * math.sin(math.tau * i / n)) for x, y in pts for i in range(n)], [], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(len(pts) - 1) for i in range(n)])
    o = bpy.data.objects.new("r", me); bpy.context.collection.objects.link(o); me.materials.append(BIANCO()); me.materials.append(BLU())
    for p in me.polygons: p.use_smooth = True; p.material_index = 1 if p.index < 2 * n else 0
    sotto(o, "SUBSURF", levels=2, render_levels=2)
    tondo(0, .3, .12, .2, .09, BLU()); tondo(0, .3, .085, .27, .04, finestra(), .01)
    for a in (0, 120, 240):
        with gira(0, a + 60, 0, 1, (0, 0, 0)): plate([(.2, -.02), (.44, -.3), (.46, -.56), (.17, -.3)], -.03, .06, ARANCIO(), .02)
    _cono(.16, .12, -.48, -.3, NOTTE())
    for x in (-.5, .5): tube([(x, T, -.1), (x, T + .5, -.1)], .02, NOTTE(), 0); ball((x, T + .52, -.1), .045, luce("FF5A3C", 10))
def torre():
    for x, z in ((-.3, .2), (.3, .2), (0, -.3)): tube([(x, T - .05, z), (0, .7, 0)], .028, BIANCO(), 0)
    for i, y in enumerate((-.45, -.15, .13, .38)):
        k = (.7 - y) / (.7 - T); q = [(-.3 * k, y, .2 * k), (.3 * k, y, .2 * k), (0, y, -.3 * k)]; tube(q, .02, ARANCIO() if i % 2 else BIANCO(), 0, cyc=True)
    ball((0, .78, 0), .08, luce("FF7A2E", 14))
    for r in (.24, .4, .56):
        for a in (-38, 142): arco(0, .78, r, a, a + 76, 0, .032, mat("5FB0FF", .5, 0, emit=1.6 if NOTTE_ORA else .25))
def cartelli():
    tube([(0, T - .1, 0), (0, .72, 0)], .045, BIANCO(), 0); ball((0, .82, 0), .15, BLU()); _anello(.2, .82, .015, ARANCIO())
    for t, y, s, m in (("ciao", .5, 1, BLU()), ("hello", .22, -1, ARANCIO()), ("hola", -.06, 1, BIANCO())):
        x = s * .3; p = [(-.36, -.11), (.3, -.11), (.44, 0), (.3, .11), (-.36, .11)]; plate([(x + s * a, y + b) for a, b in p][::s], .05, .07, m, .02); scritta(t, x, y, .12, .17, NOTTE() if t == "hola" else BIANCO(), .02)
def tasti():
    with gira(-52, 0, 0, 1.15, (0, -.42, 0)):
        lastra(-.85, -.34, .85, .34, .08, -.08, .14, BIANCO(), .045)
        for r in range(3):
            for c in range(9 if r < 2 else 1):
                x = -.73 + c * .182; y = .19 - r * .19; w = .145 if r < 2 else 1.1; x = x if r < 2 else -.55
                lastra(x, y - .07, x + w, y + .075, .03, .05, .08, luce("FFB060", 2.5) if (r, c) in ((0, 3), (1, 6)) and NOTTE_ORA else ARANCIO() if (r, c) in ((0, 3), (1, 6)) else CIELO() if (r + c) % 4 == 1 else NEVE(), .018)
def casetta():
    casa()
    for x in (-.36, .36):
        lastra(x - .1, -.42, x + .1, -.16, .03, .285, .05, finestra(), .01)
def palazzi():
    for x, z, w, h, m in ((-.55, -.2, .4, 1.2, BLU), (-.08, 0, .44, .9, BIANCO), (.42, -.15, .4, 1.42, NOTTE)):
        lastra(x - w / 2, T - .1, x + w / 2, T + h, .05, z - .18, .36, m(), .03)
        for i in range(int(h / .2) - 1):
            for j in (-1, 0, 1):
                if random.random() < .8: lastra(x + j * .115 - .035, T + .16 + i * .2, x + j * .115 + .035, T + .27 + i * .2, .01, z + .17, .025, finestra(), .004)
def faro():
    _cono(.24, .16, T, .28, BIANCO())
    for y in (-.5, -.12): _cono(.24 - (y - T) * .078 + .008, .24 - (y + .16 - T) * .078 + .008, y, y + .16, ARANCIO())
    _disco(.22, .3, .06, NOTTE()); _disco(.13, .42, .2, luce(f=9)); _cono(.2, .01, .52, .7, BLU())
def pala():
    tube([(0, T - .1, 0), (0, .42, 0)], .04, BIANCO(), 0, radii=[1.3, .8]); ball((0, .44, .06), .07, ARANCIO())
    for a in (20, 140, 260):
        with gira(0, 0, a, 1, (0, .44, .08)): plate([(-.03, .04), (.05, .1), (.035, .62), (-.02, .66)], 0, .03, BIANCO(), .008)
def parabola():
    lastra(-.2, T, .2, T + .14, .05, -.2, .4, NEVE()); tube([(0, T, 0), (0, T + .5, 0)], .05, BIANCO(), 0)
    with gira(-50, 25, 0, 1, (0, T + .72, .02)):
        bpy.ops.mesh.primitive_uv_sphere_add(radius=.5, segments=64, ring_count=32); o = bpy.context.object; o.scale.z = .35; o.data.materials.append(BIANCO()); bpy.ops.object.shade_smooth()
        tondo(0, 0, .46, .06, .1, CIELO(), .02); tube([(0, 0, .1), (0, 0, .5)], .02, NOTTE(), 0); ball((0, 0, .5), .06, luce("FF7A2E", 8))
def vernice_():
    with gira(0, 0, -14, .95, (-.15, .05, 0)): rullo()
def bandiera():
    tube([(0, T - .1, 0), (0, .5, 0)], .03, BIANCO(), 0); ball((0, .53, 0), .05, ARANCIO()); plate([(.03, .48), (.3, .43), (.58, .47), (.58, .1), (.3, .06), (.03, .11)], -.02, .035, BLU(), .01); tondo(.3, .27, .09, .01, .03, BIANCO(), .008)


def mondo():
    new(); s = bpy.context.scene; s.world.node_tree.nodes["Background"].inputs[1].default_value = 0
    for o in [o for o in s.collection.objects if o.type == "LIGHT"]: bpy.data.objects.remove(o)
    N, L = s.world.node_tree.nodes, s.world.node_tree.links; b = N["Background"]
    for k in list(b.inputs[0].links): L.remove(k)
    b.inputs[0].default_value = lin("5F7FD0" if NOTTE_ORA else "DCE9FF"); b.inputs[1].default_value = .24 if NOTTE_ORA else .5
    for i in range(16):                                  # il cielo: un anello di luci tutto intorno
        a = math.tau * i / 16; d = bpy.data.lights.new("l", "AREA"); d.size = 5; d.energy = 260 if NOTTE_ORA else 560; d.color = (.5, .66, 1) if NOTTE_ORA else (1, .97, .92)
        o = bpy.data.objects.new("l", d); s.collection.objects.link(o); o.location = (14 * math.cos(a), 14 * math.sin(a), 6); o.rotation_euler = (-Vector(o.location)).to_track_quat("-Z", "Y").to_euler()
    c = s.camera; c.location = (0, 0, 30); c.data.ortho_scale = MEZZO * 2; c.data.clip_end = 100
    s.cycles.samples = int(os.environ.get("CAMPIONI", 96)); s.view_settings.exposure = 0
    # il pianeta: blu opaco, con chiazze più chiare e la strada
    m = V("1F62E6" if not NOTTE_ORA else "1B50C4", .75); N, L = m.node_tree.nodes, m.node_tree.links; b = N["Principled BSDF"]
    g = N.new("ShaderNodeTexCoord"); n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = .55; n.inputs["Detail"].default_value = 1.5; L.new(g.outputs["Object"], n.inputs["Vector"])
    r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = .54; r.color_ramp.elements[1].position = .56; L.new(n.outputs[0], r.inputs[0])
    x = N.new("ShaderNodeMix"); x.data_type = "RGBA"; L.new(b.inputs["Base Color"].links[0].from_socket, x.inputs["A"]); x.inputs["B"].default_value = lin("3C86F6" if not NOTTE_ORA else "2A66DC"); L.new(r.outputs[0], x.inputs["Factor"]); L.new(x.outputs["Result"], b.inputs["Base Color"])
    bpy.ops.mesh.primitive_uv_sphere_add(radius=R, segments=256, ring_count=128); o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth()
    def anello(lat, larga, su, m):
        a = math.radians(lat); w = math.radians(larga / 2); n = 256; me = bpy.data.meshes.new("a"); rr = R + su
        me.from_pydata([(rr * math.cos(t) * math.cos(v), rr * math.sin(t) * math.cos(v), rr * math.sin(v)) for v in (a - w, a, a + w) for t in (math.tau * i / n for i in range(n))], [], [(j * n + i, j * n + (i + 1) % n, (j + 1) * n + (i + 1) % n, (j + 1) * n + i) for j in range(2) for i in range(n)])
        o = bpy.data.objects.new("a", me); bpy.context.collection.objects.link(o); me.materials.append(m)
        for p in me.polygons: p.use_smooth = True
    anello(15.5, 7.4, .012, NEVE()); anello(15.5, 6.2, .024, NOTTE())
    for i in range(72):
        a = math.tau * i / 72; rr = R + .034; v = math.radians(15.5); t0, t1 = a, a + .035
        me = bpy.data.meshes.new("t"); me.from_pydata([(rr * math.cos(t) * math.cos(q), rr * math.sin(t) * math.cos(q), rr * math.sin(q)) for q in (v - .004, v + .004) for t in (t0, t1)], [], [(0, 1, 3, 2)]); o = bpy.data.objects.new("t", me); bpy.context.collection.objects.link(o); me.materials.append(BIANCO())

    for ang, f, k, g in ((0, razzo, .82, 0), (60, cartelli, .72, 0), (120, tasti, .72, -14), (180, torre, .84, 10), (240, casetta, .66, -24), (300, vernice_, .62, -20),
                         (21, parabola, .55, 0), (39, palazzi, .74, -14), (81, faro, .7, 0), (100, pala, .7, 20), (143, bandiera, .55, 10), (160, palazzi, .66, 18), (205, pala, .74, -20), (219, faro, .5, 0), (262, bandiera, .5, 0), (280, palazzi, .7, -10), (322, parabola, .5, 180), (340, pala, .66, 14)):
        with posa(ang, 3, k, g): f()
    for ang in range(5, 360, 6):                          # verde qua e là, dietro e davanti alla strada
        q = random.random(); f = pianta if q < .4 else alberello if q < .65 else cespuglio
        with posa(ang + random.uniform(-2, 2), random.uniform(-9, -4), random.uniform(.34, .56)): f()
        if random.random() < .6:
            with posa(ang + random.uniform(-2, 2), random.uniform(25, 33), random.uniform(.2, .34)): random.choice((pianta, cespuglio, cespuglio, alberello))()
    for ang in range(12, 360, 24):
        with posa(ang, 10.4, .36): lampione()
    for ang, k in ((30, 2.6), (72, 1.9), (111, 2.4), (150, 2), (195, 2.6), (232, 1.8), (270, 2.5), (312, 2.2), (351, 2.0)):
        with posa(ang, -16, .5): monte(k, V("5C97EE" if not NOTTE_ORA else "274FA8", .8))


def scatta(n):
    s = bpy.context.scene; s.render.resolution_x = s.render.resolution_y = int(os.environ.get("LATO", 2400)); s.render.filepath = os.path.join(os.path.abspath(OUT), n + ".png"); bpy.ops.render.render(write_still=True)
def lunetta():
    camera(ombra=False); m = V("FF9A2E", .7); N, L = m.node_tree.nodes, m.node_tree.links; o = ball((0, 0, 0), .8, m); me = o.data; random.seed(9)
    sotto(o, "SUBSURF", levels=2, render_levels=2); bpy.ops.object.modifier_apply(modifier="m")
    buchi = []
    for _ in range(900):
        c, r = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(.4, 1))).normalized(), random.uniform(.09, .3)
        if all(c.angle(d) > (r + q) * 1.3 for d, q in buchi): buchi.append((c, r))
    for v in me.vertices:
        d = v.co.normalized(); g = 0
        for c, r in buchi:
            t = d.angle(c) / r
            if t < 1.3: g += -.3 * r * (1 - t * t) ** 2 if t < 1 else 0; g += .05 * r * math.exp(-((t - 1.02) / .13) ** 2)
        v.co = d * (.8 + g)
def oblo():
    camera(ombra=False); bpy.context.scene.camera.location = (0, 0, 10); bpy.context.scene.camera.rotation_euler = (0, 0, 0)
    bpy.ops.mesh.primitive_torus_add(major_radius=.72, minor_radius=.16, major_segments=128, minor_segments=48); o = bpy.context.object; o.scale.z = .9; o.data.materials.append(BIANCO()); bpy.ops.object.shade_smooth()
    tondo(0, 0, .64, -.12, .1, BLU(), .02)
    for i in range(8): a = math.tau * (i + .5) / 8; ball((.72 * math.cos(a), .72 * math.sin(a), .13), .045, ARANCIO())
for n, f in (("lunetta", lunetta), ("oblo", oblo)):
    if not ONLY or n in ONLY: os.environ["LATO"], _l = "320", os.environ.get("LATO", "2400"); f(); scatta(n); os.environ["LATO"] = _l
if not ONLY or "giorno" in ONLY: mondo(); scatta("giorno")
if not ONLY or "notte" in ONLY: NOTTE_ORA = True; random.seed(4); mondo(); scatta("notte")
