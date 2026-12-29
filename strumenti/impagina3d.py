"""Gli oggetti 3D di Impagina: l'icona (una rivista aperta) e le foto dei modelli (natura morta, popcorn, gelato, architetture).
  blender -b -P strumenti/impagina3d.py -- USCITA [icona natura popcorn gelato casa scala]     poi  python3 strumenti/impagina-monta.py USCITA"""
import os
_p = os.path.dirname(os.path.abspath(__file__)); exec(open(os.path.join(_p, "app3d.py")).read().split("\nNUOVI = {")[0].replace("os.path.abspath(__file__)", "os.path.join(_p, 'app3d.py')"))
import random


def L(c, r=.5): return V(c, r, .12)
def meta_(s):
    """mezza rivista: s = -1 la pagina sinistra, 1 la destra"""
    x = lambda a, b: (min(s * a, s * b), max(s * a, s * b))
    a, b = x(.0, .84); lastra(a, -.62, b, .6, .05, -.13, .06, BLU(), .025)
    for i in range(3): a, b = x(.0, .8 - i * .012); lastra(a, -.58, b, .56, .035, -.06 + i * .035, .04, NEVE() if i < 2 else BIANCO(), .015)
def icona():
    with gira(0, 17, 0, 1, (-.01, 0, 0)):
        meta_(-1); z = .055
        lastra(-.72, -.18, -.09, .46, .05, z, .035, CIELO(), .012); plate([(-.72, -.14), (-.68, -.18), (-.13, -.18), (-.09, -.14)] + [(-.09 - .63 * i / 24, .02 + .17 * math.sin(math.pi * (.1 + .75 * i / 24))) for i in range(25)], z + .03, .05, BLU(), .014); tondo(-.27, .29, .085, z + .03, .08, ARANCIO(), .03)
        for i, w in enumerate((.6, .42)): lastra(-.72, -.32 - i * .11, -.72 + w, -.27 - i * .11, .022, z, .025, V("9DB2D2"), .008)
    with gira(0, -17, 0, 1, (.01, 0, 0)):
        meta_(1); z = .055
        lastra(.1, .33, .62, .45, .045, z, .05, NOTTE(), .018)
        for c in range(2):
            for i in range(5 if c == 0 else 2): lastra(.1 + c * .33, .17 - i * .1, .37 + c * .33 - (.09 if i == 4 else 0), .215 - i * .1, .02, z, .025, V("9DB2D2"), .008)
        lastra(.43, -.44, .7, -.03, .045, z, .07, ARANCIO(), .025)


# ── le foto dei modelli ──
def foglia(x, y, z, g, lung, m, l=.36):
    n = 24; pr = [(0, 0)] + [(lung * l * math.sin(math.pi * (i / n) ** .8) * .5, lung * i / n) for i in range(1, n)] + [(0, lung)] + [(-lung * l * math.sin(math.pi * (i / n) ** .8) * .5, lung * i / n) for i in range(n - 1, 0, -1)]
    with gira(g[0], g[1], g[2], 1, (x, y, z)): plate(pr, 0, .035, m, .014); tube([(0, .02), (0, lung * .86)], .011, L("2F7D4F"), .036)
def pomodoro(x, y, z, r, c="E23B2E"):
    bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=128, ring_count=64, location=(x, y, z)); o = bpy.context.object
    for v in o.data.vertices:
        a = math.atan2(v.co.x, v.co.y); q = v.co.z / r; k = 1 + .055 * math.cos(6 * a) * max(0, 1 - q * q) ** .5 * max(0, min(1, (q + .9) / 1.2)) ** 2; v.co.x *= k; v.co.y *= k; v.co.z *= .82; v.co.z -= .3 * r * math.exp(-((v.co.x ** 2 + v.co.y ** 2) / (r * .3) ** 2)) * (1 if q > 0 else 0)
    o.rotation_euler = (math.radians(-90 + 26), 0, math.radians(random.uniform(-10, 10))); o.data.materials.append(L(c, .3)); bpy.ops.object.shade_smooth(); q = Vector((0, 0, r * .6)); q.rotate(o.rotation_euler)
    with gira(0, 0, 0, 1, (0, 0, 0)):
        for i in range(6):
            a = math.tau * i / 6 + .3; P = [Vector((math.cos(a) * r * t * .62, math.sin(a) * r * t * .62, r * (.62 + .1 * math.sin(math.pi * t) + (.02 if t < .8 else -.02)))) for t in [k / 8 for k in range(9)]]; [p.rotate(o.rotation_euler) for p in P]; tube([(p.x + x, p.y + y, p.z + z) for p in P], r * .085, L("2C8A4B"), 0, [1, 1.05, 1, .95, .85, .7, .55, .35, .15])
        g = [Vector((0, 0, r * .58)), Vector((r * .04, 0, r * .8)), Vector((r * .14, 0, r * .95))]; [p.rotate(o.rotation_euler) for p in g]; tube([(p.x + x, p.y + y, p.z + z) for p in g], r * .075, L("2C8A4B"), 0)
def limone(x, y, z, r, g):
    n = 40; pr = [(.001, r * 1.42)] + [(r * (math.sin(math.pi * i / n) ** .82) * .92 + r * .1 * math.exp(-((i - n) / 2.4) ** 2) + r * .13 * math.exp(-(i / 2.6) ** 2), r * 1.36 * math.cos(math.pi * i / n)) for i in range(1, n)] + [(.001, -r * 1.42)]
    with gira(*g, 1, (x, y, z)): tornio(pr, V("FFC629", .42, .1), 96)
def oliva(x, y, z, r, c): bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=64, ring_count=32, location=(x, y, z)); o = bpy.context.object; o.scale = (1.25, .95, .95); o.rotation_euler.z = random.uniform(-.7, .7); o.data.materials.append(L(c, .3)); bpy.ops.object.shade_smooth()
def natura():
    random.seed(4); v = lambda: L("2F9A57", .5)
    foglia(-.5, .1, -.5, (-10, 0, 38), .8, v()); foglia(-.12, .3, -.55, (-14, 0, 6), .72, L("48B46D")); foglia(.38, .02, -.55, (-10, 0, -48), .82, v()); foglia(.3, .28, -.6, (-14, 0, -18), .74, L("48B46D"))
    pomodoro(-.42, -.12, 0, .47); limone(.42, -.2, .05, .34, (0, 0, -62)); pomodoro(.06, .2, -.42, .36, "F0603C"); oliva(-.0, -.5, .5, .125, "5C7A2E"); oliva(.26, -.53, .56, .115, "3C2A4A"); oliva(-.27, -.5, .56, .11, "5C7A2E"); oliva(.72, -.46, .42, .115, "3C2A4A")
def popcorn():
    random.seed(7)
    with gira(0, 0, -7, 1, (0, -.12, 0)):
        n = 14; a, b, y0, y1 = .43, .62, -.8, .36; seg = 8
        for f, (g, giu) in enumerate(((0, 1), (90, 1), (180, 0), (270, 1))):
            with gira(0, g, 0, 1, (0, 0, 0)):
                k = 7
                for i in range(k):
                    u, w = i / k * 2 - 1, (i + 1) / k * 2 - 1; me = bpy.data.meshes.new("f"); s = .03
                    onda = lambda t: .035 * abs(math.sin(math.pi * (t + 1) / 2 * k))
                    top = [(u + (w - u) * t / 8) for t in range(9)]; V_ = [(u * a, y0, a), (w * a, y0, a)] + [(t * b, y1 + .075 * math.sin(math.pi * j / 8), b) for j, t in reversed(list(enumerate(top)))]; me.from_pydata(V_, [], [list(range(len(V_)))]); m = L("E5342B" if i % 2 == 0 else "FFF7EA", .5); me.materials.append(m); o = bpy.data.objects.new("f", me); bpy.context.collection.objects.link(o); sotto(o, "SOLIDIFY", thickness=.035, offset=0); sotto(o, "BEVEL", width=.012, segments=3)
        def chicco(x, y, z, r):
            m = (L("FFF3D6", .6), L("FFE9B8", .6), L("FFF8E8", .6))[random.randrange(3)]
            for _ in range(6): d = Vector((random.gauss(0, 1), random.gauss(0, 1), random.gauss(0, 1))).normalized() * r * .62; ball((x + d.x, y + d.y, z + d.z), r * random.uniform(.5, .74), m)
            ball((x + r * .15, y - r * .2, z + r * .3), r * .42, L("F2A93B"))
        for i in range(62):
            while True:
                x, z = random.uniform(-.56, .56), random.uniform(-.56, .56)
                if max(abs(x), abs(z)) < .56: break
            chicco(x, .36 + .34 * math.cos(x * 1.9) * math.cos(z * 1.7) - random.uniform(0, .16), z, random.uniform(.1, .135))
    for x, y, z, r in ((-.72, .72, .2, .12), (.7, .86, .1, .11), (.36, 1.08, 0, .1), (-.3, 1.0, .3, .09), (.86, .42, .4, .1), (-.92, .28, .3, .085)): chicco(x, y - .1, z, r)
def gelato():
    with gira(0, 0, 9, 1, (0, -.1, 0)):
        h0, h1, R = -.98, .02, .36; tornio([(.001, h0), (.03, h0 + .01)] + [(.03 + (R - .03) * i / 20, h0 + .02 + (h1 - h0) * i / 20) for i in range(21)] + [(R - .03, h1 + .02), (.001, h1)], L("E8A552", .55), 96)
        for s in (-1, 1):
            for j in range(9):
                P = []
                for i in range(40): t = i / 39; y = h0 + .06 + (h1 - h0 - .06) * t; r = .03 + (R - .03) * ((y - h0) / (h1 - h0)); a = math.tau * j / 9 + s * t * 1.9; P.append((r * 1.005 * math.sin(a), y, r * 1.005 * math.cos(a)))
                tube(P, .013, L("C9803A", .6), 0)
        bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=.045, major_segments=96, location=(0, h1 + .03, 0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object; o.data.materials.append(L("D98F43", .55)); bpy.ops.object.shade_smooth()
        def pallina(x, y, z, r, c):
            bpy.ops.mesh.primitive_uv_sphere_add(radius=r, segments=160, ring_count=80, location=(x, y, z)); o = bpy.context.object; o.rotation_euler = (math.radians(90), 0, 0); o.data.materials.append(L(c, .5)); bpy.ops.object.shade_smooth()
            P = [(x + (r * .96 + .035 * math.sin(i * 1.3)) * math.cos(math.tau * i / 26), y - r * .52 + .02 * math.sin(i * 2.1), z + (r * .96 + .035 * math.sin(i * 1.3)) * math.sin(math.tau * i / 26)) for i in range(26)]; m = L(c, .5)
            for i, p in enumerate(P): ball(p, r * (.2 + .05 * math.sin(i * 1.7)), m)
        pallina(-.16, .27, .06, .34, "FF8FB3"); pallina(.2, .3, -.02, .32, "FFF1D6"); pallina(.01, .68, .02, .31, "7A3F2A")
        ball((.05, 1.03, .08), .1, L("E0243C", .22)); tube([(.05, 1.1, .08), (.08, 1.2, .06), (.16, 1.28, .02)], .013, L("4A7A35"), 0)
        random.seed(3)
        for i in range(34):
            a, b = random.uniform(-.9, 3.9), random.uniform(.15, 1.25); q = Vector((math.cos(a) * math.sin(b), math.cos(b), abs(math.sin(a)) * math.sin(b))); p = Vector((.01, .68, .02)) + q * .315; d = q.orthogonal().normalized(); d.rotate(__import__("mathutils").Quaternion(q, random.uniform(0, 6))); tube([tuple(p - d * .03), tuple(p + d * .03)], .0125, L(random.choice(("FFD23F", "36C5F0", "FF8FB3", "FFFFFF", "5BD18B"))), 0)


# ── architetture: una stanza all'aperto, muri pieni e una luce sola ──
def aria(giro, alto, scala, cx=0, cy=.0, w=1500, h=2100, luce=(-3.2, 5.5, 4.5), cielo="8FC7F5"):
    new(); s = bpy.context.scene; a, g = math.radians(alto), math.radians(giro); c = s.camera; d = Vector((math.sin(g) * math.cos(a), math.sin(a), math.cos(g) * math.cos(a))); c.location = Vector((cx, cy, 0)) + d * 20; x = Vector((0, 1, 0)).cross(d).normalized(); c.rotation_euler = Matrix((x, d.cross(x), d)).transposed().to_euler(); c.data.ortho_scale = scala; c.data.clip_end = 100
    [bpy.data.objects.remove(o) for o in list(s.collection.objects) if o.type == "LIGHT"]; l = bpy.data.lights.new("sole", "SUN"); l.energy = 3.6; l.angle = .02; l.color = (1, .93, .82); o = bpy.data.objects.new("sole", l); s.collection.objects.link(o); o.rotation_euler = Vector(luce).to_track_quat("Z", "Y").to_euler()
    s.world.node_tree.nodes["Background"].inputs[1].default_value = .55; s.render.film_transparent = False; s.render.resolution_x, s.render.resolution_y = w, h; s.cycles.samples = int(os.environ.get("CAMPIONI", 128)); s.view_settings.exposure = -.25
    m = bpy.data.materials.new("cielo"); m.use_nodes = True; n = m.node_tree.nodes; n.clear(); e = n.new("ShaderNodeEmission"); e.inputs[0].default_value = lin(cielo); m.node_tree.links.new(e.outputs[0], n.new("ShaderNodeOutputMaterial").inputs[0]); bpy.ops.mesh.primitive_plane_add(size=90, location=d * -30); q = bpy.context.object; q.rotation_euler = c.rotation_euler; q.data.materials.append(m); q.visible_shadow = q.visible_diffuse = q.visible_glossy = False
def blocco(x0, x1, y0, y1, z0, z1, m, b=.03): return lastra(x0, y0, x1, y1, .02, z0, z1 - z0, m, b)
def arcata(x, y0, z, w, h, sp, W, H, m):
    """un muro W×H con un'apertura ad arco"""
    c = bpy.data.curves.new("a", "CURVE"); c.dimensions = "2D"; c.fill_mode = "BOTH"
    for P in ([(-W / 2, 0), (W / 2, 0), (W / 2, H), (-W / 2, H)], [(-w / 2, .001), (-w / 2, h - w / 2)] + [(-w / 2 * math.cos(math.pi * i / 40), h - w / 2 + w / 2 * math.sin(math.pi * i / 40)) for i in range(1, 40)] + [(w / 2, h - w / 2), (w / 2, .001)]):
        q = c.splines.new("POLY"); q.points.add(len(P) - 1); q.use_cyclic_u = True; [setattr(a, "co", (u, v, 0, 1)) for a, (u, v) in zip(q.points, P)]
    c.extrude = sp / 2; o = bpy.data.objects.new("a", c); bpy.context.collection.objects.link(o); o.location = (x, y0, z); c.materials.append(m); return o
def cipresso(x, y, z, k=1): tornio([(.001, 2.5 * k), (.09 * k, 2.3 * k), (.24 * k, 1.7 * k), (.33 * k, 1.0 * k), (.3 * k, .5 * k), (.16 * k, .26 * k), (.001, .22 * k)], L("1F6B4A", .7)).location = (x, y, z); tube([(x, y, z), (x, y + .3 * k, z)], .05 * k, L("7A4B2E"), 0)
def casa():
    aria(-34, 24, 7.4, .1, 1.95); P = lambda c: L(c, .75)
    blocco(-12, 12, -.3, 0, -12, 12, P("F6C9A8")); arcata(-.9, 0, -1.6, 1.5, 2.7, .5, 3.6, 4.2, P("E8663C")); arcata(1.9, 0, -2.2, 1.0, 1.9, .5, 2.6, 5.6, P("F3EBDD"))
    for i in range(7): blocco(.75 + i * .3, 1.05 + i * .3 if i < 6 else 3.4, 0, .28 * (i + 1), -.9, .5, P("F3EBDD"), .02)
    blocco(-3.2, -2.0, 0, .55, -.6, .8, P("2B5FD9")); ball((-2.6, 1.0, .1), .45, L("FFC233", .4)); cipresso(-3.3, 0, -2.4, 1.35); cipresso(-.2, 0, -3.4, 1.7); ball((.0, .3, 1.3), .3, L("2B5FD9", .4)); blocco(-2.7, .9, 4.2, 4.4, -1.95, -1.2, P("F3EBDD"), .02)
def scala():
    aria(38, 28, 6.6, .3, 1.7, 2100, 1400, (3.4, 5, 3.6), "F7B787"); P = lambda c: L(c, .75)
    blocco(-14, 14, -.3, 0, -14, 14, P("2B5FD9"))
    for i in range(9): blocco(-2.6 + i * .34, -2.26 + i * .34 if i < 8 else .6, 0, .26 * (i + 1), -.7, .7, P("F3EBDD"), .02)
    blocco(.6, 2.6, 0, 2.34, -.7, .7, P("F3EBDD")); arcata(1.6, 2.34, 0, .95, 1.55, .5, 1.9, 2.1, P("E8663C")); ball((-1.4, .42, 1.6), .42, L("FFC233", .4)); cipresso(3.6, 0, -.6, 1.3); cipresso(-3.4, 0, -1.6, 1.1); arcata(-1.9, 0, -2.3, 1.2, 2.2, .5, 2.8, 3.3, P("F6C9A8")); ball((2.9, .28, 1.5), .28, L("E8663C", .4))


F = {"icona": icona, "natura": natura, "popcorn": popcorn, "gelato": gelato, "casa": casa, "scala": scala}
for n in ONLY or F:
    if n in ("casa", "scala"): F[n]()
    else:
        camera(ombra=False, alto=17 if n == "icona" else 14, scala={"icona": 2.0, "natura": 2.3, "popcorn": 2.5, "gelato": 2.7}[n]); q = bpy.context.scene.camera; q.location.y += {"natura": .1, "popcorn": .1, "gelato": .14}.get(n, 0); bpy.context.scene.render.resolution_x = bpy.context.scene.render.resolution_y = int(os.environ.get("LATO", 1024 if n == "icona" else 1500))
        with gira(0, -12 if n == "icona" else -24 if n == "popcorn" else 0, 0, 1, (0, 0, 0)): F[n]()
    bpy.context.scene.render.filepath = os.path.join(OUT, n + ".png"); bpy.ops.render.render(write_still=True)
