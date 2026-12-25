"""Le modalità come mezzi e macchine della stessa "flotta" del camion: barriera, escavatore, camper, proiettore, cabinato.
  blender -b -P strumenti/modi3d.py -- USCITA [nome]        (un nome per volta, senza nome li fa tutti) poi   python3 strumenti/modi-monta.py USCITA
Materiali, forme, luci e camera sono quelli di camion3d.py; colori di Orbita: bianco, blu, azzurro, con un tocco d'arancio."""
import os, sys, subprocess
_q = os.path.dirname(os.path.abspath(__file__)); _t = open(os.path.join(_q, "camion3d.py")).read()
exec(_t[:_t.index("# ── camion ──")].replace("__file__", "%r" % os.path.join(_q, "camion3d.py")))
_l = _t[_t.index("# ── luce, camera ──"):_t.index("\n\nCENTER = ")]
exec("\n".join(x for x in _l.split("\n") if not x.startswith("pl = ")))
S.cycles.samples = 144; S.view_settings.exposure = -0.3; CHI = WHAT if WHAT != "prova" else ""
NAVY = mat("blu notte", "14307E", 0.32, coat=0.8, bump=0.04, dirt=0.35)
BLU = mat("blu vernice", "1F6FF0", 0.32, coat=0.8, bump=0.05, bscale=0.9, dirt=0.55)
SKY = mat("azzurro", "8CC4FF", 0.34, coat=0.7, bump=0.04, dirt=0.4)
WARM = mat("finestra", "FFB03A", 0.2, emit=1.0, coat=1.0)
MOON = mat("luna", "FFC23A", 0.3, emit=0.35, coat=0.7)
SCREEN = mat("schermo", "0A1B4A", 0.12, emit=0.5, coat=1.0)
GLOW = mat("insegna", "A9D2FF", 0.3, emit=0.6, coat=0.6)
STR = stripes("righe blu", "F6F5F0", "1F6FF0", 13)
torus = lambda c, R, r, m, rot=(math.pi / 2, 0, 0): (bpy.ops.mesh.primitive_torus_add(major_radius=R, minor_radius=r, major_segments=72, minor_segments=18, location=c, rotation=rot), bpy.context.object.data.materials.append(m), bpy.ops.object.shade_smooth())


def disc(x, y0, y1, z, r, m, bev=.8, seg=56): return rod((x, y0, z), (x, y1, z), r, m, None, seg, bev)
def bolts(pts, y, r=1.3, m=None):
    for x, z in pts: ball((x, y, z), r, m or CHROME, None, 3, (1, .6, 1))


def text(t, x, y, z, size, m, depth=.6):
    import glob
    cu = bpy.data.curves.new("scritta", "FONT"); cu.body = t; cu.size = size; cu.extrude = depth; cu.bevel_depth = .12; cu.align_x = "CENTER"; cu.offset = size * .024; cu.space_character = 1.12
    ft = [f for f in sorted(glob.glob(os.path.join(_q, "../config/includes.chroot/usr/share/fonts/truetype/orbita-bundled/orbita/*.ttf"))) if "anrope" in f]
    if ft: cu.font = bpy.data.fonts.load(ft[-1])
    o = bpy.data.objects.new("scritta", cu); COL.objects.link(o); cu.materials.append(m); o.location = (x, y, z); o.rotation_euler = (math.pi / 2, 0, 0)


def planet(x, y, z, r, m=None):
    disc(x, y - 1.4, y + .6, z, r, m or BLU, .8); torus((x, y - .8, z), r * 1.62, r * .15, m or BLU, (math.pi / 2, math.radians(24), 0)); bpy.context.object.scale = (1.08, .42, 1)


def wheel(x, y, r, side=-1):
    disc(x, y - 5, y + 5, r, r, RUBBER, 2.4, 64)
    for a in range(20):       # battistrada
        t = math.tau * a / 20; o = box(-1.3, 1.3, -5.2, 5.2, r - 1.2, r + .7, RUBBER, None, .4); o.location = (x, y, r); o.rotation_euler = (0, t, 0)
    f = y + side * 5; disc(x, min(f, f + side * 1.4), max(f, f + side * 1.4), r, r * .62, RIM, .8); disc(x, min(f, f + side * 3), max(f, f + side * 3), r, r * .24, ORANGE, .8)
    bolts([(x + r * .43 * math.cos(math.tau * i / 6), r + r * .43 * math.sin(math.tau * i / 6)) for i in range(6)], f + side * 1.6, r * .07, DARK)


def silenzio():      # barriera abbassata, col divieto
    box(-52, -6, -20, 20, 0, 6, STEEL, bev=2); bolts([(-48, 3), (-10, 3)], -20.4, 1.6)
    box(-45, -13, -14, 14, 6, 58, WHITE, bev=3); box(-46, -12, -15, 15, 6, 20, BLU, bev=2.2); box(-46.5, -11.5, -15.5, 15.5, 56, 62, NAVY, bev=2)
    planet(-29, -15, 29.5, 4.4); box(-41, -17, -15, -13.8, 24, 35.5, WHITE, bev=.6)
    rod((-29, 0, 60), (-29, 0, 72), 3.4, STEEL); disc(-29, -5, 4, 87, 20, STEEL, 1.2, 80); disc(-29, -7, -4, 87, 18.6, WHITE, 1, 80); disc(-29, -8.2, -6, 87, 16.4, mat("divieto", "E23B2E", .3, coat=.8, dirt=.3), 1, 80); box(-40, -18, -10.2, -7.5, 83.6, 90.4, WHITE, bev=1.2)
    disc(-29, -27, -13, 45, 8, STEEL, 1.6); disc(-29, -30, -26, 45, 4, ORANGE, 1.2)
    box(-52, 61, -25, -18.5, 41, 49.5, STR, bev=1.8); box(-57, -45, -27, -16.5, 38.5, 52, NAVY, bev=2); box(60, 63, -25.6, -18, 40.4, 50, ORANGE, bev=1)
    for x in (4, 48): disc(x, -27.5, -18, 53.5, 4.4, DARK, 1); disc(x, -28.6, -26.5, 53.5, 3.5, AMBER, 1)
    box(47, 57, -24, -10, 0, 5, STEEL, bev=1.5); box(50, 54, -22, -18.4, 4, 38, STEEL, bev=1); box(46.5, 57.5, -26, -17.5, 36, 41, NAVY, bev=1)


def lavoro():        # escavatore
    for y in (-20, 13):
        pts = [(-38 + 10 * math.cos(t), 10 + 10 * math.sin(t)) for t in [math.pi / 2 + math.pi * i / 12 for i in range(13)]] + [(22 + 10 * math.cos(t), 10 + 10 * math.sin(t)) for t in [-math.pi / 2 + math.pi * i / 12 for i in range(13)]]
        prism(pts, y - 5.5, y + 5.5, RUBBER, bev=1)
        for x in (-36, -21, -6, 9, 21): disc(x, y - 7.2, y - 5, 10, 5.4, RIM, .8); disc(x, y - 8, y - 6, 10, 2, DARK, .5)
        for i in range(13): x = -40 + 5.2 * i; box(x, x + 2.6, y - 6.2, y + 6.2, 19.2, 21.4, DARK, bev=.5)
        box(-36, 20, y - 6.2, y + 6.2, 13.2, 15, STEEL, bev=.5)
    rod((-8, 0, 18), (-8, 0, 27), 17, DARK, bev=1)
    prism([(-46, 27), (18, 27), (18, 45), (-6, 45), (-6, 52), (-40, 52), (-47, 44)], -21, 21, BLU, bev=3); prism([(-50, 29), (-42, 28), (-42, 50), (-49, 45)], -20, 20, NAVY, bev=2.5)
    box(-38, -12, -22, -20, 32, 45, WHITE, bev=1.4); planet(-25, -21.8, 38.5, 4.2)
    for z in (33, 37, 41): box(-6, -1, -21.8, -20, z, z + 1.8, DARK, bev=.4)
    rod((-32, 8, 50), (-32, 8, 64), 2.4, CHROME); rod((-32, 8, 63), (-34.5, 8, 67), 2.4, CHROME)
    prism([(-9, 45), (17, 45), (17, 62), (12, 82), (-9, 82)], -21, 2, WHITE, bev=2.6); prism([(-10.5, 81), (14, 81), (13, 85.5), (-10.5, 85.5)], -22, 3, BLU, bev=1.6)
    prism([(-4.5, 52), (13.6, 52), (13.6, 62), (9.5, 78), (-4.5, 78)], -21.8, -20.5, GLASS, bev=.8); box(16.2, 17.8, -18, -1, 50, 62, GLASS, bev=.5); prism([(17.8, 62.5), (13.4, 79), (12.4, 79), (16.6, 62.5)], -18, -1, GLASS, bev=.3)
    ball((3, -20.6, 63), 6.6, SUIT, None, 5, (1, .45, 1)); ball((4.6, -22.6, 63), 4.9, VISOR, None, 5, (1, .45, .82))
    rod((4, -9, 85), (4, -9, 90), 3, AMBER, bev=1.4)
    boom = [(12, 36), (22, 34), (40, 68), (62, 72), (62, 80), (36, 79), (14, 46)]; prism(boom, 5, 14, YELLOW, bev=1.8); prism([(57, 82), (66, 78), (66, 40), (59, 40)], 4, 15, YELLOW, bev=1.6)
    disc(17, 3.4, 15.6, 40, 5, DARK, 1); disc(61.5, 2.6, 16.4, 76.5, 4.4, DARK, 1); disc(62.5, 3, 16, 41, 3.6, DARK, .8); rod((24, 9.5, 41), (42, 2.6, 71), 3, STEEL); rod((36, 5, 61), (46, 2.6, 75), 1.7, CHROME); rod((40, 9.5, 82), (60, 9.5, 86), 2.4, STEEL); disc(60, 4, 15, 85, 2.4, DARK, .6)
    prism([(66, 40), (69, 30), (64, 17), (52, 14), (45, 20), (51, 24), (56, 32), (58, 40)], 0, 19, STEEL, bev=1.4)
    for y in (2, 7.4, 12.8): prism([(45.5, 22), (47.5, 18), (39, 16.5)], y, y + 3.4, CHROME, bev=.4)


def riposo():        # camper con le finestre accese e la luna sul tetto
    prism([(-56, 13), (56, 13), (57, 30), (45, 36), (36, 52), (44, 58), (44, 70), (36, 75), (-52, 75), (-57, 69)], -21, 21, WHITE, bev=4)
    prism([(-57.5, 12), (57, 12), (58, 26), (-57.5, 26)], -21.8, 21.8, BLU, bev=2); prism([(-57.2, 29), (52, 29), (50, 32), (-57.2, 32)], -21.7, 21.7, SKY, bev=.8)
    prism([(33, 36.5), (43.6, 36.5), (35.5, 50), (33, 50)], -21.6, -20.5, GLASS, bev=.6); prism([(46, 36.4), (37, 51.6), (36, 50.6), (45, 35.4)], -17, 17, GLASS, bev=.3)
    for x0, x1 in ((-50, -29), (8, 27)):
        box(x0 - 1.6, x1 + 1.6, -22.4, -20, 41, 60.6, NAVY, bev=1.6); box(x0, x1, -23, -21, 42.6, 59, WARM, bev=1); box((x0 + x1) / 2 - .7, (x0 + x1) / 2 + .7, -23.6, -21, 42.6, 59, WHITE, bev=.3)
        for s, e in ((x0, x0 + 4.6), (x1 - 4.6, x1)): prism([(s, 59), (e, 59), (e - (1.6 if s == x0 else 0), 46), (s + (0 if s == x0 else 1.6), 46)], -23.8, -22.6, ORANGE, bev=.4)
    box(-22, -4, -22.4, -20, 17, 63, SKY, bev=1.6); box(-19, -7, -23, -21, 45, 59, WARM, bev=1); box(-8.6, -6, -24, -22, 36, 38.4, CHROME, bev=.6); box(-23, -3, -29, -20, 9, 12, STEEL, bev=1)
    for i in range(9): x = -27 + 3.6 * i; prism([(x, 68), (x + 3.6, 68), (x + 3.6, 70.4), (x, 70.4)], -37, -20, WHITE if i % 2 else ORANGE, bev=.3)
    rod((-26, -36, 68.4), (4, -36, 68.4), 1.3, CHROME)
    for x in (-36, 34): disc(x, -22.4, -10, 13, 13.4, BLACK, .4); wheel(x, -19, 11); wheel(x, 17, 11)
    box(55, 59.5, -20, 20, 10, 16, STEEL, bev=1.6); 
    for y in (-14, 14): rod((56, y, 22), (58.6, y, 22), 4, CHROME, bev=.8); rod((58, y, 22), (59.4, y, 22), 3, LIGHT, bev=.6)
    box(-48, -34, -10, 10, 74, 79, NAVY, bev=1.6); rod((20, 0, 74), (20, 0, 82), 1.5, CHROME); R1 = 11; pts = [(R1 * math.cos(math.radians(a)), R1 * math.sin(math.radians(a))) for a in range(48, 313, 8)]; c = (6.8, 0); q = math.dist(c, pts[0]); a0, a1 = math.atan2(pts[-1][1], pts[-1][0] - c[0]) % math.tau, math.atan2(pts[0][1], pts[0][0] - c[0]) % math.tau
    pts += [(c[0] + q * math.cos(a0 + (a1 - a0) * i / 24), q * math.sin(a0 + (a1 - a0) * i / 24)) for i in range(1, 24)]; prism([(22 + x, 92 + z) for x, z in pts], -3.2, 3.2, MOON, bev=1.2)


def cinema():        # proiettore a due bobine
    box(-42, 34, -20, 20, 0, 7, NAVY, bev=2.4); box(-30, 14, -12, 12, 6, 20, STEEL, bev=2)
    box(-36, 20, -17, 17, 18, 58, BLU, bev=4); box(-32, -2, -18.4, -16, 23, 53, WHITE, bev=2); planet(-17, -18.4, 41, 6.4); text("ORBITA", -17, -18.6, 26.5, 7.4, DARK, .4); bolts([(-29.4, 50.4), (-4.6, 50.4), (-29.4, 25.6), (-4.6, 25.6)], -18.6, 1)
    for i in range(5): box(3 + 3 * i, 4.6 + 3 * i, -17.9, -16, 24, 38, DARK, bev=.3)
    disc(10, -21, -16, 47.5, 5, ORANGE, 1.4); box(9.2, 10.8, -22, -20.6, 47.5, 52, WHITE, bev=.3)
    rod((19, 0, 42), (28, 0, 42), 12.6, STEEL, bev=1.6, seg=64); rod((27, 0, 42), (40, 0, 42), 10.4, NAVY, bev=1.4, seg=64); rod((39, 0, 42), (46, 0, 42), 12.2, CHROME, bev=1.4, seg=64); rod((45.4, 0, 42), (46.8, 0, 42), 9.8, WARM, bev=.4, seg=64)
    for x in (30.5, 33.5, 36.5): rod((x - .7, 0, 42), (x + .7, 0, 42), 11.2, DARK, seg=64)
    for x, z, r in ((-25, 82, 23), (24, 80, 19)):
        rod((x * .55, 0, 55), (x, 0, z), 3.6, STEEL)
        for y0, y1 in ((-8, -5.4), (4, 6.6)):
            o = disc(x, y0, y1, z, r, WHITE, 0, 96)
            for i in range(5): t = math.tau * i / 5 + .3; h = rod((x + r * .57 * math.cos(t), y0 - 3, z + r * .57 * math.sin(t)), (x + r * .57 * math.cos(t), y1 + 3, z + r * .57 * math.sin(t)), r * .22, None, None, 40); h.hide_render = True; b = o.modifiers.new("f", "BOOLEAN"); b.solver = "EXACT"; b.object = h
            b = o.modifiers.new("s", "BEVEL"); b.width = .7; b.segments = 3; b.limit_method = "ANGLE"; b.angle_limit = math.radians(40)
        disc(x, -5.6, 4.2, z, r * .86, DARK, .3, 80); disc(x, -11, -7, z, r * .2, ORANGE, 1.2)
    prism([(3.4, 72), (5, 72), (4, 57), (2, 57)], -4.4, 3, DARK, bev=.2)
    for x in (-37, 29): disc(x, -21, -18, 3.5, 2.4, CHROME, .6)


def gioco():         # cabinato da sala giochi (la faccia davanti guarda verso -Y)
    prof = [(-24, 0), (21, 0), (21, 37), (31, 43), (30, 49), (14, 54), (6, 85), (21, 91), (20, 107), (14, 111), (-24, 111)]
    def side(p, x0, x1, m, bev): o = prism(p, x0, x1, m, bev=bev); o.rotation_euler = (0, 0, -math.pi / 2); return o
    for x0, x1 in ((-31, -26), (26, 31)): side(prof, x0, x1, BLU, 1.6)
    cx = sum(p[0] for p in prof) / len(prof); side([(-22, 1), (18.4, 1), (18.4, 38), (28, 43.6), (27.4, 47.4), (11.6, 52.4), (3.4, 85), (3.4, 88), (-22, 108)], -26.4, 26.4, NAVY, .6)
    side([(3, 88), (18.4, 92.4), (17.6, 106), (13, 109), (-20, 109)], -26.4, 26.4, GLOW, .8); text("ORBITA", 0, -18.4, 95, 11.6, BLU, .5)
    n = Vector((0, -math.cos(math.radians(14.3)), math.sin(math.radians(14.3)))); u = Vector((0, math.sin(math.radians(14.3)), math.cos(math.radians(14.3)))); O = Vector((0, -7.6, 69))
    def onscreen(x, v, w, h, d0, d1, m, bev=.3): o = box(x - w / 2, x + w / 2, -d1, -d0, v - h / 2, v + h / 2, m, None, bev); o.location = O; o.rotation_euler = (-math.radians(14.3), 0, 0); return o
    onscreen(0, 0, 49, 30.5, -1, 2.2, DARK, 1); onscreen(0, 0, 43, 25.6, 1, 3, SCREEN, .8)
    px = lambda x, v, m: onscreen(x * 2.3, v * 2.3, 2.15, 2.15, 2.8, 3.8, m, .15); Y, WH, OR, AZ = (mat("px", c, .4, emit=e) for c, e in (("FFD54A", 1.2), ("FFFFFF", 1.1), ("FF8A1E", 1.3), ("4DB4FF", 1.2)))
    for r, row in enumerate(("..#..", ".###.", "##.##", "#####")):         # navicella
        for i, ch in enumerate(row):
            if ch == "#": px(i - 2, -r - 1 + .4, WH)
    px(0, 1.6, Y); px(0, 3, Y)
    for x in (-6, -2, 3, 7):
        for a, b in ((0, 0), (1, 0), (0, 1), (1, 1)): px(x + a - .5, 3.4 + b, OR if x in (-6, 3) else AZ)
    for x, v in ((-8, -2), (8, -3), (-7, 1), (6, 0)): px(x, v, AZ)
    # comandi, gettoniera
    s = math.radians(17); pc = lambda x, d: (x, -29 + d, 46.2 + d * .31)
    a = Vector(pc(-13, 6)); rod(a, a + Vector((0, -1.5, 11)), 1.5, CHROME); rod(a - Vector((0, 0, 1)), a + Vector((0, -.2, 1.6)), 4.6, DARK, bev=.6); ball(a + Vector((0, -1.8, 13)), 4.9, ORANGE, None, 5)
    for x, d, m in ((3, 4, YELLOW), (11, 7, WHITE), (19, 7, ORANGE), (4.4, 11, SKY)): a = Vector(pc(x, d)); rod(a, a + Vector((0, -.8, 2.8)), 3.3, m, bev=1)
    box(-24, 24, -31, -27.5, 41.6, 45.6, WHITE, None, 1)
    box(-15, 15, -20.6, -17, 7, 31, STEEL, None, 1.4)
    for x in (-7, 7): box(x - 4.4, x + 4.4, -21.8, -19, 16, 27, DARK, None, .8); box(x - .8, x + .8, -22.6, -20, 19.5, 25, AMBER, None, .3)
    box(-33, 33, -23, 25, -2, 3, DARK, None, 1.2)


FORME = {"silenzio": (silenzio, (2, 0, 53), 134), "lavoro": (lavoro, (8, 0, 46), 130), "riposo": (riposo, (0, 0, 50), 128), "cinema": (cinema, (0, 0, 52), 122), "gioco": (gioco, (0, 0, 54), 128)}
if not CHI:
    for n in FORME: subprocess.run([bpy.app.binary_path, "-b", "-P", os.path.abspath(__file__), "--", OUT, n], check=True)
    sys.exit()
f, c, w = FORME[CHI]; f(); view(c, w, w, 384 / w); shot("modo-" + CHI); print("FATTO", CHI, flush=True)
