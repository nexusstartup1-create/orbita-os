"""Il mondo attorno al razzo degli aggiornamenti: la base di lancio e quello che si incontra per strada.
  Blender -b -P strumenti/app3d-scena.py -- USCITA [base braccio arrivo gigante satellite asteroide]      (trasparenti, con l'ombra propria)"""
import os, sys, math, random
_q = os.path.dirname(os.path.abspath(__file__)); QUALI = sys.argv[sys.argv.index("--") + 2:] or ["base", "braccio", "arrivo", "gigante", "satellite", "asteroide"]
exec(open(os.path.join(_q, "app3d.py")).read().split("for n in ONLY or TUTTI:")[0])
VERDINO = lambda: V("4FC3A1"); SABBIA = lambda: V("F2D6A8")
def nome(x, y, z=0): return (x, y, z)
def mondo(r, mare, terra, seme, scala=1.1, alto=.05, cy=0):
    """una palla con le terre in rilievo, come fatta a mano"""
    bpy.ops.mesh.primitive_uv_sphere_add(segments=256, ring_count=128, radius=r, location=(0, cy, 0)); bpy.ops.object.shade_smooth(); bpy.context.object.data.materials.append(mare); bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, radius=r * .995, location=(0, cy, 0)); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(terra)
    from mathutils import noise, Vector
    for v in o.data.vertices:
        n = v.co.normalized(); k = noise.fractal(n * r * scala + Vector((seme, 2.7, 1.3)), 1.0, 2.0, 3); q = max(0, min(1, (k - .02) / .09)); q = q * q * (3 - 2 * q); v.co = n * (r * (.985 + .0) + alto * 1.9 * q)
    return o
def base():
    """la cima di un pianeta con la rampa, la torre, le cupole e qualche albero"""
    R = 5.2; Y = T - R + .03; mondo(R, BLU(), CIELO(), 4.2, .62, .055, Y); g = lambda x: Y + math.sqrt(R * R - x * x)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.64, depth=.1, location=(0, T + .01, 0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object; o.data.materials.append(BIANCO()); sotto(o, "BEVEL", width=.03, segments=4)
    bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.50, depth=.12, location=(0, T + .09, 0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object; o.data.materials.append(NOTTE()); sotto(o, "BEVEL", width=.03, segments=4)
    bpy.ops.mesh.primitive_torus_add(major_radius=.55, minor_radius=.035, location=(0, T + .12, 0), rotation=(math.radians(90), 0, 0)); bpy.context.object.data.materials.append(ARANCIO())
    # la torre: un traliccio bianco e arancione, col braccio verso il razzo
    x, w = -.92, .13; y0, y1 = T - .02, .56; b, a = BIANCO(), ARANCIO()
    for i, sx in enumerate((-1, 1)): lastra(x + sx * w - .028, y0, x + sx * w + .028, y1, .015, -.16, .056, b, .012); lastra(x + sx * w - .028, y0, x + sx * w + .028, y1, .015, .06, .056, b, .012)
    n = 5
    for i in range(n + 1): yy = y0 + .10 + (y1 - y0 - .14) * i / n; lastra(x - w - .03, yy - .02, x + w + .03, yy + .02, .012, -.16, .28, a if i % 2 else b, .01)
    for i in range(n):
        ya, yb = (y0 + .10 + (y1 - y0 - .14) * k / n for k in (i, i + 1)); s_ = 1 if i % 2 else -1; tube([(x - s_ * w, ya), (x + s_ * w, yb)], .014, b, .09)
    lastra(x - .20, y1 - .02, x + .20, y1 + .09, .04, -.2, .36, BLU(), .03); tube([(x, y1 + .08), (x, y1 + .20)], .014, b, 0); ball((x, y1 + .21, 0), .036, a)
    def cupola(x, r, m=None, finestre=2):
        y = g(x); ball((x, y - .02, -.05), r, m or BIANCO()); lastra(x - r * 1.12, y - .06, x + r * 1.12, y + .03, .03, -.05 - r, r * 2, NEVE(), .02)
        for i in range(finestre): ball((x + (i - (finestre - 1) / 2) * r * .72, y + r * .30, r * .82 - .05), r * .15, luce)
    luce = V("FFC46B"); cupola(1.28, .23); cupola(1.72, .16, None, 1); cupola(-1.62, .19)
    lastra(1.32, g(1.4) - .02, 1.70, g(1.4) + .07, .03, -.08, .1, NEVE(), .02)
    # l'antenna
    x = 2.25; y = g(x); tube([(x, y - .03), (x, y + .26)], .03, NEVE(), -.05); bpy.ops.mesh.primitive_uv_sphere_add(segments=64, ring_count=32, radius=.21, location=(x + .02, y + .40, .0)); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.scale = (1, .42, 1); o.rotation_euler = (math.radians(38), 0, math.radians(26)); o.data.materials.append(BIANCO()); ball((x - .07, y + .56, .13), .034, ARANCIO())
    # alberi: tre palline su un tronco
    random.seed(5)
    for x in (-1.18, -2.05, -2.32, -2.75, .84, 1.98, 2.7, 3.05, -3.2):
        k = random.uniform(.75, 1.15); y = g(x); z = random.uniform(-.25, .25); tube([(x, y - .04), (x, y + .14 * k)], .02, NOTTE(), z)
        for i, (dy, r) in enumerate(((.20, .10), (.31, .078), (.40, .052))): bpy.ops.mesh.primitive_cone_add(vertices=48, radius1=r * k, radius2=.012, depth=.15 * k, location=(x, y + dy * k, z), rotation=(math.radians(-90), 0, 0)); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(VERDINO()); sotto(o, "BEVEL", width=.012, segments=3)
def braccio():
    """i due bracci che tengono il razzo: a parte, perché prima di partire rientrano nella torre"""
    for yy in (.28, -.18): lastra(-1.3, yy - .035, -.36, yy + .035, .03, -.05, .08, ARANCIO(), .02); ball((-.35, yy, -.01), .055, NOTTE())
def arrivo():
    """il pianeta nuovo: chiaro, con la piazzola d'atterraggio, i boschi arancioni e le case blu"""
    R = 5.2; Y = T - R + .03; mondo(R, V("EAF2FF"), V("A9CFFF"), 11.4, .62, .06, Y); g = lambda x: Y + math.sqrt(R * R - x * x)
    def disco(r, h, y, m, b=.025): bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r, depth=h, location=(0, y, 0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object; o.data.materials.append(m); sotto(o, "BEVEL", width=b, segments=4)
    disco(.72, .10, T + .01, BLU()); disco(.60, .05, T + .07, BIANCO()); disco(.44, .02, T + .10, ARANCIO(), .008); disco(.35, .02, T + .108, BIANCO(), .008)
    luce = V("FFC46B")
    for i in range(10): q = math.tau * (i + .5) / 10; ball((.66 * math.cos(q), T + .075, .66 * math.sin(q)), .028, luce)
    def casa_(x, r, n):
        y = g(x); ball((x, y - .02, -.05), r, BLU()); lastra(x - r * 1.12, y - .06, x + r * 1.12, y + .03, .03, -.05 - r, r * 2, BIANCO(), .02)
        for i in range(n): ball((x + (i - (n - 1) / 2) * r * .72, y + r * .30, r * .82 - .05), r * .15, luce)
    casa_(-1.42, .24, 2); casa_(-1.86, .15, 1); casa_(2.0, .20, 2)
    x = 1.66; y = g(x); tube([(x, y - .03), (x, y + .62)], .03, BIANCO(), -.1); lastra(x - .17, y + .60, x + .17, y + .70, .04, -.2, .22, BLU(), .03); ball((x, y + .79, -.1), .075, luce)
    random.seed(9); chiome = [ARANCIO, lambda: V("FFB35C"), ARANCIO]
    for i, x in enumerate((-1.08, -2.2, -2.5, -2.95, 1.38, 2.36, 2.62, 2.95, 3.2, -3.25)):
        k = random.uniform(.8, 1.2); y = g(x); z = random.uniform(-.25, .25); tube([(x, y - .04), (x, y + .2 * k)], .022, NOTTE(), z); m = chiome[i % 3]()
        for dx, dy, r in ((0, .34, .12), (-.09, .25, .085), (.09, .26, .08)): ball((x + dx * k, y + dy * k, z + (.03 if dx else 0)), r * k, m)
def gigante():
    m = [V(c) for c in ("FFB05C", "FFD9A6", "FF8A1E", "FFE9CB")]; r = .52
    for i in range(9):      # fasce di colore, impilate
        a, b = -1 + 2 * i / 9, -1 + 2 * (i + 1) / 9; n = 24; pts = [(math.sqrt(max(0, 1 - (a + (b - a) * j / n) ** 2)) * r, (a + (b - a) * j / n) * r) for j in range(n + 1)]
        me = bpy.data.meshes.new("f"); vs, fs = [], []; seg = 128
        for x, y in pts:
            for k in range(seg): q = 2 * math.pi * k / seg; vs.append((x * math.cos(q), y, x * math.sin(q)))
        for j in range(n):
            for k in range(seg): fs.append((j * seg + k, j * seg + (k + 1) % seg, (j + 1) * seg + (k + 1) % seg, (j + 1) * seg + k)[::-1])
        me.from_pydata(vs, [], fs); [setattr(p, "use_smooth", True) for p in me.polygons]; o = bpy.data.objects.new("f", me); bpy.context.collection.objects.link(o); me.materials.append(m[(i * 2 + i // 3) % 4]); o.rotation_euler = (math.radians(16), 0, math.radians(-16))
    for a, sp, c in ((.74, .035, BIANCO()), (.86, .06, NEVE()), (.985, .03, CIELO())):
        bpy.ops.mesh.primitive_torus_add(major_radius=a, minor_radius=sp, major_segments=160); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.scale = (1, 1, .28); o.data.materials.append(c); o.rotation_euler = (math.radians(-90 + 16), math.radians(16), 0)
def satellite():
    with gira(0, 0, -24, 1, (0, 0, 0)):
        lastra(-.17, -.24, .17, .24, .05, -.15, .3, BIANCO(), .04); lastra(-.13, -.02, .13, .16, .03, .14, .03, ARANCIO(), .01)
        for s_ in (-1, 1):
            tube([(s_ * .16, 0), (s_ * .3, 0)], .025, NEVE(), 0); a, b = sorted((s_ * .28, s_ * .86)); lastra(a, -.17, b, .17, .03, -.02, .045, BLU(), .012)
            for i in range(3): xx = a + (b - a) * (i + .5) / 3; lastra(xx - .078, -.14, xx + .078, .14, .015, .025, .012, CIELO(), .004)
        tube([(0, .24), (0, .42)], .018, NEVE(), 0); ball((0, .45, 0), .045, ARANCIO())
def asteroide():
    from mathutils import noise, Vector
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=7, radius=.55); o = bpy.context.object; bpy.ops.object.shade_smooth(); o.data.materials.append(V("9FB0CC")); random.seed(3); bu = [(Vector([random.gauss(0, 1) for _ in range(3)]).normalized(), random.uniform(.16, .42)) for _ in range(16)]
    for v in o.data.vertices:
        n = v.co.normalized(); h = .55 * (1 + .30 * noise.noise(n * 1.3 + Vector((3, 1, 5))) + .05 * noise.noise(n * 5))
        for c, r in bu:
            d = n.angle(c) / r
            if d < 1.35: h += r * (-.13 * (1 - d * d) if d < 1 else .035 * (1 - abs(d - 1.12) / .23) if d < 1.35 else 0)
        v.co = n * h
PIANI = ("base", "braccio", "arrivo")
for n in QUALI:
    camera(ombra=False, alto=12 if n in PIANI else 17); s = bpy.context.scene
    if n in PIANI:
        s.render.resolution_x, s.render.resolution_y = 1800, 760; s.camera.data.ortho_scale = 6.4; s.camera.location.y += -.02; s.camera.location.z += 6; s.camera.location.y += 6 * math.tan(math.radians(12))
        for l in [o for o in s.collection.objects if o.type == "LIGHT"]: l.location *= 1.6; l.data.energy *= 2.6
    globals()[n]() ; s.render.filepath = os.path.join(OUT, n + ".png"); bpy.ops.render.render(write_still=True)
