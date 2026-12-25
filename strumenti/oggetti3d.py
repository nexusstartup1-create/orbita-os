"""Oggetti 3D dei widget della scrivania: orologio a palette, calendario, pianeta del timer, foglietto, monitor, dischetto…
  blender -b -P strumenti/oggetti3d.py -- USCITA [nome…]      poi   python3 strumenti/oggetti-monta.py USCITA
Le misure sono in pixel della casella (1×1 = 132, 2×1 = 276×132, 2×2 = 276): la faccia davanti cade esattamente lì, così
la shell ci scrive sopra i dati veri. La camera è inclinata di ANG gradi e si vede lo spessore: sotto (cose appoggiate) o sopra (cose in piedi)."""
import os, sys, math, random
_a = sys.argv[sys.argv.index("--") + 1:]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icone3d.py")).read().split("def terminale")[0])
M, K, ANG = 24, 3, 20      # margine per l'ombra, pixel per pixel, inclinazione
W = H = 132


def P(x, y): return ((x - W / 2) / 100, (H / 2 - y) / 100)
def R(x, y, w, h, r): (a, b), (c, d) = P(x, y + h), P(x + w, y); return rrect(a, b, c, d, r / 100)
def C(x, y, r): return disc(*P(x, y), r / 100)
def box(x, y, w, h, r, z, t, m, bev=3): return plate(R(x, y, w, h, r), z / 100, t / 100, m, bev / 100)
def cyl(x, y, r, z, t, m, bev=1.5): return plate(C(x, y, r), z / 100, t / 100, m, bev / 100)
def rod(pts, r, m): return tube([(*P(x, y), z / 100) for x, y, z in pts], r / 100, m, 0)


def gbox(g, x, y, w, h, r, z, t, m, bev=.4): return plate(turn(R(x, y, w, h, r), g, P(x + w / 2, y + h / 2)), z / 100, t / 100, m, bev / 100)      # girata di g gradi


def scene(w, h, zf, lying=True, shadow=True, ground=0, luce=-.22):
    """zf: altezza della faccia davanti; lying: si vede il bordo sotto, altrimenti quello sopra"""
    global W, H
    W, H = w, h; new(); s = bpy.context.scene; a = math.radians(ANG if lying else -ANG); c = s.camera
    c.location = (0, -math.sin(a) * 10, math.cos(a) * 10 + zf / 100); c.rotation_euler = (a, 0, 0)
    c.data.sensor_fit = "HORIZONTAL"; c.data.ortho_scale = (w + 2 * M) / 100
    s.render.resolution_x = (w + 2 * M) * K; s.render.resolution_y = round((h + 2 * M) * K * math.cos(a)); s.cycles.samples = 96; s.view_settings.exposure = luce
    for l in [o for o in s.collection.objects if o.type == "LIGHT"]: l.location *= 1.25; l.data.energy *= 1.5
    if shadow:
        bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, ground / 100)); bpy.context.object.is_shadow_catcher = True


def tex(m, kind, a, b, scale, stretch=(1, 1, 1), lo=.35, hi=.65, bump=0.0, detail=6):
    """colore che varia da a a b seguendo una trama (venature, grana, sporco)"""
    N, L = m.node_tree.nodes, m.node_tree.links; p = N["Principled BSDF"]
    g = N.new("ShaderNodeNewGeometry"); mp = N.new("ShaderNodeMapping"); mp.inputs["Scale"].default_value = stretch; L.new(g.outputs["Position"], mp.inputs[0])
    t = N.new("ShaderNodeTexWave" if kind == "wave" else "ShaderNodeTexNoise"); t.inputs["Scale"].default_value = scale; t.inputs["Detail"].default_value = detail
    if kind == "wave": t.inputs["Distortion"].default_value = 5; t.inputs["Detail Scale"].default_value = 1.6; t.bands_direction = "Y"
    L.new(mp.outputs[0], t.inputs["Vector"]); r = N.new("ShaderNodeValToRGB"); r.color_ramp.elements[0].position = lo; r.color_ramp.elements[1].position = hi
    r.color_ramp.elements[0].color = lin(a); r.color_ramp.elements[1].color = lin(b); out = t.outputs[1 if kind == "wave" else 0]; L.new(out, r.inputs[0]); L.new(r.outputs[0], p.inputs["Base Color"])
    if bump: q = N.new("ShaderNodeBump"); q.inputs["Strength"].default_value = bump; q.inputs["Distance"].default_value = .01; L.new(out, q.inputs["Height"]); L.new(q.outputs[0], p.inputs["Normal"])
    return m


# una famiglia sola: plastica opaca (niente riflessi) nei colori di Orbita
METAL = lambda c="E6E8EC", r=.3: mat(c, r, .3, metal=.72)      # l'orologio a palette resta di metallo
BLACK = lambda r=.35: mat("17181B", r, .6)
def opaco(c, r=.62): return mat(c, r, 0)
BIANCO = lambda: opaco("F1F5FB")
NEVE = lambda: opaco("DCE6F4")
BLU = lambda: opaco("2468EE")
NOTTE = lambda: opaco("12245A")
BUIO = lambda: opaco("091433", .75)
ARANCIO = lambda: opaco("FF8A1E")
CARTA = lambda c="FCFDFF": mat(c, .85, 0)
ROSSO = lambda: opaco("D3141F", .6)      # il calendario resta rosso, bianco e nero
NERO = lambda: opaco("141416", .6)


def orologio():
    scene(276, 132, 30, False, luce=.22); g = tex(mat("4A4C52", .4, .3), "n", "3E4046", "565960", 60, lo=.3, hi=.7, bump=.05)
    for x in (34, 206): box(x, 118, 36, 16, 5, 4, 20, BLACK(), 3)
    a = box(0, 6, 276, 120, 30, 0, 30, g, 6); 
    box(12, 18, 252, 96, 20, 29.4, 1.2, mat("0C0D0F", .5, .2), .5)
    for x in (138,):
        for y in (52, 80): cyl(x, y, 4.6, 30, 3, mat("F5F1E6", .35), 1.4)


def paletta():       # 54×84, due metà separate: la shell le fa cadere
    scene(54, 84, 5, False, luce=.22); m = mat("2C2D32", .42, .35)
    box(0, 0, 54, 41.2, 7, 0, 5, m, 1.2); box(0, 42.8, 54, 41.2, 7, 0, 5, m, 1.2)
    for x in (-1, 50): box(x, 36, 5, 12, 1.5, 2, 5, METAL("9A9DA3"), 1)


def _strappo(w, h):
    """calendario a strappo: cartone nero, blocco di fogli, fascia rossa coi punti metallici e i resti dei fogli già strappati"""
    scene(w, h, 20, luce=.1); box(0, 0, w, h, 20, 0, 6, NERO(), 2.5); random.seed(w + h); n = bpy.context.scene.world.node_tree      # luce neutra: la carta è bianca, non azzurrina
    for l in list(n.links):
        if l.to_node.name == "Background": n.links.remove(l)
    n.nodes["Background"].inputs[0].default_value = (.42, .42, .42, 1)
    for o in bpy.context.scene.objects:
        if o.type == "LIGHT": o.data.color = (1, 1, 1)
    for i in range(7): box(10 + (i % 2) * .6, 24, w - 20 - (i % 3) * .5, h - 34 - .3 * i, 5, 6 + i * 2, 1.7, CARTA("BDBDC0" if i % 2 else "F2F2F3"), .4)
    box(10, 24, w - 20, h - 36, 5, 20, .8, CARTA("FFFFFF"), .2)
    for k, c in ((0, "E2E2E5"), (1, "FFFFFF")):      # brandelli
        x, giu = 11.0, [P(11, 26)]
        while x < w - 13: giu.append(P(x, 35.6 - k * 1.5 + random.uniform(-1.3, 1.9))); x += random.uniform(2.2, 6)
        plate(giu + [P(w - 11, 35), P(w - 11, 26)], (21 + k * .8) / 100, .006, CARTA(c), .001)
    box(6, 5, w - 12, 27, 7, 6, 18, ROSSO(), 3)
    for x in ((w * .2, w * .8) if w > 140 else (22, 110)): rod([(x - 8, 18, 24.4), (x + 8, 18, 24.4)], 1.4, mat("E8E8EA", .35, 0, metal=.6))



def strappo(): _strappo(132, 132)
def strappo_largo(): _strappo(276, 132)
def strappo_grande(): _strappo(276, 276)


def timer():
    """il logo di Orbita: anello bianco con la scanalatura blu notte (la shell ci fa correre la luna) e il pianeta al centro"""
    scene(132, 132, 30, False); cyl(66, 66, 64, 0, 26, BIANCO(), 6); cyl(66, 66, 57.5, 25.4, .8, NOTTE(), .2); cyl(66, 66, 45, 25.6, 1.6, BIANCO(), .6)
    for i in range(12): a = math.tau * i / 12; cyl(66 + 51.5 * math.sin(a), 66 - 51.5 * math.cos(a), 1.5 if i % 3 else 2.3, 26.1, .5, opaco("7FA6F5"), .1)
    m = tex(opaco("2468EE", .55), "n", "1B57D8", "3E86FA", 2.6, (.35, 2.2, 1), .3, .7); ball((*P(66, 66), .2), .4, m)



def luna_arancio(): scene(16, 16, 16, False, False); ball((0, 0, .08), .078, ARANCIO())


def _foglio(w, h):
    scene(w, h, 3, luce=.12); gbox(-1.6 if w == h else -2.2, 5, 7, w - 10, h - 11, 2, 0, .6, CARTA("F2C65A"), .1); n = 60; me = bpy.data.meshes.new("f"); v, f = [], []; X, Y = w - 8, h - 8
    for j in range(n + 1):
        for i in range(n + 1):
            x, y = 4 + X * i / n, 4 + Y * j / n; d = max(0, ((x - 4) - (X - 46) + (y - 4) - (Y - 46)) - 46) / 46      # angolo che si alza
            z = 1.2 + 15 * d ** 1.7 + 1.4 * (y / h) ** 2; s = 9 * d ** 2; v.append((*P(x - s, y - s), z / 100))
    for j in range(n):
        for i in range(n): a = j * (n + 1) + i; f.append((a, a + n + 1, a + n + 2, a + 1))
    me.from_pydata(v, [], f); o = bpy.data.objects.new("f", me); bpy.context.collection.objects.link(o); me.materials.append(CARTA("FFE08E"))
    for q in me.polygons: q.use_smooth = True
    o.modifiers.new("s", "SOLIDIFY").thickness = .006
    r = opaco("1F5FE6", .45); x, y = P(w / 2, 13); 
    for z, a, b in ((3, 7, 6), (8, 4, 4), (15, 4, 7.5), (19, 8, 8)): cyl(w / 2, 14, max(a, b), z, 4 if z != 8 else 8, r, 1.6)


def foglietto(): _foglio(276, 132)
def foglio(): _foglio(276, 276)


def monitor():
    scene(132, 132, 40, False); box(24, 116, 84, 14, 7, 2, 34, opaco("B9C8DE"), 4); box(4, 14, 124, 105, 22, 0, 40, BIANCO(), 7)
    box(13, 23, 106, 78, 15, 39, 1.6, opaco("C4D3E8"), .7); box(17, 27, 98, 70, 12, 40, 1.4, BUIO(), .6)
    for i in range(3): cyl(22 + i * 8, 109, 2.2, 39.6, .8, opaco("A9BBD6"), .2)
    cyl(112, 109, 3.6, 39.8, 1.6, mat("FF8A1E", .5, 0, emit=.5), .6)


def dischetto():
    scene(132, 132, 12); m = BLU(); a = R(6, 4, 120, 120, 6); k = P(126, 4)
    pts = [p for p in a if not (p[0] > k[0] - .13 and p[1] > k[1] - .13)]; q = [(k[0], k[1] - .14), (k[0] - .14, k[1])]
    pts = q[::-1] + pts[:]; pts.sort(key=lambda p: math.atan2(p[1] - .02, p[0])); plate(pts, 0, .12, m, .016)
    box(35, 4.6, 58, 36, 2, 11.4, 1.8, opaco("DCE6F4", .5), .6)
    for i in range(4): box(41 + i * 6, 10, 2, 24, .8, 13, .7, opaco("B9C8DE"), .2)
    box(72, 9.5, 13, 25, 2, 12.6, .9, NOTTE(), .2)
    box(18, 53, 96, 70, 4, 11.6, .9, CARTA(), .3); box(18, 53, 96, 9, 3, 12.2, .6, ARANCIO(), .2)
    box(11, 112, 6, 6, 1, 11.4, .9, NOTTE(), .2)


def _lucchetto(open_):
    scene(132, 132, 34, False); m = opaco("F1F5FB", .5); y = -13 if open_ else 0
    z = 18; arc = [(66 + 27 * math.cos(t), 40 + y - 27 * math.sin(t), z) for t in [math.pi * i / 24 for i in range(25)]]
    if open_: arc = [(39 + (x - 39) * math.cos(.75), q, z + (x - 39) * math.sin(.75)) for x, q, z in arc]
    rod([(arc[0][0], 58 + y if open_ else 66, arc[0][2])] + arc + [(39, 66, z)], 6.8, m)
    box(12, 55, 108, 72, 22, 0, 34, ARANCIO() if open_ else BLU(), 7)
    box(20, 63, 92, 56, 15, 33.6, 1, BUIO(), .4)


def lucchetto(): _lucchetto(False)
def lucchetto_aperto(): _lucchetto(True)


def router():
    scene(132, 132, 30, False)
    for x, a in ((26, -7), (106, 7)): rod([(x, 58, 10), (x + a, 12, 10)], 4.6, NOTTE()); cyl(x + a, 12, 5.6, 5, 11, ARANCIO(), 3); cyl(x, 58, 7, 4, 14, NOTTE(), 2)
    box(4, 50, 124, 76, 22, 0, 30, BIANCO(), 7); box(12, 58, 108, 52, 15, 29.6, 1, BUIO(), .4)
    for i, c in enumerate(("2468EE", "2468EE", "FF8A1E")): cyl(24 + i * 10, 118, 2.4, 29.6, 1.4, mat(c, .5, 0, emit=.4), .5)


def luna():
    """la luna piena, con mari e crateri, davanti a un pezzo di notte: l'ombra della fase la mette la shell"""
    scene(132, 132, 24); box(0, 0, 132, 132, 34, 0, 24, opaco("2B4597"), 6); box(9, 9, 114, 114, 26, 23.2, 1.6, opaco("4667C8"), .7); box(11.5, 11.5, 109, 109, 24, 24, 1.2, BUIO(), .3)
    for x in (12.5, 119.5):
        for y in (12.5, 119.5): cyl(x, y, 3.2, 23.4, 1.8, opaco("8FA9EC"), .7)
    for x, y, r in ((25, 30, 1.1), (108, 34, 1.3), (103, 73, .9), (27, 68, 1.2), (31, 48, .7), (112, 55, .7), (44, 20, .7), (92, 19, .9)): cyl(x, y, r, 25, .5, mat("DCE8FF", .5, 0, emit=.6), .1)
    m = tex(opaco("E8EDF6", .9), "n", "A9B6CC", "F4F7FC", 2.3, lo=.4, hi=.56, bump=.35, detail=8)
    ball((*P(66, 49), .25), .31, m); bpy.context.object.scale.z = .5; random.seed(4)
    for _ in range(26):
        a, d = random.random() * math.tau, .27 * math.sqrt(random.random()); q = random.uniform(.012, .042); x, y = P(66, 49); z = .25 + .5 * math.sqrt(.31 ** 2 - d * d)
        bpy.ops.mesh.primitive_torus_add(location=(x + d * math.cos(a), y + d * math.sin(a), z - .002), rotation=(-.9 * d / .31 * math.sin(a), .9 * d / .31 * math.cos(a), 0), major_radius=q, minor_radius=q * .2, major_segments=32, minor_segments=8); bpy.context.object.data.materials.append(m); bpy.ops.object.shade_smooth()


def _cartella(w, h):
    """cartellina con la molletta: le voci (e il conto, sulla molletta) le scrive la shell"""
    scene(w, h, 14); box(0, 4, w, h - 4, 26, 0, 9, NOTTE(), 3); box(9, 14, w - 18, h - 23, 18, 9, 1.6, CARTA("DCE6F4"), .4); box(9, 13, w - 18, h - 24, 18, 10.8, 1.4, CARTA(), .4)
    box(w / 2 - 12, -7, 24, 16, 7, 8, 9, ARANCIO(), 3); box(w / 2 - 42, 1, 84, 19, 8, 11, 7, opaco("C9D8EE"), 2.6)



def cartella(): _cartella(276, 132)
def cartellina(): _cartella(276, 276)


ALL = [orologio, paletta, strappo, strappo_largo, strappo_grande, timer, luna_arancio, foglietto, foglio, monitor, dischetto, lucchetto, lucchetto_aperto, router, luna, cartella, cartellina]
for f in ALL:
    if _a[1:] and f.__name__ not in _a[1:]: continue
    f(); s = bpy.context.scene; s.render.filepath = os.path.join(_a[0], f.__name__ + ".png"); bpy.ops.render.render(write_still=True); print("FATTO", f.__name__, flush=True)
