"""I luoghi delle modalità: cinque plastici opachi a strati, ognuno in un momento del giorno (alba, mezzogiorno, tramonto, sera, notte).
  blender -b -P strumenti/modi-luoghi.py -- USCITA [nome…]     poi   python3 strumenti/modi-luoghi-monta.py USCITA
Misure in pixel del palco (416×260). Il terreno è un arco: punto più alto a 176, raggio 900 (gli stessi numeri sono in ModePlace.qml)."""
import os, sys, math, random
_a = sys.argv[sys.argv.index("--") + 1:]
exec(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "icone3d.py")).read().split("def terminale")[0])
W, H, K = 416, 260, 3
ORIZ, RAGGIO = 176, 900
def P(x, y): return ((x - W / 2) / 100, (H / 2 - y) / 100)
def opaco(c, to=None, emit=0): return mat(c, .75, 0, to=to, emit=emit)
def sfuma(a, b):
    m = opaco(a, b); r = next(n for n in m.node_tree.nodes if n.type == "MAP_RANGE"); r.inputs[1].default_value = H / 200; r.inputs[2].default_value = -.5; return m
def forma(pts, z, t, m, bev=1.2): return plate([P(*p) for p in pts], z / 100, t / 100, m, bev / 100)
def box(x, y, w, h, r, z, t, m, bev=1.2): (a, b), (c, d) = P(x, y + h), P(x + w, y); return plate(rrect(a, b, c, d, r / 100), z / 100, t / 100, m, bev / 100)
def tondo(x, y, r, z, t, m, bev=1.2, n=96): return plate(disc(*P(x, y), r / 100, n), z / 100, t / 100, m, bev / 100)
def terra(x): return ORIZ + RAGGIO - math.sqrt(RAGGIO ** 2 - (x - W / 2) ** 2)


def scena(w, h, cielo=None, suolo=None, luce=-.12):
    global W, H
    W, H = w, h; new(); s = bpy.context.scene; s.camera.data.sensor_fit = "HORIZONTAL"; s.camera.data.ortho_scale = w / 100
    s.render.resolution_x, s.render.resolution_y = w * K, h * K; s.cycles.samples = 80; s.view_settings.exposure = luce
    for l in [o for o in s.collection.objects if o.type == "LIGHT"]: l.location *= 1.5; l.data.energy *= 2.2; l.data.size *= .8
    if cielo:
        box(-40, -40, w + 80, h + 80, 1, -4, 4, sfuma(*cielo), .1)
        arco = [(x, terra(x)) for x in range(-40, w + 41, 4)]; forma(arco + [(w + 40, h + 60), (-40, h + 60)], 34, 10, opaco(*suolo), 2.4)


def colle(cx, top, larg, z, m, giu=230):
    """collina morbida"""
    forma([(cx + larg * (i / 40 - .5) * 2, giu - (giu - top) * math.cos((i / 40 - .5) * math.pi) ** 1.5) for i in range(41)], z, 7, m, 1.6)


def nuvola(x, y, k, z, m):
    for i, (dx, dy, r) in enumerate(((-20, 2, 9), (-6, -6, 14), (12, -2, 11), (24, 4, 7))): tondo(x + dx * k, y + dy * k, r * k, z - .7 * i, 7, m, 2)
    box(x - 29 * k, y + 1 * k, 60 * k, 11 * k, 5.4 * k, z + 1, 7, m, 2)


def pino(x, y, k, z, m, tronco="0E1D4C"):
    box(x - 2 * k, y - 8 * k, 4 * k, 9 * k, 1, z, 4, opaco(tronco), .5)
    for i, (l, a, b) in enumerate(((15, -5, -24), (12, -16, -34), (8.5, -27, -44))):
        q = [(x - l * k, y + a * k), (x, y + b * k), (x + l * k, y + a * k)]; g = lambda u, v, t: (u[0] + (v[0] - u[0]) * t, u[1] + (v[1] - u[1]) * t); pts = []
        for j in range(3):
            u, v, w = q[j - 1], q[j], q[(j + 1) % 3]; c, d = g(v, u, .16), g(v, w, .16)
            pts += [tuple(c[n] * (1 - t) ** 2 + 2 * v[n] * t * (1 - t) + d[n] * t * t for n in (0, 1)) for t in (0, .25, .5, .75, 1)]
        forma(pts, z + 2 + i * 2.6, 4, m, 1.2)


def silenzio():      # alba
    scena(416, 260, ("FFF4E6", "8FBDF8"), ("3F87F6", "1E5BDD")); tondo(330, 82, 33, 0, 5, opaco("FFC98A", emit=.12), 2)
    nuvola(258, 62, .95, 8, opaco("FFFFFF")); nuvola(372, 104, .8, 14, opaco("FFFFFF"))
    colle(330, 120, 190, 6, opaco("BBD7FA")); colle(120, 132, 220, 12, opaco("9CC4F8")); colle(400, 146, 170, 20, opaco("74AAF5"))
    for x, y, k in ((22, 178, .8), (232, 172, .62), (396, 176, .95), (374, 178, .7)): pino(x, y, k, 27, opaco("2C6BE6"))


def lavoro():        # mezzogiorno, in cantiere
    scena(416, 260, ("CFE4FF", "86BBFB"), ("3A80F6", "1B53D6")); nuvola(196, 92, .7, 4, opaco("FFFFFF"))
    c = opaco("A9CEFB"); d = opaco("BFDBFD")
    for x, y, w in ((8, 128, 34), (46, 142, 28), (206, 118, 30), (240, 138, 26), (392, 112, 40)): box(x, y, w, 90, 3, 5, 8, d)
    for x, y, w in ((-6, 148, 36), (178, 140, 34), (222, 152, 30), (376, 140, 26)): box(x, y, w, 90, 3, 14, 7, c)
    n, a = opaco("FF8A1E"), opaco("12245A")          # gru
    for x in (378, 390): box(x, 40, 3.4, 150, .6, 26, 4, n, .6)
    for i in range(11): x0, x1 = (379.6, 391.6) if i % 2 else (391.6, 379.6); tube([(*P(x0, 48 + i * 12.6), .28), (*P(x1, 60.6 + i * 12.6), .28)], .011, n, 0)
    box(238, 32, 176, 3.4, .8, 26, 4, n, .6); box(246, 22, 150, 3, .8, 26, 4, n, .6)
    for i in range(13): x = 246 + i * 11.5; tube([(*P(x, 33), .28), (*P(x + 5.75, 24), .28), (*P(x + 11.5, 33), .28)], .009, n, 0)
    box(376, 34, 20, 17, 3, 25, 9, opaco("F1F5FB"), 1.4); box(379, 37, 9, 8, 1.4, 33, 1.6, a, .4); box(398, 34, 16, 15, 2, 27, 8, a, 1.4)
    tube([(*P(318, 36), .28), (*P(318, 50), .28)], .009, a, 0); box(312, 49, 12, 5, 1.6, 26, 5, a, .8)
    for x in (238, 256): forma([(x - 6, 191), (x - 1.6, 173), (x + 1.6, 173), (x + 6, 191)], 47, 4, n, 1); box(x - 8, 190, 16, 3.4, 1, 46, 7, n, .8); box(x - 4.4, 181, 8.8, 3.6, .6, 50.4, 1.2, opaco("FFFFFF"), .3)
    box(284, 185, 74, 7, 1.6, 45, 6, a, 1)           # fondamenta della torre


def gioco():         # tramonto a blocchi
    scena(416, 260, ("3E6BEA", "FFD3A6"), ("2352D8", "1230A0")); m = opaco("FFB445", emit=.25); cx, cy, R = 250, 104, 50
    y = -R
    for alto, vuoto in ((38, 3), (17, 4), (13, 5), (10, 6), (7, 7), (30, 0)):       # sole a fette
        a, b = y, min(R, y + alto); q = [(math.sqrt(max(0, R * R - v * v)), v) for v in [a + (b - a) * i / 24 for i in range(25)]]
        forma([(cx + u, cy + v) for u, v in q] + [(cx - u, cy + v) for u, v in reversed(q)], 3, 5, m, .8); y = b + vuoto
        if y >= R - 1: break
    def pixel(x, y, righe, s, z, m):
        for r, riga in enumerate(righe):
            for i, ch in enumerate(riga):
                if ch == "#": box(x + i * s, y + r * s, s - .5, s - .5, .8, z, s * .8, m, .7)
    pixel(318, 26, ("..###...", ".######.", "########"), 6, 6, opaco("F1F5FB")); pixel(364, 74, (".##..", "#####"), 7, 6, opaco("F1F5FB"))
    s = 13
    for z, c, alti in ((8, "86A9F7", "00123210000000000000012343210000"), (18, "4F80F0", "33221100000112210000000000112233")):       # montagne a cubi
        for i, h in enumerate(alti):
            for j in range(int(h) + 6): box(i * s, 216 - (j + 1) * s, s - .6, s - .6, 1.8, z, 9, opaco(c), 1)
    for x, y, c in ((246, 174, "FF8A1E"), (262, 174, "4AA8FF"), (254, 158, "FFFFFF"), (384, 176, "4AA8FF"), (384, 160, "FF8A1E")): box(x, y, 15.4, 15.4, 2.4, 45, 13, opaco(c), 1.8)


def cinema():        # sera, arena all'aperto
    scena(416, 260, ("101F5C", "3D55BE"), ("2049B8", "102C80")); stelle(3, 26)
    colle(110, 138, 210, 8, opaco("2A44A2")); colle(330, 146, 200, 14, opaco("21388C"))
    n = opaco("0A153E")
    for x in (268, 374): box(x, 140, 7, 60, 1, 22, 6, n, 1)
    box(240, 48, 164, 104, 9, 24, 9, n, 2.4); box(247, 55, 150, 90, 5, 32.4, 1.4, opaco("FFF4DC", emit=.25), .3)
    for x, k in ((26, .8), (404, .75)): pino(x, 180, k, 26, opaco("1B3180"), "0A153E")
    for i in range(5):                                # sedie
        x = 250 + i * 30; c = opaco("FF8A1E" if i % 2 else "4A86F7"); box(x, 172, 21, 19, 6, 47, 7, c, 2.4); box(x - 2, 187, 25, 7, 3, 50, 9, c, 2.2)


def stelle(seme, n):
    random.seed(seme); m = opaco("FFFFFF", emit=.9)
    for _ in range(n):
        x, y = random.uniform(6, 410), random.uniform(6, 120)
        if x < 236 and y < 66: continue        # qui ci sono le scritte
        ball((*P(x, y), .04), random.choice((.006, .008, .011)), m)


def riposo():        # notte, in campeggio
    scena(416, 260, ("0A1330", "27459B"), ("1F45AE", "0F2670")); stelle(5, 60)
    m = opaco("FBEBC4", emit=.22); ball((*P(338, 58), .1), .3, m); bpy.context.object.scale.z = .4
    for dx, dy, r in ((-9, -8, 6), (8, 4, 7.5), (-6, 11, 4), (12, -12, 3.4)): tondo(338 + dx, 58 + dy, r, 19.5, .8, opaco("E9D3A0"), .3)
    colle(300, 118, 200, 6, opaco("223C8E")); colle(90, 128, 200, 12, opaco("1C3380")); colle(410, 142, 160, 18, opaco("182C70"))
    for x, y, k in ((16, 180, 1.05), (38, 178, .75), (222, 172, .7), (240, 175, .95), (396, 180, 1.2), (374, 180, .85)): pino(x, y, k, 26, opaco("12245A"), "070F2C")
    a = opaco("FF8A1E")                              # tenda
    forma([(256, 191), (287, 150), (318, 191)], 45, 7, a, 1.8); forma([(275, 191), (287, 162), (299, 191)], 51.4, 1.4, opaco("5A2A08"), .3); forma([(287, 162), (299, 191), (305, 191)], 52, 2, opaco("FFC07A"), .6)
    tube([(*P(287, 153), .5), (*P(283, 144), .5)], .009, opaco("F1F5FB"), 0); tube([(*P(287, 153), .5), (*P(291, 144), .5)], .009, opaco("F1F5FB"), 0)
    for g in (-1, 1): tube([(*P(345 - 11 * g, 194), .5), (*P(345 + 11 * g, 188), .5)], .028, opaco("6B3A1C"), 0)      # legna: il fuoco lo accende la shell


def piano():         # un piano della torre del cantiere
    scena(70, 22); box(3, 1, 64, 4, 1, 0, 14, opaco("12245A"), 1); box(6, 4, 58, 16.5, 1.6, 0, 11, opaco("F1F5FB"), 1)
    for i in range(5): box(9.5 + i * 10.6, 7, 7.6, 9.4, 1, 10.6, 1.2, opaco("FF9A2E" if i == 3 else "4A8DF8"), .3)


def busta():         # una notifica in attesa
    scena(44, 34); box(3, 3, 38, 27, 4, 0, 5, opaco("FFFFFF"), 1.4); forma([(5, 5), (39, 5), (22, 20)], 5, 1.4, opaco("DCE8FA"), .5); tondo(22, 18.5, 4, 6.2, 1.8, opaco("FF8A1E"), .7)


for f in (silenzio, lavoro, gioco, cinema, riposo, piano, busta):
    if _a[1:] and f.__name__ not in _a[1:]: continue
    f(); s = bpy.context.scene; s.render.filepath = os.path.join(_a[0], f.__name__ + ".png"); bpy.ops.render.render(write_still=True); print("FATTO", f.__name__, flush=True)
