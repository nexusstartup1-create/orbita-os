"""Oggetti 3D delle app di Orbita (File, Impostazioni, Note…): opachi, nei colori del sistema, con l'ombra vera a terra.
  blender -b -P strumenti/app3d.py -- USCITA [nome…]      poi   python3 strumenti/app3d-monta.py USCITA
Le forme si disegnano di fronte (x, y) e z è lo spessore verso chi guarda; la camera sta un po' in alto."""
import os, sys, math, glob
_q = os.path.dirname(os.path.abspath(__file__))
exec(open(os.path.join(_q, "icone3d.py")).read().split("def terminale")[0])
T = -.74                                   # il pavimento
def V(c, r=.58, u=.16): return vernice(c, r, 0, grana=.025, usura=u, fine=30)
BLU, CIELO, NOTTE, BIANCO, NEVE, ARANCIO, CARTA = (lambda c=c, r=r: V(c, r) for c, r in (("2468EE", .55), ("6DB6FF", .55), ("14286A", .55), ("F5F8FD", .6), ("D5E2F4", .6), ("FF8A1E", .55), ("E3ECFA", .75)))
VERDE, ROSSO, SCHERMO = (lambda c=c: V(c) for c in ("1FA36A", "E2434A", "0C1B4A"))


def camera(giro=-24, alto=17, scala=2.06, ombra=True):
    new(); s = bpy.context.scene; a = math.radians(alto); c = s.camera
    c.location = (0, math.sin(a) * 10 - .02, math.cos(a) * 10); c.rotation_euler = (-a, 0, 0); c.data.ortho_scale = scala
    s.cycles.samples = int(os.environ.get("CAMPIONI", 128)); s.view_settings.exposure = -.2
    for l in [o for o in s.collection.objects if o.type == "LIGHT"]: l.location.x *= .45; l.location.z *= .8; l.location.y = abs(l.location.y) * 1.5 + 1; l.rotation_euler = (-l.location).to_track_quat("-Z", "Y").to_euler(); l.data.energy *= 1.12; l.data.size *= 2
    if ombra: bpy.ops.mesh.primitive_plane_add(size=30, location=(0, T, 0), rotation=(math.radians(-90), 0, 0)); bpy.context.object.is_shadow_catcher = True


def lastra(x0, y0, x1, y1, r, z, h, m, bev=.03): return plate(rrect(x0, y0, x1, y1, min(r, (x1 - x0) / 2 - .001, (y1 - y0) / 2 - .001)), z, h, m, min(bev, h / 2 - .001))
def tondo(x, y, r, z, h, m, bev=.03): return plate(disc(x, y, r), z, h, m, min(bev, h / 2 - .001))
def sotto(o, nome, **k): m = o.modifiers.new("m", nome); [setattr(m, a, b) for a, b in k.items()]; return o
def scritta(t, x, y, z, g, m, h=.05):
    c = bpy.data.curves.new("t", "FONT"); c.body = t; c.size = g; c.extrude = h / 2; c.bevel_depth = .006; c.align_x = c.align_y = "CENTER"
    f = glob.glob(os.path.join(_q, "../config/includes.chroot/usr/share/fonts/**/SpaceGrotesk.ttf"), recursive=True)
    if f: c.font = bpy.data.fonts.load(f[0])
    c.space_character = 1.12; o = bpy.data.objects.new("t", c); bpy.context.collection.objects.link(o); o.location = (x, y, z + h / 2); c.materials.append(m); return o
def arco(cx, cy, r, a0, a1, z, sp, m, n=48): return tube([(cx + r * math.cos(math.radians(a0 + (a1 - a0) * i / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * i / n))) for i in range(n + 1)], sp, m, z)
def pianeta(x, y, z, r, m=None): return ball((x, y, z), r, m or ARANCIO())


# ── oggetti ──
def casa():
    lastra(-.5, T, .5, .16, .07, -.3, .6, BIANCO(), .05)
    plate([(-.5, .1), (.5, .1), (0, .56)], -.28, .56, BIANCO(), .01)
    for s in (-1, 1):
        o = lastra(-.47, -.075, .47, .075, .06, -.4, .8, BLU(), .05); o.rotation_euler.z = s * math.radians(-42); o.location.x = s * .33; o.location.y = .33
    lastra(.24, .3, .4, .74, .03, -.2, .18, NEVE(), .03)
    plate([(-.17, T + .02), (.17, T + .02)] + [(.17 * math.cos(math.pi * i / 20), -.28 + .17 * math.sin(math.pi * i / 20)) for i in range(21)], .27, .08, ARANCIO(), .02); ball((.09, -.42, .37), .026, NOTTE())


def _schermo(sole=False):
    lastra(-.8, -.36, .8, .68, .11, -.08, .17, BIANCO(), .045); lastra(-.71, -.27, .71, .59, .05, .075, .03, SCHERMO(), .008)
    pts = [(-.71, -.27), (.71, -.27)] + [(.71 - 1.42 * i / 30, -.12 + .26 * math.sin(math.pi * i / 30)) for i in range(31)]
    plate(pts, .1, .03, BLU(), .006); tondo(.3, .33, .11, .1, .06, ARANCIO(), .025)
    lastra(-.13, -.62, .13, -.3, .04, -.1, .1, NEVE()); lastra(-.36, T, .36, T + .09, .04, -.24, .46, NEVE(), .04)
def monitor(): _schermo()


def fogli():
    with gira(0, 0, 7, 1, (.1, .06, -.14)): lastra(-.45, -.62, .45, .6, .06, 0, .05, CIELO(), .015)
    with gira(0, 0, -4, 1, (-.05, .02, 0)):
        lastra(-.45, -.68, .45, .6, .06, 0, .06, CARTA(), .02)
        lastra(-.31, .32, .08, .42, .05, .055, .03, BLU(), .01)
        for i, w in enumerate((.3, .3, .22, .3, .05)): lastra(-.31, .12 - i * .15, w, .175 - i * .15, .025, .055, .022, NEVE(), .008)


def scarica():
    plate(rrect(-.7, T, .7, -.14, .13), -.34, .68, BIANCO(), .06); lastra(-.56, -.3, .56, -.1, .08, -.2, .4, NOTTE(), .03)
    lastra(-.7, T, .7, -.32, .12, .27, .11, BLU(), .045); lastra(-.2, -.56, .2, -.48, .035, .36, .05, BIANCO(), .015)
    plate([(-.15, .74), (.15, .74), (.15, .24), (.37, .24), (0, -.2), (-.37, .24), (-.15, .24)], -.11, .22, ARANCIO(), .045)


def foto():
    with gira(0, 0, 6, 1, (.1, .04, -.16)): lastra(-.6, -.62, .6, .58, .08, 0, .06, CIELO(), .02)
    with gira(0, 0, -5, 1, (-.04, .0, 0)):
        lastra(-.64, -.68, .64, .62, .08, 0, .08, BIANCO(), .025); lastra(-.53, -.4, .53, .51, .04, .07, .025, V("BFE0FF"), .006)
        plate([(-.53, -.4), (.53, -.4)] + [(.53 - 1.06 * i / 30, -.14 + .2 * math.sin(math.pi * (.15 + .8 * i / 30))) for i in range(31)], .09, .04, BLU(), .012)
        plate([(-.05, -.4), (.53, -.4)] + [(.53 - .58 * i / 20, -.3 + .28 * math.sin(math.pi / 2 * (1 - i / 20))) for i in range(21)], .12, .04, NOTTE(), .012); tondo(-.2, .24, .12, .09, .08, ARANCIO(), .03)


def musica(c=None):
    m = (c or BLU)()
    for x, y in ((-.36, -.5), (.4, -.36)):
        with gira(0, 0, 20, 1, (x, y, 0)): o = ball((0, 0, 0), .24, m); o.scale = (1.05, .8, .7)
    for x, y in ((-.15, -.46), (.61, -.32)): tube([(x, y), (x, .52 + (.14 if x > 0 else 0))], .055, m, 0)
    o = plate([(-.205, .3), (.665, .46), (.665, .74), (-.205, .58)], -.09, .18, ARANCIO(), .05)


def ciak():
    lastra(-.7, T + .02, .7, .22, .09, -.14, .28, NOTTE(), .045)
    for i in range(3): lastra(-.54, -.02 - i * .2, (.5, .5, .1)[i], .05 - i * .2, .03, .135, .025, V("5C7BD6") if i else BIANCO(), .008)
    tondo(.42, -.46, .13, .13, .05, ARANCIO(), .015); plate([(.38, -.53), (.38, -.39), (.49, -.46)], .17, .03, BIANCO(), .006)
    def righe(y):
        lastra(-.7, y, .7, y + .2, .05, -.14, .28, BIANCO(), .03)
        for i in range(4): x = -.62 + i * .36; plate([(x, y + .012), (x + .15, y + .012), (x + .25, y + .188), (x + .1, y + .188)], .125, .025, NOTTE(), .006)
    righe(.24)
    with gira(0, 0, 14, 1, (-.68, .46, 0)):
        lastra(0, 0, 1.4, .2, .05, -.14, .28, BIANCO(), .03)
        for i in range(4): x = .1 + i * .34; plate([(x + .1, .012), (x + .25, .012), (x + .15, .188), (x, .188)], .125, .025, NOTTE(), .006)
    tondo(-.6, .44, .06, .12, .06, ARANCIO(), .02)


def _cono(r0, r1, y0, y1, m, sp=.04, lati=64):
    bpy.ops.mesh.primitive_cone_add(vertices=lati, radius1=r0, radius2=r1, depth=y1 - y0, end_fill_type="NOTHING", location=(0, (y0 + y1) / 2, 0), rotation=(math.radians(-90), 0, 0)); o = bpy.context.object
    o.data.materials.append(m); bpy.ops.object.shade_smooth(); sotto(o, "SOLIDIFY", thickness=sp); sotto(o, "BEVEL", width=.012, segments=3); return o
def _anello(r, y, sp, m): bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=sp, major_segments=96, minor_segments=20, location=(0, y, 0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth(); return o
def _disco(r, y, h, m): bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r, depth=h, location=(0, y, 0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object; o.data.materials.append(m); sotto(o, "BEVEL", width=min(.04, h / 2.2), segments=5, limit_method="ANGLE"); bpy.ops.object.shade_smooth(); return o


def cestino(pieno=False):
    _cono(.4, .52, T + .03, .42, BLU()); _disco(.4, T + .05, .08, BLU()); _anello(.53, .43, .055, BIANCO())
    for i in range(14):
        a = math.tau * i / 14; tube([(.425 * math.sin(a), T + .12, .425 * math.cos(a)), (.525 * math.sin(a), .33, .525 * math.cos(a))], .018, V("4C8BFA"), 0)
    if pieno:
        for x, z, r, c in ((-.18, .1, .24, CARTA), (.2, -.05, .26, NEVE), (.02, .22, .2, ARANCIO)):
            bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=3, radius=r, location=(x, .45, z)); o = bpy.context.object; o.data.materials.append(c()); t = bpy.data.textures.new("n", "VORONOI"); t.noise_scale = .14; sotto(o, "DISPLACE", texture=t, strength=.13)
def cestino_pieno(): cestino(True)


def disco():
    lastra(-.62, T, .62, .5, .14, -.24, .48, BIANCO(), .06); lastra(-.5, -.3, .5, .38, .08, .225, .03, NEVE(), .01)
    tondo(0, .04, .27, .245, .04, BLU(), .015); tondo(0, .04, .1, .28, .05, BIANCO(), .02); lastra(-.44, -.56, .1, -.48, .035, .235, .02, NOTTE(), .006); ball((.44, -.52, .24), .045, ARANCIO())


def chiavetta():
    with gira(0, 0, -32, 1, (0, -.06, 0)): lastra(-.26, -.62, .26, .3, .13, -.13, .26, BLU(), .06); lastra(-.18, .26, .18, .7, .03, -.08, .16, NEVE(), .02); [lastra(x, .46, x + .1, .56, .01, .075, .012, NOTTE(), .004) for x in (-.13, .03)]; tondo(0, -.36, .09, .12, .03, ARANCIO(), .01)


def wifi():
    lastra(-.66, T, .66, -.44, .13, -.26, .52, BIANCO(), .06)
    for i in range(3): ball((-.4 + i * .17, -.59, .27), .03, ARANCIO() if i == 0 else BLU())
    lastra(.1, -.63, .48, -.55, .035, .25, .02, NEVE(), .006); m = BLU(); y = -.28
    ball((0, y + .02, 0), .1, ARANCIO()); arco(0, y, .33, 42, 138, 0, .068, m); arco(0, y, .6, 42, 138, 0, .068, CIELO()); arco(0, y, .87, 42, 138, 0, .068, m)


def cuffie():
    arco(0, -.02, .56, -6, 186, 0, .075, BIANCO()); arco(0, -.02, .52, 40, 140, 0, .1, BLU())
    for s in (-1, 1):
        for x, r, h, m in ((.57, .3, .14, BLU()), (.47, .26, .12, NOTTE()), (.66, .2, .06, ARANCIO())):
            bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=r, depth=h, location=(s * x, -.32, 0), rotation=(0, math.radians(90), 0)); o = bpy.context.object; o.data.materials.append(m); sotto(o, "BEVEL", width=.045 if h > .1 else .02, segments=6, limit_method="ANGLE"); bpy.ops.object.shade_smooth(); o.scale = (1.15, 1, 1) if h > .1 else (1, 1, 1)


def cassa():
    lastra(-.46, T, .46, .76, .17, -.3, .6, BLU(), .08); 
    for y, r in ((-.26, .33), (.44, .17)): tondo(0, y, r, .29, .05, BIANCO(), .02); tondo(0, y, r * .8, .33, .02, NOTTE(), .008); o = ball((0, y, .31), r * .42, ARANCIO() if r > .2 else NEVE()); o.scale = (1, 1, .55)


def rullo():
    with gira(0, 0, -14, .92, (-.06, .02, 0)):
        bpy.ops.mesh.primitive_cylinder_add(vertices=96, radius=.21, depth=1.12, location=(-.06, .5, 0), rotation=(0, math.radians(90), 0)); o = bpy.context.object; o.data.materials.append(ARANCIO()); sotto(o, "BEVEL", width=.05, segments=6, limit_method="ANGLE"); bpy.ops.object.shade_smooth()
        tube(bent([(.5, .5, 0), (.72, .5, 0), (.72, .12, 0), (0, .12, 0), (0, -.2, 0)], 8, .09), .042, V("B9C8DE", .4), 0)
        bpy.ops.mesh.primitive_cylinder_add(vertices=64, radius=.1, depth=.62, location=(0, -.46, 0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object; o.data.materials.append(BLU()); sotto(o, "BEVEL", width=.05, segments=6, limit_method="ANGLE"); bpy.ops.object.shade_smooth()


def luna():
    n = 90; g = [62 + (328 - 62) * i / n for i in range(n + 1)]; sp = [.02 + .19 * math.sin(math.pi * i / n) ** .8 for i in range(n + 1)]
    o = tube([(-.02 + (.62 - q) * math.cos(math.radians(a)), -.06 + (.62 - q) * math.sin(math.radians(a))) for a, q in zip(g, sp)], 1, BLU(), 0, sp); o.scale.z = .8
    for x, y, r in ((.26, .2, .17), (.5, -.2, .1)):
        plate([(x + (r if i % 2 == 0 else r * .52) * math.sin(math.tau * i / 10), y + (r if i % 2 == 0 else r * .52) * math.cos(math.tau * i / 10)) for i in range(10)], -.06, .13, ARANCIO(), .03)


def tastiera():
    with gira(-52, 0, 0, 1, (0, -.32, 0)):
        lastra(-.86, -.42, .86, .42, .12, -.1, .14, BIANCO(), .05); n = 0
        for r, (y, k) in enumerate(((.16, 7), (-.08, 7))):
            for i in range(k): x = -.76 + i * .22; lastra(x, y, x + .185, y + .19, .045, .035, .1, ARANCIO() if (r, i) == (0, 0) else BLU() if (r, i) == (1, 6) else NEVE(), .03)
        for a, b, m in ((-.76, -.36, NEVE), (-.32, .33, BLU), (.36, .745, NEVE)): lastra(a, -.32, b, -.13, .045, .035, .1, m(), .03)


def globo():
    m = BLU(); N, L = m.node_tree.nodes, m.node_tree.links; g = N.new("ShaderNodeNewGeometry"); t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = 2.1; t.inputs["Detail"].default_value = 1.2
    v = N.new("ShaderNodeMapping"); v.inputs["Location"].default_value = (3.1, .4, 1.7); L.new(g.outputs["Position"], v.inputs[0]); L.new(v.outputs[0], t.inputs["Vector"])
    c = N.new("ShaderNodeValToRGB"); c.color_ramp.elements[0].position = .515; c.color_ramp.elements[1].position = .53; c.color_ramp.elements[0].color = lin("2468EE"); c.color_ramp.elements[1].color = lin("BFE0FF")
    L.new(t.outputs[0], c.inputs[0]); L.new(c.outputs[0], N["Principled BSDF"].inputs["Base Color"]); ball((0, .06, 0), .52, m)
    with gira(0, 0, -20, 1, (0, .06, 0)): arco(0, 0, .64, 88, 272, 0, .045, BIANCO()); ball((0, .64, 0), .065, ARANCIO()); ball((0, -.64, 0), .065, ARANCIO())
    tube([(-.02, -.56), (-.02, -.68)], .05, BIANCO(), 0); _disco(.32, T + .045, .09, BIANCO())


def persona():
    ball((0, .3, 0), .32, CIELO()); o = ball((0, -.74, 0), .62, BLU()); o.scale = (1, 1, .62)
    bpy.ops.mesh.primitive_cube_add(size=4, location=(0, T - 2, 0)); t = bpy.context.object; t.hide_render = True; sotto(o, "BOOLEAN", object=t, operation="DIFFERENCE")
    tondo(.24, -.42, .085, .29, .05, ARANCIO(), .02)


def orologio():
    tondo(0, 0, .7, -.16, .32, BLU(), .08); tondo(0, 0, .57, .15, .03, BIANCO(), .01)
    for i in range(12): a = math.tau * i / 12; tondo(.47 * math.sin(a), .47 * math.cos(a), .035 if i % 3 == 0 else .02, .175, .015, NOTTE(), .005)
    tube([(0, 0), (-.2, .2)], .042, NOTTE(), .22); tube([(0, 0), (.13, .36)], .032, NOTTE(), .24); ball((0, 0, .24), .07, ARANCIO())


def chip():
    with gira(-38, 0, 0, 1, (0, -.16, 0)):
        for i in range(5):
            x = -.4 + i * .2
            for a in (0, 90): 
                for s in (-1, 1): plate(turn(rrect(x - .045, s * .74 - .13, x + .045, s * .74 + .13, .03), a), -.05, .06, V("FFB46A", .45), .015)
        lastra(-.64, -.64, .64, .64, .12, -.09, .22, NOTTE(), .05); lastra(-.4, -.4, .4, .4, .09, .12, .06, BLU(), .025)
        for r, m in ((.25, BIANCO()),): bpy.ops.mesh.primitive_torus_add(major_radius=r, minor_radius=.03, major_segments=96, location=(0, 0, .19)); o = bpy.context.object; o.data.materials.append(m); bpy.ops.object.shade_smooth()
        ball((0, 0, .19), .11, CIELO()); ball((.18, .18, .2), .055, ARANCIO())


def taccuino():
    with gira(0, 0, -5, 1, (0, .0, 0)):
        lastra(-.5, -.7, .56, .68, .08, -.13, .05, BLU(), .02); lastra(-.44, -.66, .5, .64, .05, -.08, .14, CARTA(), .01); lastra(-.5, -.7, .56, .68, .08, .06, .06, BLU(), .025)
        lastra(-.22, .14, .38, .42, .05, .115, .02, BIANCO(), .008); lastra(-.14, .3, .2, .35, .02, .13, .012, CIELO(), .004); lastra(-.14, .21, .3, .25, .02, .13, .012, NEVE(), .004); lastra(.38, -.72, .47, .7, .02, .11, .02, ARANCIO(), .008)
        for i in range(6): arco(-.5, -.5 + i * .2, .09, 0, 360, 0, .022, NEVE()).rotation_euler = (math.radians(90), 0, 0) if False else (0, 0, 0)
    with gira(0, 0, -34, 1, (.5, -.2, .3)):
        lastra(-.065, -.4, .065, .42, .02, -.065, .13, ARANCIO(), .03); lastra(-.065, .42, .065, .52, .03, -.065, .13, NEVE(), .03); plate([(-.065, -.4), (.065, -.4), (0, -.58)], -.05, .1, V("F2D3A8"), .012)


def scatola():
    lastra(-.62, T, .62, .06, .07, -.45, .9, CIELO(), .04); lastra(-.54, -.02, .54, .075, .03, -.38, .76, NOTTE(), .02)
    for s in (-1, 1):
        with gira(0, 0, s * 24, 1, (s * .6, .04, 0)): lastra(-.02 if s > 0 else -.4, -.03, .4 if s > 0 else .02, .03, .02, -.44, .88, V("8AC4FF"), .02)
    lastra(-.2, -.6, .2, -.46, .05, .44, .03, BIANCO(), .01)
    with gira(0, 0, -6, 1, (0, .3, 0)):
        lastra(-.42, -.34, .42, .4, .08, -.06, .12, BIANCO(), .04); lastra(-.42, .22, .42, .4, .08, .045, .03, BLU(), .012); [tondo(-.31 + i * .11, .31, .032, .07, .015, BIANCO(), .005) for i in range(3)]
        for i in range(4): lastra(-.21 + (i % 2) * .22, -.24 + (i // 2) * .2, -.21 + (i % 2) * .22 + .18, -.24 + (i // 2) * .2 + .16, .03, .055, .04, (ARANCIO, BLU, CIELO, NOTTE)[i](), .012)


def lente():
    with gira(0, 0, 0, 1, (-.08, .12, 0)):
        bpy.ops.mesh.primitive_torus_add(major_radius=.44, minor_radius=.085, major_segments=96, location=(0, 0, 0)); o = bpy.context.object; o.data.materials.append(BLU()); bpy.ops.object.shade_smooth(); tondo(0, 0, .42, -.02, .04, V("D6EBFF", .5), .01)
        plate([(.29 * math.cos(math.radians(d)), .29 * math.sin(math.radians(d))) for d in range(110, 171, 5)] + [(.22 * math.cos(math.radians(d)), .22 * math.sin(math.radians(d))) for d in range(170, 109, -5)], .02, .02, BIANCO(), .005)
        tube([(.36, -.36), (.68, -.68)], .1, ARANCIO(), 0)


def macchina():
    lastra(-.74, T + .08, .74, .36, .15, -.22, .44, BIANCO(), .07); lastra(-.3, .3, .3, .55, .08, -.17, .34, BIANCO(), .05); lastra(-.74, -.36, .74, .04, .02, -.225, .45, BLU(), .02)
    tondo(0, -.14, .38, .2, .1, NEVE(), .03); tondo(0, -.14, .31, .28, .12, NOTTE(), .03); tondo(0, -.14, .2, .39, .02, BLU(), .008); ball((-.07, -.06, .4), .045, BIANCO()); tondo(.52, .2, .06, .21, .03, ARANCIO(), .01); lastra(-.6, .33, -.4, .42, .03, -.1, .2, ARANCIO(), .025)


# ── cartelle: l'oggetto spunta da dentro ──
def cartella(dentro=None, k=.62, y=.3, fogli_=True):
    b = [(-.8, -.7), (.8, -.7), (.8, .32)] + [(.8 - .1 + .1 * math.cos(math.radians(a)), .32 + .1 * math.sin(math.radians(a))) for a in range(0, 91, 10)] + [(-.12, .42), (-.24, .54)] + [(-.7 + .1 * math.cos(math.radians(a)), .46 + .1 * math.sin(math.radians(a))) for a in range(90, 181, 10)]
    plate(b, -.24, .11, V("1C5BE0"), .04)
    if dentro:
        with gira(0, 0, 0, k, (0, y, -.03)): dentro()
    elif fogli_:
        lastra(-.68, -.5, .68, .4, .05, -.12, .03, NEVE(), .01); lastra(-.64, -.5, .7, .34, .05, -.08, .03, CARTA(), .01)
    with gira(11, 0, 0, 1, (0, T + .02, .06)): lastra(-.84, 0, .84, .98, .14, -.02, .12, CIELO(), .045); lastra(-.66, .12, -.34, .17, .024, .095, .012, V("BFE0FF"), .004)


def carta(segno=None, col=None):
    p = [(.3, .76), (.58, .48)]; pts = [q for q in rrect(-.58, T, .58, .76, .1) if not (q[0] > .3 and q[1] > .48)]
    i = max(range(len(pts)), key=lambda k: 0); corpo = [(.58, .48), (.3, .76)] + [q for q in rrect(-.58, T, .58, .76, .1) if not (q[0] > .4 and q[1] > .6)]
    corpo = sorted(corpo, key=lambda q: math.atan2(q[1], q[0])); plate(corpo, -.06, .12, CARTA(), .03); plate([(.3, .75), (.57, .48), (.33, .5)], .05, .035, NEVE(), .012)
    if segno: segno()


def _righe(m, y=.3, n=4, z=.055):
    for i in range(n): lastra(-.38, y - i * .17, (.38, .38, .26, .1)[i % 4], y + .065 - i * .17, .03, z, .03, m(), .01)
def _targa(t, m, g=.3): lastra(-.7, -.5, .34, -.08, .09, .03, .13, m(), .04); scritta(t, -.18, -.285, .15, g, BIANCO(), .03)
def f_testo(): carta(lambda: _righe(lambda: V("9DB2D2")))
def f_pdf(): carta(lambda: (_righe(NEVE, .34, 2), _targa("PDF", ROSSO)))
def f_scritto(): carta(lambda: (_righe(BLU, .34, 3), [None for _ in [0]], _matita()))
def _matita():
    with gira(0, 0, -38, 1, (.3, -.22, .2)): lastra(-.075, -.34, .075, .42, .02, -.07, .14, ARANCIO(), .03); lastra(-.075, .42, .075, .53, .03, -.07, .14, NEVE(), .03); plate([(-.075, -.34), (.075, -.34), (0, -.54)], -.05, .1, V("F2D3A8"), .012)
def f_tabella(): carta(lambda: [lastra(-.4 + c * .275, -.46 + r * .24, -.4 + c * .275 + .235, -.46 + r * .24 + .2, .035, .05, .06, (VERDE if r == 3 else (lambda: V("BFE8D3")) if (r, c) != (1, 1) else ARANCIO)(), .018) for r in range(4 if False else 3) for c in range(3)] + [lastra(-.4, .3, .12, .4, .03, .05, .06, VERDE(), .018)])
def f_slide(): carta(lambda: [lastra(-.36 + i * .26, -.5, -.36 + i * .26 + .19, -.5 + h, .04, .05, .1, m(), .03) for i, (h, m) in enumerate(((.34, CIELO), (.56, BLU), (.8, ARANCIO)))])
def f_audio(): carta(lambda: gruppo(musica, .5, (-.02, -.04, .16)))
def f_video(): carta(lambda: (tondo(0, -.04, .36, .04, .12, BLU(), .04), plate([(-.11, -.23), (-.11, .15), (.21, -.04)], .15, .07, BIANCO(), .025)))
def f_immagine(): carta(lambda: (lastra(-.42, -.44, .42, .3, .07, .05, .03, V("BFE0FF"), .01), plate([(-.42, -.44), (.42, -.44), (.42, -.2), (.16, .04), (-.02, -.16), (-.16, -.04), (-.42, -.28)], .07, .06, BLU(), .02), tondo(-.2, .13, .085, .07, .06, ARANCIO(), .025)))
def f_archivio(): carta(lambda: ([lastra(-.14 + (i % 2) * .14, .62 - i * .11, (i % 2) * .14, .7 - i * .11, .015, .05, .04, NOTTE(), .01) for i in range(8)], lastra(-.17, -.54, .17, -.14, .07, .05, .09, ARANCIO(), .03), lastra(-.06, -.46, .06, -.3, .04, .13, .03, BIANCO(), .01)))
def f_codice(): carta(lambda: [tube(q, .042, m(), .11) for q, m in (([(-.2, .12), (-.4, -.07), (-.2, -.26)], BLU), ([(.2, .12), (.4, -.07), (.2, -.26)], BLU), ([(.09, .18), (-.09, -.32)], ARANCIO))])
def f_programma(): carta(lambda: (lastra(-.42, -.44, .42, .3, .08, .04, .09, BLU(), .03), lastra(-.36, -.38, .36, .1, .04, .12, .02, BIANCO(), .006), [tondo(-.32 + i * .1, .2, .032, .125, .015, ARANCIO() if i == 0 else BIANCO(), .005) for i in range(3)]))
def f_disco(): carta(lambda: (tondo(0, -.06, .4, .04, .06, NEVE(), .02), tondo(0, -.06, .2, .09, .03, CIELO(), .01), tondo(0, -.06, .08, .11, .03, BIANCO(), .01)))
def f_altro(): carta()
def gruppo(f, k, at):
    with gira(0, 0, 0, k, at): f()


C = lambda f, k=.62, y=.3: (lambda: cartella(f, k, y))
def officina():
    """la cassetta degli attrezzi di chi programma: < > davanti, attrezzi che spuntano"""
    with gira(0, 0, 12, 1, (-.42, .22, -.1)):                                                            # chiave inglese
        lastra(-.085, -.6, .085, .34, .08, 0, .12, NEVE(), .04)
        plate([(.22 * math.cos(math.radians(a)), .46 + .22 * math.sin(math.radians(a))) for a in range(118, 423, 6)] + [(.085, .58), (.08, .46), (.045, .41), (-.045, .41), (-.08, .46), (-.085, .58)], -.02, .16, NEVE(), .022)
    with gira(0, 0, -9, 1, (.45, .2, -.12)):                                                             # matita
        lastra(-.09, -.6, .09, .3, .02, 0, .16, ARANCIO(), .035); plate([(-.09, .3), (.09, .3), (.025, .5), (-.025, .5)], .01, .14, V("F2D3A6"), .02); plate([(-.035, .46), (.035, .46), (0, .57)], .03, .1, NOTTE(), .012)
    with gira(0, 0, 0, 1, (.04, .12, -.2)):                                                              # riga
        lastra(-.13, -.6, .13, .6, .03, 0, .06, CIELO(), .02)
        for k in range(6): lastra(.02 if k % 2 else -.03, .46 - k * .09, .11, .48 - k * .09, .008, .05, .02, NOTTE(), .004)
    plate([(-.84, .02), (.84, .02), (.74, T), (-.74, T)], -.36, .72, BLU(), .07)
    lastra(-.88, -.06, .88, .1, .07, -.4, .8, NOTTE(), .05)
    for q, m in (([(-.2, -.2), (-.4, -.37), (-.2, -.54)], BIANCO), ([(.2, -.2), (.4, -.37), (.2, -.54)], BIANCO), ([(.07, -.18), (-.07, -.56)], ARANCIO)): tube(q, .048, m(), .39)
def razzo():
    with gira(0, 0, -28, 1, (0, .08, 0)):
        prof = [(.001, .86), (.07, .74), (.15, .58), (.22, .38), (.255, .14), (.25, -.12), (.2, -.36), (.15, -.44), (.001, -.44)]
        def giro(pr, m):
            v = [(r * math.cos(math.tau * i / 64), y, r * math.sin(math.tau * i / 64)) for r, y in pr for i in range(64)]; f = [(a * 64 + i, a * 64 + (i + 1) % 64, (a + 1) * 64 + (i + 1) % 64, (a + 1) * 64 + i) for a in range(len(pr) - 1) for i in range(64)]
            me = bpy.data.meshes.new("r"); me.from_pydata(v, [], f); me.materials.append(m); o = bpy.data.objects.new("r", me); bpy.context.collection.objects.link(o); [setattr(q, "use_smooth", True) for q in me.polygons]
            b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); return o
        giro(prof, BIANCO()); giro([(.001, .88), (.08, .75), (.16, .585), (.205, .47), (.19, .46), (.001, .46)], BLU())
        giro([(.14, -.42), (.18, -.54), (.12, -.54), (.001, -.5)], NOTTE())
        tondo(0, .16, .13, .19, .09, BLU(), .03); tondo(0, .16, .085, .26, .04, SCHERMO(), .015)
        for s in (-1, 1): plate([(s * .2, -.02), (s * .46, -.34), (s * .45, -.6), (s * .17, -.4)][::s], -.05, .1, ARANCIO(), .035)
        plate([(-.045, -.12), (.045, -.12), (.045, -.56), (-.045, -.56)], .16, .2, ARANCIO(), .03)
        for i, (r, y) in enumerate(((.13, -.62), (.1, -.76), (.06, -.88))): ball((0, y, 0), r, V("FFC24A" if i else "FF8A1E"))
def presa():
    with gira(0, 0, 35, 1, (.05, .1, 0)):
        for x in (-.17, .17): lastra(x - .055, .3, x + .055, .7, .04, -.05, .1, NEVE(), .03)
        lastra(-.4, -.16, .4, .36, .14, -.24, .48, BLU(), .07); lastra(-.28, -.4, .28, -.1, .12, -.18, .36, NOTTE(), .06); lastra(-.2, .02, .2, .16, .06, .22, .05, ARANCIO(), .02)
    P = [Vector(q) for q in ((-.17, -.24, 0), (-.42, -.58, 0), (-.5, -.69, 0), (-.1, -.69, 0))]; Q = [P[3], Vector((.25, -.69, 0)), Vector((.6, -.69, 0)), Vector((.85, -.6, -.25))]
    bz = lambda K: [tuple(K[0] * (1 - t) ** 3 + K[1] * 3 * t * (1 - t) ** 2 + K[2] * 3 * t * t * (1 - t) + K[3] * t ** 3) for t in [i / 24 for i in range(25)]]
    tube(bz(P) + bz(Q)[1:], .05, ARANCIO(), 0)
def tornio(pr, m, n=72):
    """un profilo (raggio, y) fatto girare attorno all'asse"""
    v = [(r * math.cos(math.tau * i / n), y, r * math.sin(math.tau * i / n)) for r, y in pr for i in range(n)]; f = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(len(pr) - 1) for i in range(n)]
    me = bpy.data.meshes.new("r"); me.from_pydata(v, [], f); me.materials.append(m); o = bpy.data.objects.new("r", me); bpy.context.collection.objects.link(o); [setattr(q, "use_smooth", True) for q in me.polygons]
    b = bmesh.new(); b.from_mesh(me); bmesh.ops.recalc_face_normals(b, faces=b.faces); b.to_mesh(me); b.free(); return o


# ── impostazioni rapide, notifiche e aggiornamenti ──
CAMP = [(.001, .5), (.09, .49), (.18, .44), (.25, .34), (.29, .2), (.31, .02), (.345, -.16), (.42, -.3), (.5, -.39), (.52, -.44), (.5, -.48), (.44, -.48), (.001, -.42)]
def campana(m=None, b=None, c=None):
    with gira(0, 0, -11, 1.12, (0, .02, 0)): ball((0, -.5, 0), .13, (c or ARANCIO)()); tornio(CAMP, (m or BLU)()); ball((0, .54, 0), .085, (b or BIANCO)()); bpy.ops.mesh.primitive_torus_add(major_radius=.355, minor_radius=.032, major_segments=96, location=(0, -.17, 0), rotation=(math.radians(90), 0, 0)); o = bpy.context.object; o.data.materials.append((b or BIANCO)()); bpy.ops.object.shade_smooth()
def _sc(k): return [(x * k, y * k + .02 * (1 - k)) for x, y in [(0, .74)] + [(-.6 * math.sin(math.pi / 2 * i / 8), .74 - .2 * (i / 8) ** 1.5) for i in range(1, 9)] + [(-.6, .1)] + [(-.6 * math.cos(math.pi / 2 * i / 14), .1 - .84 * math.sin(math.pi / 2 * i / 14)) for i in range(1, 15)] + [(.6 * math.cos(math.pi / 2 * i / 14), .1 - .84 * math.sin(math.pi / 2 * i / 14)) for i in range(13, -1, -1)] + [(.6 * math.sin(math.pi / 2 * i / 8), .74 - .2 * (i / 8) ** 1.5) for i in range(8, 0, -1)]]
def scudo():
    plate(_sc(1), -.14, .24, BIANCO(), .05); plate(_sc(.8), .08, .07, BLU(), .025); tube([(-.22, .02), (-.05, -.16), (.25, .2)], .06, ARANCIO(), .17)
def microfono():
    tornio([(.001, .76)] + [(.27 * math.sin(math.radians(a)), .49 + .27 * math.cos(math.radians(a))) for a in range(10, 91, 10)] + [(.27, -.02)] + [(.27 * math.cos(math.radians(a)), -.02 - .27 * math.sin(math.radians(a))) for a in range(10, 90, 10)] + [(.001, -.29)], BLU())
    for y in (.5, .38, .26): _anello(.27, y, .018, V("8DB4FF"))
    _anello(.272, .1, .035, ARANCIO()); arco(0, .02, .44, 180, 360, 0, .05, BIANCO()); tube([(0, -.42), (0, -.66)], .055, BIANCO(), 0); _disco(.3, T + .05, .1, BIANCO())
def cipolla():
    pr = [(.05, .52), (.07, .4), (.16, .3), (.34, .2), (.5, .04), (.57, -.16), (.53, -.38), (.38, -.56), (.18, -.66), (.001, -.68)]; tornio(pr, V("7DBDFF"))
    for i in range(10):
        a = math.tau * i / 10; tube([(r * 1.004 * math.sin(a), y, r * 1.004 * math.cos(a)) for r, y in pr[:-1]], .016, V("E8F3FF"), 0)
    for x, y in ((-.16, .74), (.02, .82), (.17, .7)): tube([(0, .44), (x * .5, .6), (x, y)], .045, ARANCIO() if x == .02 else V("8FD9A8"), 0)
def bluetooth():
    lastra(-.5, T, .5, .74, .46, -.16, .32, BLU(), .08); tube([(-.2, .2), (.2, -.2), (0, -.4), (0, .4), (.2, .2), (-.2, -.2)], .05, BIANCO(), .19)
def chiave():
    with gira(0, 0, 38, 1.05, (0, 0, 0)):
        bpy.ops.mesh.primitive_torus_add(major_radius=.25, minor_radius=.1, major_segments=96, location=(0, .42, 0)); o = bpy.context.object; o.data.materials.append(BLU()); bpy.ops.object.shade_smooth()
        lastra(-.075, -.72, .075, .2, .05, -.075, .15, BLU(), .04); lastra(.02, -.7, .28, -.57, .035, -.07, .14, BLU(), .03); lastra(.02, -.48, .22, -.36, .035, -.07, .14, BLU(), .03); lastra(-.12, .08, .12, .17, .03, -.12, .24, ARANCIO(), .03)
def sole():
    ball((0, 0, 0), .38, ARANCIO())
    for i in range(10): a = math.tau * i / 10; tube([(.54 * math.sin(a), .54 * math.cos(a)), (.7 * math.sin(a), .7 * math.cos(a))], .062, V("FFC24A"), 0)
def finestre():
    def f(x, y, z, c): lastra(x, y, x + 1, y + .82, .1, z, .1, BIANCO(), .035); lastra(x, y + .6, x + 1, y + .82, .1, z + .07, .06, c(), .02); [tondo(x + .12 + i * .11, y + .71, .032, z + .13, .015, BIANCO(), .005) for i in range(3)]
    f(-.74, -.16, -.24, CIELO); f(-.26, -.68, .02, BLU); lastra(-.14, -.54, .22, -.2, .05, .11, .03, NEVE(), .01); lastra(.32, -.54, .62, -.2, .05, .11, .03, ARANCIO(), .01)
def ingranaggio():
    pts = []
    for i in range(9):
        for d, r in ((-15, .53), (-9, .74), (9, .74), (15, .53)): a = math.radians(i * 40 + d); pts.append((r * math.sin(a), r * math.cos(a)))
    plate(pts[::-1], -.15, .3, BLU(), .05); tondo(0, 0, .37, .14, .06, BIANCO(), .025); tondo(0, 0, .25, .19, .03, NOTTE(), .01); ball((0, 0, .22), .12, ARANCIO())
def lucchetto():
    arco(0, .12, .3, 0, 180, 0, .075, BIANCO()); [tube([(s * .3, .12), (s * .3, -.1)], .075, BIANCO(), 0) for s in (-1, 1)]; lastra(-.52, T, .52, .1, .16, -.24, .48, BLU(), .08); tondo(0, -.26, .1, .235, .04, ARANCIO(), .015); lastra(-.04, -.5, .04, -.26, .03, .235, .04, ARANCIO(), .015)
def accensione():
    tondo(0, 0, .7, -.14, .28, BIANCO(), .08); tondo(0, 0, .56, .13, .03, ROSSO(), .012); arco(0, -.02, .29, 128, 412, .19, .058, BIANCO()); tube([(0, .06), (0, .34)], .058, BIANCO(), .19)
def bandiera():
    tube([(-.36, T), (-.36, .78)], .04, BIANCO(), 0); ball((-.36, .8, 0), .07, ARANCIO()); n = 24; o = plate([(-.32 + .98 * i / n, .72 - .06 * math.sin(i / n * 5)) for i in range(n + 1)][::-1] + [(-.32 + .98 * i / n, .12 - .06 * math.sin(i / n * 5)) for i in range(n + 1)], -.03, .06, BLU(), .015)
    arco(.16, .42, .16, 0, 360, .04, .022, BIANCO()); ball((.16, .42, .04), .06, BIANCO()); ball((.28, .53, .05), .045, ARANCIO()); _disco(.2, T + .03, .07, NEVE())
def razzo_dritto():
    tornio([(.001, .86), (.07, .74), (.15, .58), (.22, .38), (.255, .14), (.25, -.12), (.2, -.36), (.15, -.44), (.001, -.44)], BIANCO()); tornio([(.001, .88), (.08, .75), (.16, .585), (.205, .47), (.19, .46), (.001, .46)], BLU()); tornio([(.14, -.42), (.19, -.56), (.13, -.56), (.001, -.5)], NOTTE())
    tondo(0, .16, .13, .19, .09, BLU(), .03); tondo(0, .16, .085, .26, .04, SCHERMO(), .015); _anello(.252, -.14, .022, ARANCIO())
    for a in (0, 120, 240):
        with gira(0, a + 30, 0, 1, (0, 0, 0)): plate([(.2, -.02), (.46, -.34), (.45, -.66), (.17, -.4)], -.05, .1, ARANCIO(), .035)
def meta():
    globo_ = BLU(); N, L = globo_.node_tree.nodes, globo_.node_tree.links; g = N.new("ShaderNodeNewGeometry"); t = N.new("ShaderNodeTexNoise"); t.inputs["Scale"].default_value = 2.4; t.inputs["Detail"].default_value = 1.4
    c = N.new("ShaderNodeValToRGB"); c.color_ramp.elements[0].position = .5; c.color_ramp.elements[1].position = .52; c.color_ramp.elements[0].color = lin("3D86FF"); c.color_ramp.elements[1].color = lin("DCEBFF"); L.new(g.outputs["Position"], t.inputs["Vector"]); L.new(t.outputs[0], c.inputs[0]); L.new(c.outputs[0], N["Principled BSDF"].inputs["Base Color"]); ball((0, 0, 0), .46, globo_)
    with gira(18, 0, 16, 1, (0, 0, 0)): _anello(.68, 0, .03, BIANCO()); ball((.48, 0, .48), .1, ARANCIO())
def nuvola():
    for x, y, z, r in ((-.42, -.1, 0, .3), (0, .06, -.05, .42), (.42, -.08, 0, .32), (-.18, -.24, .16, .28), (.2, -.26, .16, .3)): ball((x, y, z), r, BIANCO())
def pedana():
    lastra(-.8, -.5, .8, -.3, .07, -.5, 1, BIANCO(), .05); lastra(-.8, -.45, .8, -.36, .02, .48, .03, BLU(), .01); [plate([(x, -.33), (x + .09, -.33), (x + .17, -.47), (x + .08, -.47)], .5, .02, ARANCIO(), .006) for x in (-.72 + i * .2 for i in range(7))]
    [lastra(x - .08, T, x + .08, -.46, .03, -.3, .6, NOTTE(), .03) for x in (-.55, .55)]


# ── le stesse cose in piccolo per la barra: bianche, con un punto arancione ──
SPENTO = lambda: V("8CA4DA")
def b_wifi(n):
    def f():
        y = -.5; ball((0, y + .02, 0), .15, ARANCIO()); [arco(0, y, r, 45, 135, 0, .1, (BIANCO if i < n else SPENTO)()) for i, r in enumerate((.45, .8, 1.15))]
    return f
def _no(): tube([(-.6, .56), (.6, -.6)], .085, ARANCIO(), .3)
def b_wifi_no(): y = -.5; ball((0, y + .02, 0), .15, SPENTO()); [arco(0, y, r, 45, 135, 0, .1, SPENTO()) for r in (.45, .8, 1.15)]; _no()
def _cassa(m): plate([(-.72, -.2), (-.42, -.2), (-.02, -.54), (-.02, .54), (-.42, .2), (-.72, .2)], -.17, .34, m(), .08)
def b_vol(n):
    def f(): _cassa(BIANCO); [arco(-.05, 0, r, -48, 48, 0, .085, (ARANCIO if i == 0 and n else BIANCO if i < n else SPENTO)()) for i, r in enumerate((.38, .72))]
    return f
def b_vol_no(): _cassa(SPENTO); _no()
def b_campana(): gruppo(lambda: campana(BIANCO, BIANCO, ARANCIO), 1.12, (0, .02, 0))
def b_luna():
    n = 90; g = [62 + 266 * i / n for i in range(n + 1)]; sp = [.03 + .21 * math.sin(math.pi * i / n) ** .8 for i in range(n + 1)]; tube([(.06 + (.62 - q) * math.cos(math.radians(a)), (.62 - q) * math.sin(math.radians(a))) for a, q in zip(g, sp)], 1, BIANCO(), 0, sp).scale.z = .8; ball((.36, .16, 0), .12, ARANCIO())
def b_cavo(): lastra(-.42, -.1, .42, .6, .12, -.2, .4, BIANCO(), .06); [lastra(-.27 + i * .15, .34, -.2 + i * .15, .56, .02, .19, .03, ARANCIO(), .008) for i in range(4)]; lastra(-.2, -.3, .2, -.06, .06, -.14, .28, BIANCO(), .04); tube([(0, -.3), (0, -.72)], .1, SPENTO(), 0)
def b_nuovo(): plate([(-.17, .62), (.17, .62), (.17, 0), (.44, 0), (0, -.44), (-.44, 0), (-.17, 0)][::-1], -.14, .28, BIANCO(), .06); lastra(-.52, -.74, .52, -.56, .08, -.14, .28, ARANCIO(), .05)
# ── i reparti del Negozio ──
# il controller («gioco») è in controller3d.py
def cartuccia():         # i giochi: due cartucce, quella dietro spunta di lato
    def una(corpo, fascia, disegno):
        lastra(-.52, -.66, .52, .62, .1, -.1, .2, corpo, .05); lastra(-.3, -.72, .3, -.6, .03, -.06, .12, V("FFC24A"), .015)
        for i in range(3): lastra(-.3 + i * .22, .5, -.14 + i * .22, .7, .03, -.07, .14, corpo, .025)
        lastra(-.4, -.4, .4, .4, .07, .07, .06, fascia, .02)
        if disegno: arco(0, 0, .22, 0, 360, .15, .026, BIANCO()); tondo(0, 0, .11, .12, .07, BIANCO(), .03); ball((.16, .16, .16), .062, ARANCIO())
    with gira(0, 0, -13, .92, (.2, .06, -.22)): una(CIELO(), BIANCO(), False)
    with gira(0, 0, 6, .96, (-.12, -.02, .06)): una(V("5A4BC4"), NOTTE(), True)
def fumetto():
    lastra(-.34, -.22, .76, .62, .24, -.3, .2, CIELO(), .07); plate([(.42, -.16), (.62, -.16), (.68, -.46)][::-1], -.27, .14, CIELO(), .04)
    lastra(-.78, -.44, .4, .4, .26, -.02, .24, BLU(), .08); plate([(-.56, -.38), (-.3, -.38), (-.62, -.72)][::-1], .02, .16, BLU(), .04)
    for i, c in enumerate((BIANCO, BIANCO, ARANCIO)): ball((-.45 + i * .26, -.02, .24), .085, c())
def borsa():
    arco(0, .3, .27, 0, 180, -.16, .045, NOTTE()); arco(0, .3, .27, 0, 180, .2, .045, NOTTE())
    plate([(-.6, T), (.6, T), (.52, .36), (-.52, .36)], -.28, .56, BLU(), .07); tondo(0, -.2, .25, .28, .04, BIANCO(), .015); _anello_ = arco(0, -.2, .34, 0, 360, .34, .018, BIANCO()); ball((.24, .04, .34), .07, ARANCIO())
def tavolozza():
    n = 60; pts = [((.72 + .05 * math.sin(3 * a)) * math.cos(a), (.56 + .04 * math.cos(2 * a)) * math.sin(a)) for a in (math.tau * i / n for i in range(n))]
    with gira(0, 0, 14, 1, (0, 0, 0)):
        plate(pts, -.06, .13, V("F2D3A8"), .045); tondo(.36, -.2, .13, .05, .03, NOTTE(), .01)
        for x, y, c in ((-.42, .1, BLU), (-.16, .3, ARANCIO), (.18, .3, VERDE), (-.36, -.2, CIELO), (.45, .12, ROSSO)): tondo(x, y, .11, .06, .07, c(), .03)
    with gira(0, 0, -38, 1, (.28, .06, .26)): lastra(-.04, -.5, .04, .5, .035, 0, .08, NOTTE(), .03); lastra(-.055, .44, .055, .6, .03, -.01, .1, NEVE(), .02); plate([(-.055, .6), (.055, .6), (.03, .78), (0, .84), (-.03, .78)], 0, .08, ARANCIO(), .025)


# ── le tre app dell'ufficio, grandi: stanno nella testata della pagina iniziale ──
def u_scrivi():
    with gira(0, 0, 9, 1, (.16, .02, -.3)): lastra(-.5, -.7, .5, .7, .07, 0, .05, CIELO(), .015)
    with gira(0, 0, 1, 1, (.02, .0, -.14)): lastra(-.5, -.7, .5, .7, .07, 0, .05, V("B9DAFF"), .015)
    with gira(0, 0, -7, 1, (-.14, .0, .02)):
        lastra(-.5, -.7, .5, .7, .07, 0, .07, BIANCO(), .022); lastra(-.36, .4, .12, .53, .05, .065, .04, BLU(), .014)
        for i, w in enumerate((.36, .36, .28)): lastra(-.36, .2 - i * .14, w, .255 - i * .14, .025, .065, .025, V("C6D6EC"), .008)
        lastra(-.36, -.52, .36, -.24, .06, .065, .04, V("D9E9FF"), .012); tondo(-.2, -.38, .085, .1, .04, ARANCIO(), .014); lastra(-.04, -.36, .26, -.31, .02, .1, .02, BLU(), .006); lastra(-.04, -.46, .16, -.41, .02, .1, .02, CIELO(), .006)
    with gira(0, 0, -36, 1, (.5, -.14, .36)):                                                            # la stilografica
        lastra(-.095, -.18, .095, .72, .09, -.095, .19, NOTTE(), .07); lastra(-.1, .1, .1, .16, .02, -.1, .2, ARANCIO(), .02); lastra(-.02, .26, .03, .7, .02, .09, .05, ARANCIO(), .015)
        plate([(-.075, -.18), (.075, -.18), (.06, -.34), (0, -.52), (-.06, -.34)][::-1], -.03, .07, V("FFC24A"), .02); tondo(0, -.3, .018, .035, .02, NOTTE(), .004)
def u_fogli():
    lastra(-.78, -.6, .78, .66, .14, -.12, .16, BIANCO(), .05); lastra(-.78, .4, .78, .66, .1, .02, .05, V("0E7A4B"), .02); [tondo(-.64 + i * .12, .53, .034, .07, .02, BIANCO(), .006) for i in range(3)]
    for r in range(3):
        for c in range(4): lastra(-.7 + c * .355, -.52 + r * .29, -.7 + c * .355 + .315, -.52 + r * .29 + .245, .05, .04, .05, V("DDF1E6" if (r + c) % 2 else "C6E8D5"), .016)
    for i, (h, m) in enumerate(((.3, "8FD6B2"), (.52, "2CB878"), (.44, "2CB878"), (.8, "FF8A1E"))): lastra(-.635 + i * .355, -.5, -.635 + i * .355 + .185, -.5 + h, .05, .09, .26, V(m), .045)
    tube([(-.54, -.06), (-.19, .16), (.17, .08), (.52, .44)], .028, NOTTE(), .44); [ball((x, y, .44), .058, BIANCO()) for x, y in ((-.54, -.06), (-.19, .16), (.17, .08))]; ball((.52, .44, .44), .075, NOTTE())
def u_presenta():
    for s_ in (-1, 1):
        with gira(0, 0, s_ * 17, 1, (s_ * .3, -.48, -.16)): lastra(-.045, -.34, .045, .3, .04, -.05, .1, NOTTE(), .035)
    lastra(-.05, .5, .05, .82, .04, -.12, .1, NOTTE(), .035); ball((0, .83, -.07), .075, ARANCIO())
    lastra(-.86, -.44, .86, .6, .12, -.08, .14, BIANCO(), .05); lastra(-.76, -.34, .76, .5, .07, .05, .03, SCHERMO(), .008)
    q = [(0, 0)] + [(.27 * math.cos(math.radians(a)), .27 * math.sin(math.radians(a))) for a in range(90, 361, 6)]; plate([(x - .36, y + .08) for x, y in q], .08, .1, BIANCO(), .025)
    q = [(0, 0)] + [(.29 * math.cos(math.radians(a)), .29 * math.sin(math.radians(a))) for a in range(0, 91, 6)]; plate([(x - .325, y + .115) for x, y in q], .1, .16, ARANCIO(), .03)
    for i, (h, m) in enumerate(((.24, CIELO), (.4, BLU), (.58, ARANCIO))): lastra(.1 + i * .2, -.22, .1 + i * .2 + .14, -.22 + h, .04, .08, .16, m(), .03)

def leggio():            # i PDF: un foglio aperto sul leggio, col segno arancione
    lastra(-.42, T, .42, T + .1, .05, -.3, .6, NOTTE(), .045)
    lastra(-.07, T + .08, .07, .1, .05, -.1, .14, NOTTE(), .04)
    with gira(-16, 0, 0, 1, (0, .14, .04)):
        lastra(-.74, -.5, .74, .56, .1, -.1, .1, BLU(), .045)
        lastra(-.66, -.42, -.015, .5, .05, .0, .07, BIANCO(), .025); lastra(.015, -.42, .66, .5, .05, .0, .07, BIANCO(), .025)
        lastra(-.56, .3, -.22, .39, .04, .068, .03, BLU(), .01)
        for i, w in enumerate((-.13, -.13, -.13, -.3)): lastra(-.56, .13 - i * .13, w, .18 - i * .13, .025, .068, .02, CIELO(), .007)
        lastra(.12, .02, .56, .39, .05, .068, .03, CIELO(), .01); tondo(.44, .28, .06, .095, .03, ARANCIO(), .01)
        for i, w in enumerate((.56, .4)): lastra(.12, -.13 - i * .13, w, -.08 - i * .13, .025, .068, .02, CIELO(), .007)
        lastra(-.78, -.6, .78, -.47, .055, -.06, .26, CIELO(), .05)
        plate([(.3, .62), (.44, .62), (.44, .02), (.37, .1), (.3, .02)][::-1], .1, .04, ARANCIO(), .012)


def telefono():
    lastra(-.42, T, .42, .84, .15, -.09, .18, BLU(), .05); lastra(-.35, T + .07, .35, .77, .1, .085, .025, SCHERMO(), .008)
    plate([(-.35, T + .17), (.35, T + .17)] + [(.35 - .7 * i / 30, -.2 + .16 * math.sin(math.pi * i / 30)) for i in range(31)], .105, .03, CIELO(), .008)
    lastra(-.09, .66, .09, .7, .02, .11, .02, NEVE(), .006); pianeta(.02, .24, .2, .17); arco(.02, .24, .29, 200, 520, .16, .022, BIANCO())
    lastra(.41, .2, .45, .5, .02, -.05, .09, NOTTE(), .012)


def monta():
    """la linea del tempo come un gioco di blocchi, con la testina che la attraversa"""
    lastra(-.86, T, .86, .56, .17, -.2, .36, NOTTE(), .06)
    for y, L in ((.2, ((-.74, -.14, CIELO), (-.08, .74, BLU))), (-.2, ((-.74, .3, BLU), (.36, .74, CIELO))), (-.6, ((-.74, .02, VERDE), (.08, .74, VERDE)))):
        for a, b, c in L: lastra(a, y, b, y + .28, .07, .13, .22, c(), .05)
    plate([(-.33, -.15), (-.33, .03), (-.17, -.06)], .345, .04, BIANCO(), .012)
    lastra(.17, T + .04, .235, .72, .03, .36, .07, ARANCIO(), .02); ball((.2, .76, .39), .135, ARANCIO())


NUOVI = {"monta": monta, "campana": campana, "scudo": scudo, "microfono": microfono, "cipolla": cipolla, "bluetooth": bluetooth, "chiave": chiave, "sole": sole, "finestre": finestre, "ingranaggio": ingranaggio, "lucchetto": lucchetto, "accensione": accensione, "bandiera": bandiera, "razzo-dritto": razzo_dritto, "meta": meta, "nuvola": nuvola, "pedana": pedana,
         "b-wifi-0": b_wifi(0), "b-wifi-1": b_wifi(1), "b-wifi-2": b_wifi(2), "b-wifi-3": b_wifi(3), "b-wifi-no": b_wifi_no, "b-vol-0": b_vol(0), "b-vol-1": b_vol(1), "b-vol-2": b_vol(2), "b-vol-no": b_vol_no, "b-campana": b_campana, "b-luna": b_luna, "b-cavo": b_cavo, "b-nuovo": b_nuovo}
TUTTI = {"officina": officina, "razzo": razzo, "presa": presa, "casa": casa, "monitor": monitor, "fogli": fogli, "scarica": scarica, "foto": foto, "musica": musica, "ciak": ciak, "cestino": cestino, "cestino-pieno": cestino_pieno, "disco": disco, "chiavetta": chiavetta,
         "wifi": wifi, "cuffie": cuffie, "cassa": cassa, "rullo": rullo, "luna": luna, "tastiera": tastiera, "globo": globo, "persona": persona, "orologio": orologio, "chip": chip, "taccuino": taccuino, "scatola": lambda: gruppo(scatola, .84, (0, -.12, 0)), "lente": lente, "macchina": macchina,
         "cartella": cartella, "cartella-home": C(casa, .6, .36), "cartella-desk": C(monitor, .66, .4), "cartella-doc": C(fogli, .7, .3), "cartella-down": C(scarica, .72, .34), "cartella-img": C(foto, .68, .36), "cartella-music": C(lambda: musica(BIANCO), .66, .42), "cartella-video": C(ciak, .6, .3), "cartella-pencil": C(taccuino, .66, .32),
         "f-testo": f_testo, "f-pdf": f_pdf, "f-scritto": f_scritto, "f-tabella": f_tabella, "f-slide": f_slide, "f-audio": f_audio, "f-video": f_video, "f-immagine": f_immagine, "f-archivio": f_archivio, "f-codice": f_codice, "f-programma": f_programma, "f-disco": f_disco, "f-altro": f_altro}
NUOVI.update({"telefono": telefono, "leggio": leggio, "cartuccia": cartuccia, "fumetto": fumetto, "borsa": borsa, "tavolozza": tavolozza, "u-scrivi": u_scrivi, "u-fogli": u_fogli, "u-presenta": u_presenta})
TUTTI.update(NUOVI)
for n in ONLY or TUTTI:
    barra = n.startswith("b-"); camera(ombra=not barra and n not in ("razzo-dritto", "meta", "nuvola", "u-scrivi", "u-fogli", "u-presenta"), alto=9 if barra else 17); giro = -18 if n.startswith("cartella") else -12 if barra else 0 if n in ("razzo-dritto", "nuvola", "pedana") else -22
    with gira(0, giro, 0, 1, (0, 0, 0)): TUTTI[n]()
    bpy.context.scene.render.filepath = os.path.join(OUT, n + ".png"); bpy.ops.render.render(write_still=True)
