"""Il controller di Orbita: un volume scolpito (campo di distanze → maglia fine), con il materiale, la luce e la camera di tutti gli altri oggetti (app3d.py).
  blender -b -P strumenti/controller3d.py -- USCITA.png [campioni] [passo]
Coordinate: x a destra, y verso l'alto, z verso chi guarda; il corpo è largo circa 2. Alla fine stampa dove cadono i tasti nell'immagine (servono a Giochi.qml)."""
import bpy, math, sys, os
import numpy as np, openvdb
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index("--") + 1:]; OUT = A[0]; CAMP = int(A[1]) if len(A) > 1 else 96; P = float(A[2]) if len(A) > 2 else .006; QUI = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
F = lambda px, py: ((px - 274) / 245, (275 - py) / 245)
COL = {"guscio": "E9EFFA", "corpo": "1B2238", "tasti": "D3DFF2", "levette": "2B3452", "luce": "2F7BFF", "buio": "0A0E1C", "stampa": "F5F8FD", "pianeta": "FF8A1E", "fori": "0A0E1C"}
M = {n: bpy.data.materials.new(n) for n in COL}

# ── campi ──
def smax(a, b, k): h = np.clip(.5 - .5 * (b - a) / k, 0, 1); return b * (1 - h) + a * h + k * h * (1 - h)
def smin(a, b, k): return -smax(-a, -b, k)
def ss(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def curva(pts, n=14):
    r = []; m = len(pts)
    for i in range(m):
        a, b, c, d = (np.array(pts[(i + k) % m]) for k in (-1, 0, 1, 2))
        for j in range(n): t = j / n; r.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return np.array(r)
def poligono(X, Y, q):
    d = np.full(X.shape, 9., np.float32); dentro = np.zeros(X.shape, bool)
    for (ax, ay), (bx, by) in zip(q, np.roll(q, -1, 0)):
        ex, ey = bx - ax, by - ay; L = ex * ex + ey * ey
        if L < 1e-12: continue
        t = np.clip(((X - ax) * ex + (Y - ay) * ey) / L, 0, 1); d = np.minimum(d, np.hypot(X - ax - t * ex, Y - ay - t * ey))
        if ay != by: dentro ^= ((ay > Y) != (by > Y)) & (X < ex * (Y - ay) / (by - ay) + ax)
    return np.where(dentro, -d, d)
def sfoca(a, s):
    n = int(s * 3) + 1; k = np.exp(-.5 * (np.arange(-n, n + 1) / s) ** 2); k /= k.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, n, "edge"), k, "valid"), ax, a)
    return a.astype(np.float32)
def cerchio(X, Y, r): return np.hypot(X, Y) - r
def maglia(nome, f, o, p, mat):
    g = openvdb.FloatGrid(); g.background = .5; g.copyFromArray(np.clip(f, -.5, .5).astype(np.float32)); r = g.convertToPolygons(isovalue=0., adaptivity=0.) if hasattr(g, "convertToPolygons") else None
    v, t, q = r if len(r) == 3 else (r[0], np.zeros((0, 3), int), r[1])
    m = bpy.data.meshes.new(nome); m.from_pydata((np.asarray(v) * p + np.array(o)).tolist(), [], [list(x)[::-1] for x in np.asarray(t).tolist()] + [list(x)[::-1] for x in np.asarray(q).tolist()]); m.update()
    ob = bpy.data.objects.new(nome, m); S.collection.objects.link(ob); m.materials.append(mat); m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    s = ob.modifiers.new("liscia", "SMOOTH"); s.factor = .5; s.iterations = 3; return ob


# ── il corpo: la quota della faccia è una sola, i pezzi sono ritagli dello stesso volume ──
mezzo = [F(*q) for q in ((274, 131), (225, 130), (185, 127), (150, 121), (112, 125), (84, 142), (67, 176), (53, 225), (40, 285), (32, 340), (34, 385), (47, 416), (70, 431), (93, 427), (109, 405), (124, 372), (142, 342), (166, 324), (198, 318), (236, 317))]
prof = curva(mezzo + [F(274, 317)] + [(-x, y) for x, y in mezzo[:0:-1]])
x0, y0, z0 = -1.12, -.8, -.7; nx, ny, nz = int(2.24 / P), int(1.6 / P), int(1.12 / P)
xs, ys, zs = ((o + np.arange(n) * P).astype(np.float32) for o, n in ((x0, nx), (y0, ny), (z0, nz)))
X, Y = np.meshgrid(xs, ys, indexing="ij"); d = -poligono(X, Y, prof); ax = np.abs(X)
SX, DX = F(203, 268), F(345, 268); CROCE, FACCIA = F(124, 203), F(427, 203)
presa = ss(.0, -.5, Y) * ss(.4, .7, ax)                                       # quanto siamo sull'impugnatura
R = .15 + .06 * presa; t = np.clip(d / R, None, 1); g = np.where(t > 0, 1 - (1 - np.clip(t, 0, 1)) ** 2, 2 * t); g = sfoca(g, .016 / P)
cima = .17 + .03 * np.exp(-(((ax - .62) / .3) ** 2 + ((Y - .25) / .3) ** 2)) + .035 * presa; fondo = .2 + .1 * ss(.3, .7, ax) + .04 * presa
zc = -.02 - .05 * ax ** 2 - .24 * ss(.05, -.62, Y) * ss(.35, .75, ax) - .09 * ss(.28, .62, Y) ** 2
pad = poligono(X, Y, np.array([F(195, 146), F(204, 206), F(344, 206), F(353, 146)])) - .055
for cx, cy in (SX, DX): r = np.hypot(X - cx, Y - cy); cima = cima + .055 * ss(.25, .165, r) * ss(.0, .06, pad); g = np.maximum(g, ss(.225, .165, r) * .97 - 9 * (r > .22))      # i due coni attorno alle levette
g = sfoca(g, .008 / P); alto = zc + cima * np.sqrt(np.clip(g, 0, None))
def quota(x, y): return float(alto[int(round((x - x0) / P)), int(round((y - y0) / P))])
def pende(x, y, k=.7): e = .04; return (quota(x + e, y) - quota(x - e, y)) / (2 * e) * k, (quota(x, y + e) - quota(x, y - e)) / (2 * e) * k
corpo = np.empty((nx, ny, nz), np.float32)
for k, z in enumerate(zs): q = z - zc; corpo[:, :, k] = np.where(q > 0, (q / cima) ** 2, (q / fondo) ** 2) - g
gx, gy, gz = np.gradient(corpo, P); m = np.sqrt(gx * gx + gy * gy + gz * gz); del gx, gy, gz; corpo /= np.sqrt(m * m + 1.); del m

# i confini visti di fronte: la parte scura, il touchpad, la luce ai suoi lati
lato = [F(*q) for q in ((171, 60), (172, 110), (176, 150), (183, 196), (181, 215), (167, 227), (155, 247), (144, 280), (127, 325), (107, 370), (89, 405), (72, 450))]
q = curva([lato[0]] + lato + [lato[-1]], 12)[12:-24]; q = q[(q[:, 1] < .9) & (q[:, 1] > -.75)]; nero = poligono(X, Y, np.concatenate([q, np.stack([-q[::-1, 0], q[::-1, 1]], 1)]))
banda = np.maximum(pad - .034, -.0 - (Y - F(0, 208)[1]))
FORI = []
def foro(f, x, y, giu=.06, gap=.012): a, b = pende(x, y); FORI.append((f - gap, quota(x, y) + a * (X - x) + b * (Y - y) - giu))
def petalo(U, W, ang): c, s = math.cos(ang), math.sin(ang); u, w = c * U + s * W, -s * U + c * W; return poligono(u, w, np.array([(-.034, .147), (.034, .147), (.036, .082), (0, .046), (-.036, .082)])) - .022
def pillola(U, W, l, r, inc=0.): c, s = math.cos(inc), math.sin(inc); u, w = c * U + s * W, -s * U + c * W; return np.hypot(u, w - np.clip(w, -l, l)) - r
TASTI = {n: (CROCE, lambda U, W, a=a: petalo(U, W, a)) for n, a in (("su", 0), ("sx", math.pi / 2), ("giu", math.pi), ("dx", -math.pi / 2))}
for n, (a, b) in dict(y=(0, .148), b=(.148, 0), a=(0, -.148), x=(-.148, 0)).items(): TASTI[n] = ((FACCIA[0] + a, FACCIA[1] + b), lambda U, W: cerchio(U, W, .067))
TASTI["select"] = (F(157, 151), lambda U, W: pillola(U, W, .028, .021, .09)); TASTI["start"] = (F(391, 151), lambda U, W: pillola(U, W, .028, .021, -.09))
for (cx, cy), f in TASTI.values(): foro(f(X - cx, Y - cy), cx, cy)
for c in (SX, DX): foro(cerchio(X - c[0], Y - c[1], .15), *c, .16, 0.)
def buca(v):
    for f, giu in FORI:
        i = np.where((f < .06).any(1))[0]; j = np.where((f < .06).any(0))[0]; s = (slice(i[0], i[-1] + 1), slice(j[0], j[-1] + 1)); v[s] = smax(v[s], -np.maximum(f[s][:, :, None], giu[s][:, :, None] - zs[None, None, :]), .012)
    return v
def pezzo(nome, f2, mat, giu=0., k=.022, fori=False): v = smax(corpo + giu, f2[:, :, None], k); return maglia(nome, buca(v) if fori else v, (x0, y0, z0), P, M[mat])
GUSCIO = pezzo("guscio", np.maximum(-nero, -(pad - .04)) + .004, "guscio", fori=True)
NERO = pezzo("nero", np.maximum(nero + .002, -np.minimum(pad - .006, banda)), "corpo", .012, fori=True)
PAD = pezzo("pad", pad + .004, "guscio", -.012, .03); LUCE = pezzo("luce", np.maximum(banda + .004, -pad + .002), "luce", .014, .01); del corpo

# ── i tasti ── forma, quanto esce, cupola, spigolo; ognuno segue la pendenza del corpo
def tasto(nome, c, f, mat, su, bomba=.0, sp=.02, r=.16, p=.0034, scava=0.):
    u = np.arange(-r, r + p, p, dtype=np.float32); w = np.arange(-.09, su + abs(bomba) + .03, p, dtype=np.float32); U, W = np.meshgrid(u, u, indexing="ij"); q = f(U, W); rr = np.hypot(U, W) / r
    a, b = pende(*c); testa = su + bomba * (1 - rr ** 2) + scava * rr ** 2 + a * U + b * W
    e = np.stack([z - testa for z in w], 2); Q = np.broadcast_to(q[:, :, None], e.shape); i, l = Q + sp, e + sp
    v = np.minimum(np.maximum(i, l), 0) + np.hypot(np.maximum(i, 0), np.maximum(l, 0)) - sp; v = np.maximum(v, -(w[None, None, :] + .08))
    return maglia(nome, v, (c[0] - r, c[1] - r, quota(*c) - .09), p, mat)
T = {}
for n, (c, f) in TASTI.items():
    if n in ("su", "giu", "sx", "dx"): T[n] = tasto(n, c, f, M["tasti"], .03, .0, .014, r=.19)
    elif n in ("select", "start"): T[n] = tasto(n, c, f, M["tasti"], .02, .006, .012, r=.07, p=.002)
    else: T[n] = tasto(n, c, f, M["tasti"], .036, .012, .018, r=.09, p=.0025)

def tornio(nome, c, z, prof, mat, n=128):
    vs = [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n), z + h) for r, h in prof for i in range(n)]
    fs = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(len(prof) - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple((len(prof) - 1) * n + i for i in range(n))]
    m = bpy.data.meshes.new(nome); m.from_pydata(vs, [], fs); o = bpy.data.objects.new(nome, m); S.collection.objects.link(o); m.materials.append(mat); m.polygons.foreach_set("use_smooth", [True] * len(m.polygons)); return o
def liscio(pts, n=8):
    q = [pts[0]] + list(pts) + [pts[-1]]; r = []
    for i in range(1, len(q) - 2):
        for j in range(n): t = j / n; a, b, c, d_ = map(np.array, q[i - 1:i + 3]); r.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d_) * t * t + (3 * b - a - 3 * c + d_) * t ** 3)))
    return r + [pts[-1]]
def anelli(r0, r1, k, h, base, n=10):             # righe concentriche per il pollice
    return [(r0 + (r1 - r0) * i / (k * n), base((r0 + (r1 - r0) * i / (k * n))) + h * .5 * (1 - math.cos(2 * math.pi * i / n))) for i in range(k * n + 1)]
conca = lambda r: .15 - .026 * (1 - min(1, r / .085) ** 2)
for n, c in (("ls", SX), ("rs", DX)):
    z = quota(*c); tornio("fondo", c, z - .15, [(.17, 0), (.001, .002)], M["buio"])
    tornio("cuffia", c, z - .1, liscio([(.152, 0), (.135, .035), (.1, .06), (.065, .08), (.05, .12), (.05, .22)]), M["levette"])
    T[n] = tornio(n, c, z + .015, liscio([(.05, .06), (.09, .07), (.118, .088), (.128, .108), (.126, .13), (.116, .146), (.104, .152), (.092, .15)]) + [(r, conca(r)) for r in (.084, .07, .05, .03, .012, .0008)], M["levette"])

# ── i grilletti dietro ──
def blocco(nome, pts, za, zb, sp, mat, p=.005, incl=(0, 0), sposta=(0, 0)):
    q = curva([F(*a) for a in pts], 10); q = q + np.array(sposta); lo, hi = q.min(0) - .04, q.max(0) + .04; u, v = np.arange(lo[0], hi[0], p, dtype=np.float32), np.arange(lo[1], hi[1], p, dtype=np.float32); w = np.arange(za - .1, zb + .1, p, dtype=np.float32); U, W = np.meshgrid(u, v, indexing="ij"); f = poligono(U, W, q)
    pi = incl[0] * (U - U.mean()) + incl[1] * (W - W.mean()); e = np.stack([np.abs(z - (za + zb) / 2 - pi) - (zb - za) / 2 for z in w], 2); i, l = f[:, :, None] + sp, e + sp
    return maglia(nome, np.minimum(np.maximum(i, l), 0) + np.hypot(np.maximum(i, 0), np.maximum(l, 0)) - sp, (lo[0], lo[1], za - .1), p, mat)
gri = [(92, 134), (95, 119), (106, 112), (132, 109), (148, 112), (154, 126), (125, 142)]
T["lb"] = blocco("lb", gri, -.27, -.05, .035, M["levette"], incl=(0, -.45)); T["rb"] = blocco("rb", [(548 - a, b) for a, b in gri], -.27, -.05, .035, M["levette"], incl=(0, -.45))

# ── stampati: il segno di Orbita, i forellini, il tastino del microfono ──
def stampa(ob, sotto, mat, alza=.0012):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); mw = ob.matrix_world.copy(); bpy.data.objects.remove(ob)
    import bmesh
    b = bmesh.new(); b.from_mesh(me); b.transform(mw); bmesh.ops.triangulate(b, faces=b.faces[:]); bmesh.ops.subdivide_edges(b, edges=b.edges[:], cuts=2, use_grid_fill=True); T_ = BVHTree.FromObject(sotto, dg)
    for v in b.verts:
        h = T_.ray_cast(Vector((v.co.x, v.co.y, 2)), Vector((0, 0, -1)))[0]
        if h: v.co.z = h.z + alza
    b.to_mesh(me); b.free(); me.materials.clear(); me.materials.append(mat); o = bpy.data.objects.new("stampa", me); S.collection.objects.link(o); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); return o
def anello(x, y, r, w, giro=0, sch=1., n=96):
    v = []; c, s = math.cos(giro), math.sin(giro)
    for i in range(n):
        for q in (r - w, r + w): a, b = q * math.cos(2 * math.pi * i / n), q * sch * math.sin(2 * math.pi * i / n); v.append((x + a * c - b * s, y + a * s + b * c, 1))
    m = bpy.data.meshes.new("a"); m.from_pydata(v, [], [(2 * i, 2 * i + 1, (2 * i + 3) % (2 * n), (2 * i + 2) % (2 * n)) for i in range(n)]); o = bpy.data.objects.new("a", m); S.collection.objects.link(o); return o
def disco(x, y, r, n=48): m = bpy.data.meshes.new("d"); m.from_pydata([(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), 1) for i in range(n)], [], [tuple(range(n))]); o = bpy.data.objects.new("d", m); S.collection.objects.link(o); return o
MARCHIO = F(274, 262); stampa(anello(*MARCHIO, .046, .0095), NERO, M["stampa"], .003); T["home"] = stampa(disco(MARCHIO[0] + .033, MARCHIO[1] + .033, .02), NERO, M["pianeta"], .005)
for r, n in ((0, 5), (1, 6)):
    for i in range(n): stampa(disco((i - (n - 1) / 2) * .034, F(0, 234)[1] - r * .036, .009, 24), NERO, M["fori"], .002)
o = stampa(anello(*F(274, 296), .03, .008, sch=.4), NERO, M["levette"], .003)

# ── la camera e i materiali di tutti gli altri oggetti ──
import tempfile
dg = bpy.context.evaluated_depsgraph_get(); pezzi = []; nomi = {o.name: n for n, o in T.items()}
for o in [o for o in S.collection.objects if o.type == "MESH"]:
    m = o.data.materials[0].name; me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.materials.clear(); me.name = f"pz_{m}_{nomi.get(o.name, '')}"; me.transform(o.matrix_world); pezzi.append(me)
f = os.path.join(tempfile.mkdtemp(), "pezzi.blend"); bpy.data.libraries.write(f, set(pezzi)); sys.argv = [sys.argv[0], "--", os.path.dirname(OUT)]
K = {"__file__": os.path.join(QUI, "app3d.py"), "__name__": "app3d"}; exec(open(K["__file__"]).read().split("# ── oggetti ──")[0], K); K["camera"]()
with bpy.data.libraries.load(f) as (da, a_): a_.meshes = [n for n in da.meshes if n.startswith("pz_")]
fatti = {}; dove = {}
with K["gira"](-9, -8, 0, .8, (0, -.02, 0)):
    for me in a_.meshes:
        n, chi = me.name[3:].split(".")[0].split("_"); fatti[n] = fatti.get(n) or K["V"](COL[n], .5 if n in ("corpo", "levette") else .58); me.materials.clear(); me.materials.append(fatti[n]); o = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(o)
        if chi: dove[chi] = o
b = next(n for n in fatti["luce"].node_tree.nodes if n.type == "BSDF_PRINCIPLED"); b.inputs["Emission Color"].default_value = (.03, .2, 1, 1); b.inputs["Emission Strength"].default_value = 1.1
from bpy_extras.object_utils import world_to_camera_view as wc
s_ = bpy.context.scene; bpy.context.view_layer.update(); print("DOVE", {n: [round(x, 4) for x in (lambda p: (p[0], 1 - p[1]))(wc(s_, s_.camera, o.matrix_world @ (sum((Vector(c) for c in o.bound_box), Vector()) / 8)))] for n, o in dove.items()})
s_.cycles.samples = CAMP; s_.render.filepath = OUT; bpy.ops.render.render(write_still=True); print("FATTO"); sys.stdout.flush(); os._exit(0)
