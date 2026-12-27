"""Il controller del Negozio: un volume scolpito (campo di distanze → maglia fine), plastica satinata con la sua grana, luci da studio.
  blender -b -P strumenti/controller3d.py -- USCITA.png [lato] [campioni] [scena|icona] [passo]
Coordinate: x a destra, y verso l'alto, z verso chi guarda; il corpo è largo circa 2."""
import bpy, math, sys, os, glob
import numpy as np, openvdb
from mathutils import Vector
from mathutils.bvhtree import BVHTree
A = sys.argv[sys.argv.index("--") + 1:]; OUT = A[0]; LATO = int(A[1]) if len(A) > 1 else 900; CAMP = int(A[2]) if len(A) > 2 else 96
MODO = A[3] if len(A) > 3 else "scena"; P = float(A[4]) if len(A) > 4 else .006; QUI = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.read_factory_settings(use_empty=True); S = bpy.context.scene
F = lambda px, py: ((px - 224) / 200, (215 - py) / 200)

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
def ottagono(X, Y, r, giro=math.pi / 8):
    c, s = math.cos(giro), math.sin(giro); U, W = np.abs(c * X - s * Y), np.abs(s * X + c * Y)
    return np.maximum(np.maximum(U, W), (U + W) * .70711) - r
def cerchio(X, Y, r): return np.hypot(X, Y) - r
def arco(X, Y, R, ang, meta, sp):              # un pezzo di corona, con le punte tonde
    a = np.arctan2(Y, X) - ang; a = (a + math.pi) % (2 * math.pi) - math.pi; c = np.clip(a, -meta, meta)
    return np.hypot(X - R * np.cos(c + ang), Y - R * np.sin(c + ang)) - sp
def croce(X, Y, l, w, r=.012):
    b = lambda hx, hy: np.hypot(np.maximum(np.abs(X) - hx + r, 0), np.maximum(np.abs(Y) - hy + r, 0)) + np.minimum(np.maximum(np.abs(X) - hx + r, np.abs(Y) - hy + r), 0) - r
    return smin(b(l, w), b(w, l), .012)
def maglia(nome, f, o, p, mat):
    g = openvdb.FloatGrid(); g.background = .5; g.copyFromArray(np.clip(f, -.5, .5).astype(np.float32)); r = g.convertToPolygons(isovalue=0., adaptivity=0.) if hasattr(g, "convertToPolygons") else None
    v, t, q = r if len(r) == 3 else (r[0], np.zeros((0, 3), int), r[1])
    m = bpy.data.meshes.new(nome); m.from_pydata((np.asarray(v) * p + np.array(o)).tolist(), [], [list(x)[::-1] for x in np.asarray(t).tolist()] + [list(x)[::-1] for x in np.asarray(q).tolist()]); m.update()
    ob = bpy.data.objects.new(nome, m); S.collection.objects.link(ob); m.materials.append(mat); m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    s = ob.modifiers.new("liscia", "SMOOTH"); s.factor = .5; s.iterations = 3; return ob

# ── materiali ──
def lin(h): return [((int(h[i:i + 2], 16) / 255 + .055) / 1.055) ** 2.4 if int(h[i:i + 2], 16) > 10 else int(h[i:i + 2], 16) / 3294.6 for i in (0, 2, 4)] + [1]
def plastica(nome, col, ruv=.4, grana=1., sss=.04, vernice=0., fine=330, cucitura=False):
    m = bpy.data.materials.new(nome); m.use_nodes = True; t = m.node_tree; N, K = t.nodes, t.links; b = N["Principled BSDF"]
    co = N.new("ShaderNodeTexCoord").outputs["Object"]
    b.inputs["IOR"].default_value = 1.49; b.inputs["Subsurface Weight"].default_value = sss; b.inputs["Subsurface Radius"].default_value = (.05, .04, .06); b.inputs["Coat Weight"].default_value = vernice; b.inputs["Coat Roughness"].default_value = .22
    def rumore(sc, det=2, ro=.5): n = N.new("ShaderNodeTexNoise"); n.inputs["Scale"].default_value = sc; n.inputs["Detail"].default_value = det; n.inputs["Roughness"].default_value = ro; K.new(co, n.inputs["Vector"]); return n.outputs[0]
    def mappa(x, a, c): n = N.new("ShaderNodeMapRange"); n.inputs["From Min"].default_value = .3; n.inputs["From Max"].default_value = .7; n.inputs["To Min"].default_value = a; n.inputs["To Max"].default_value = c; K.new(x, n.inputs["Value"]); return n.outputs[0]
    # il colore non è mai piatto: chiazze appena percettibili, come nello stampo vero
    mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; c = lin(col); mx.inputs["A"].default_value = [x * .93 for x in c[:3]] + [1]; mx.inputs["B"].default_value = [min(1, x * 1.06) for x in c[:3]] + [1]
    K.new(mappa(rumore(3.5, 3), 0, 1), mx.inputs["Factor"]); K.new(mx.outputs["Result"], b.inputs["Base Color"])
    ad = N.new("ShaderNodeMath"); ad.operation = "ADD"; K.new(mappa(rumore(7, 5, .6), ruv - .03, ruv + .03), ad.inputs[0]); K.new(mappa(rumore(fine * .8, 1), -.04, .04), ad.inputs[1]); K.new(ad.outputs[0], b.inputs["Roughness"])
    # la grana dello stampo: puntini fitti e bassi
    v = N.new("ShaderNodeTexVoronoi"); v.feature = "SMOOTH_F1"; v.inputs["Scale"].default_value = fine; K.new(co, v.inputs["Vector"])
    b1 = N.new("ShaderNodeBump"); b1.inputs["Strength"].default_value = .16 * grana; b1.inputs["Distance"].default_value = .0016; b1.invert = True; K.new(v.outputs["Distance"], b1.inputs["Height"])
    b2 = N.new("ShaderNodeBump"); b2.inputs["Strength"].default_value = .10 * grana; b2.inputs["Distance"].default_value = .002; K.new(rumore(fine * .7, 3, .55), b2.inputs["Height"]); K.new(b1.outputs[0], b2.inputs["Normal"]); K.new(b2.outputs[0], b.inputs["Normal"])
    if cucitura:
        at = N.new("ShaderNodeAttribute"); at.attribute_name = "giunto"; ab = N.new("ShaderNodeMath"); ab.operation = "ABSOLUTE"; K.new(at.outputs["Fac"], ab.inputs[0])
        mr = N.new("ShaderNodeMapRange"); mr.interpolation_type = "SMOOTHSTEP"; mr.inputs["From Min"].default_value = .0025; mr.inputs["From Max"].default_value = .008; K.new(ab.outputs[0], mr.inputs["Value"])
        b3 = N.new("ShaderNodeBump"); b3.inputs["Strength"].default_value = 1; b3.inputs["Distance"].default_value = .007; K.new(mr.outputs[0], b3.inputs["Height"]); K.new(b2.outputs[0], b3.inputs["Normal"]); K.new(b3.outputs[0], b.inputs["Normal"])
        mm = N.new("ShaderNodeMix"); mm.data_type = "RGBA"; mm.inputs["A"].default_value = lin("0E0B22"); K.new(mr.outputs[0], mm.inputs["Factor"]); K.new(mx.outputs["Result"], mm.inputs["B"]); K.new(mm.outputs["Result"], b.inputs["Base Color"])
    return m
VIOLA = plastica("viola", "604DA4", .38, 1.9, cucitura=True); VIOLA2 = plastica("viola ghiera", "6E60B8", .3, .5); GRIGIO = plastica("grigio", "B9BAC6", .4, .7, .08); GOMMA = plastica("levetta", "A9ABB8", .5, .8, .05, fine=380)
VERDE = plastica("verde", "00A585", .24, .25, .12, .25); ROSSO = plastica("rosso", "D1202E", .24, .25, .12, .25); GIALLO = plastica("giallo", "F2A900", .42, .7, .1); BLUZ = plastica("tasto z", "2A2C8C", .3, .4)
BUIO = plastica("dentro", "08080E", .7, 0, 0); STAMPA = plastica("stampa", "ECECF2", .5, .2, 0); ARANCIO = plastica("pianeta", "FF8A1E", .5, .2, 0); OMBRA = plastica("lettere", "6E7080", .5, 0, 0)

# ── il corpo ──
mezzo = [F(*q) for q in ((224, 79), (170, 83), (118, 95), (66, 117), (37, 158), (24, 212), (16, 270), (13, 325), (21, 360), (41, 371), (63, 354), (82, 322), (103, 307), (128, 319), (158, 325), (189, 312), (207, 281), (206, 250), (203, 226), (210, 211))]
prof = curva(mezzo + [F(224, 206)] + [(-x, y) for x, y in mezzo[:0:-1]])
x0, y0, z0 = -1.16, -.9, -.86; nx, ny, nz = int(2.32 / P), int(1.72 / P), int(1.3 / P)
xs = (x0 + np.arange(nx) * P).astype(np.float32); ys = (y0 + np.arange(ny) * P).astype(np.float32); zs = (z0 + np.arange(nz) * P).astype(np.float32)
X, Y = np.meshgrid(xs, ys, indexing="ij"); d = -poligono(X, Y, prof); ax = np.abs(X)
SX, CX, AX, DX = F(98, 181), F(292, 264), F(347, 180), F(155, 270)
presa = ss(-.12, -.62, Y) * ss(.5, .8, ax)                                    # quanto siamo sull'impugnatura
R = .135 + .055 * presa + .03 * ss(.5, .1, ax) * ss(.1, .4, Y); t = np.clip(d / R, None, 1); g = np.where(t > 0, 1 - (1 - np.clip(t, 0, 1)) ** 2, 2 * t); g = sfoca(g, .016 / P)
cima = .185 + .035 * np.exp(-(((ax - .62) / .34) ** 2 + ((Y - .17) / .34) ** 2) ** 1.5) + .02 * np.exp(-(((ax - .345) / .25) ** 2 + ((Y + .27) / .25) ** 2) ** 2) + .03 * presa
fondo = .2 + .1 * ss(.35, .75, ax) + .04 * presa
zc = -.02 - .05 * ax ** 2 - .27 * ss(-.05, -.85, Y) * ss(.42, .75, ax) - .1 * ss(.3, .7, Y) ** 2
# il collare tondo attorno alla levetta e quello attorno alla C
for (cx, cy), r in ((SX, .235), (CX, .205)): cima = cima + .022 * ss(r + .014, r - .014, np.hypot(X - cx, Y - cy)); g = np.maximum(g, ss(r + .04, r - .02, np.hypot(X - cx, Y - cy)) * .97 - 9 * (np.hypot(X - cx, Y - cy) > r + .035))
g = sfoca(g, .006 / P); alto = zc + cima * np.sqrt(np.clip(g, 0, None))        # la quota della faccia
def quota(x, y): return float(alto[int(round((x - x0) / P)), int(round((y - y0) / P))])
def pende(x, y, k=.6):
    e = .04; dx, dy = (quota(x + e, y) - quota(x - e, y)) / (2 * e), (quota(x, y + e) - quota(x, y - e)) / (2 * e); return dx * k, dy * k
FORO = []                                                                      # (campo 2D, fondo del foro)
def foro(f, x, y, giu, gap=.011): a, b = pende(x, y); FORO.append((f - gap, quota(x, y) + a * (X - x) + b * (Y - y) - giu))
PEZZI = dict(a=(AX, lambda U, W: cerchio(U, W, .124)), b=(F(302, 206), lambda U, W: cerchio(U, W, .07)), via=(F(224, 181), lambda U, W: cerchio(U, W, .04)), dir=(DX, lambda U, W: croce(U, W, .128, .044)))
for n, ang, rr in (("x", 17, .222), ("y", 107, .222)):
    h = math.radians(ang); c = (AX[0] + rr * math.cos(h), AX[1] + rr * math.sin(h)); PEZZI[n] = (c, lambda U, W, h=h, c=c, rr=rr: arco(U + c[0] - AX[0], W + c[1] - AX[1], rr, h, .3, .054))
for (cx, cy), f in PEZZI.values(): foro(f(X - cx, Y - cy), cx, cy, .07)
foro(ottagono(X - SX[0], Y - SX[1], .168), *SX, .16, .0); foro(ottagono(X - CX[0], Y - CX[1], .15), *CX, .16, 0.)
corpo = np.empty((nx, ny, nz), np.float32)
for k, z in enumerate(zs): q = z - zc; corpo[:, :, k] = np.where(q > 0, (q / cima) ** 2, (q / fondo) ** 2) - g
gx, gy, gz = np.gradient(corpo, P); m = np.sqrt(gx * gx + gy * gy + gz * gz); del gx, gy, gz; corpo /= np.sqrt(m * m + 1.); del m
for f, giu in FORO:
    i = np.where((f < .06).any(1))[0]; j = np.where((f < .06).any(0))[0]; s = (slice(i[0], i[-1] + 1), slice(j[0], j[-1] + 1))
    buco = np.maximum(f[s][:, :, None], giu[s][:, :, None] - zs[None, None, :]); corpo[s] = smax(corpo[s], -buco, .012)
CORPO = maglia("corpo", corpo, (x0, y0, z0), P, VIOLA); del corpo
# quanto ogni punto dista dalla giunzione dei due gusci: il materiale ci disegna la fessura
co = np.empty(len(CORPO.data.vertices) * 3, np.float32); CORPO.data.vertices.foreach_get("co", co); co = co.reshape(-1, 3); fi, fj = (co[:, 0] - x0) / P, (co[:, 1] - y0) / P; i0, j0 = np.clip(fi.astype(int), 0, nx - 2), np.clip(fj.astype(int), 0, ny - 2); fi, fj = fi - i0, fj - j0
zq = zc[i0, j0] * (1 - fi) * (1 - fj) + zc[i0 + 1, j0] * fi * (1 - fj) + zc[i0, j0 + 1] * (1 - fi) * fj + zc[i0 + 1, j0 + 1] * fi * fj
CORPO.data.attributes.new("giunto", "FLOAT", "POINT").data.foreach_set("value", (co[:, 2] - zq + .012).astype(np.float32))

# ── i tasti ── forma, quanto esce, cupola, spigolo; ognuno segue la pendenza del corpo
def tasto(nome, c, f, mat, su, bomba=.0, sp=.02, r=.16, p=.0034, scava=0.):
    u = np.arange(-r, r + p, p, dtype=np.float32); w = np.arange(-.09, su + abs(bomba) + .03, p, dtype=np.float32); U, W = np.meshgrid(u, u, indexing="ij"); q = f(U, W); rr = np.hypot(U, W) / r
    a, b = pende(*c); testa = su + bomba * (1 - rr ** 2) + scava * rr ** 2 + a * U + b * W
    e = np.stack([z - testa for z in w], 2); Q = np.broadcast_to(q[:, :, None], e.shape); i, l = Q + sp, e + sp
    v = np.minimum(np.maximum(i, l), 0) + np.hypot(np.maximum(i, 0), np.maximum(l, 0)) - sp; v = np.maximum(v, -(w[None, None, :] + .08))
    return maglia(nome, v, (c[0] - r, c[1] - r, quota(*c) - .09), p, mat)
T = {}
T["a"] = tasto("A", *PEZZI["a"], VERDE, .052, .022, .024); T["b"] = tasto("B", *PEZZI["b"], ROSSO, .04, .014, .02, r=.09, p=.0025); T["via"] = tasto("via", *PEZZI["via"], GRIGIO, .022, .008, .014, r=.06, p=.002)
T["x"] = tasto("X", *PEZZI["x"], GRIGIO, .046, .012, .024); T["y"] = tasto("Y", *PEZZI["y"], GRIGIO, .046, .012, .024); T["dir"] = tasto("croce", *PEZZI["dir"], GRIGIO, .034, -.012, .012, r=.15, scava=.012)

def tornio(nome, c, z, prof, mat, n=128):
    vs = [(c[0] + r * math.cos(2 * math.pi * i / n), c[1] + r * math.sin(2 * math.pi * i / n), z + h) for r, h in prof for i in range(n)]
    fs = [(a * n + i, a * n + (i + 1) % n, (a + 1) * n + (i + 1) % n, (a + 1) * n + i) for a in range(len(prof) - 1) for i in range(n)] + [tuple(range(n))[::-1], tuple((len(prof) - 1) * n + i for i in range(n))]
    m = bpy.data.meshes.new(nome); m.from_pydata(vs, [], fs); o = bpy.data.objects.new(nome, m); S.collection.objects.link(o); m.materials.append(mat); m.polygons.foreach_set("use_smooth", [True] * len(m.polygons)); return o
def ghiera(c, r, sp, mat, h=.018, p=.0034):       # l'anello a otto lati dentro cui si muove la levetta
    q = r + sp + .03; u = np.arange(-q, q, p, dtype=np.float32); w = np.arange(-.1, h + .03, p, dtype=np.float32); U, W = np.meshgrid(u, u, indexing="ij"); f = np.abs(ottagono(U, W, r)) - sp; e = np.stack([np.full_like(f, z - h) for z in w], 2); i, l = f[:, :, None] + .008, e + .008
    v = np.maximum(np.minimum(np.maximum(i, l), 0) + np.hypot(np.maximum(i, 0), np.maximum(l, 0)) - .008, -(w[None, None, :] + .09)); return maglia("ghiera", v, (c[0] - q, c[1] - q, quota(*c) - .1), p, mat)
def liscio(pts, n=8):
    q = [pts[0]] + list(pts) + [pts[-1]]; r = []
    for i in range(1, len(q) - 2):
        for j in range(n): t = j / n; a, b, c, d_ = map(np.array, q[i - 1:i + 3]); r.append(tuple(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d_) * t * t + (3 * b - a - 3 * c + d_) * t ** 3)))
    return r + [pts[-1]]
def anelli(r0, r1, k, h, base, n=10):             # righe concentriche per il pollice
    return [(r0 + (r1 - r0) * i / (k * n), base((r0 + (r1 - r0) * i / (k * n))) + h * .5 * (1 - math.cos(2 * math.pi * i / n))) for i in range(k * n + 1)]
zs_, zc_ = quota(*SX), quota(*CX)
for c, r in ((SX, .2), (CX, .18)): tornio("fondo", c, quota(*c) - .15, [(r, 0), (.001, .002)], BUIO)
ghiera(SX, .172, .016, VIOLA2); ghiera(CX, .154, .014, VIOLA2)
tornio("cuffia", SX, zs_ - .1, liscio([(.16, 0), (.145, .03), (.11, .055), (.07, .075), (.05, .12), (.05, .18)]), GOMMA)
conca = lambda r: .152 - .018 * (1 - (r / .11) ** 2)
tornio("levetta", SX, zs_ - .022, liscio([(.05, .06), (.09, .072), (.126, .092), (.137, .112), (.134, .134), (.122, .148), (.112, .1525)]) + anelli(.108, .036, 4, .0065, conca) + liscio([(.032, .1375), (.02, .139), (.0008, .14)]), GOMMA)
tornio("cuffia C", CX, zc_ - .1, liscio([(.15, 0), (.142, .05), (.12, .085), (.09, .105), (.06, .13), (.05, .17)]), GIALLO)
tornio("leva C", CX, zc_ - .015, liscio([(.05, .05), (.08, .058), (.108, .076), (.117, .097), (.112, .12), (.096, .138), (.086, .143)]) + anelli(.082, .058, 1, .006, lambda r: .143) + liscio([(.054, .1435), (.03, .15), (.0008, .152)]), GIALLO)

# ── i grilletti dietro ──
def blocco(nome, pts, za, zb, sp, mat, p=.005, incl=(0, 0), sposta=(0, 0)):
    q = curva([F(*a) for a in pts], 10); q = q + np.array(sposta); lo, hi = q.min(0) - .04, q.max(0) + .04; u, v = np.arange(lo[0], hi[0], p, dtype=np.float32), np.arange(lo[1], hi[1], p, dtype=np.float32); w = np.arange(za - .1, zb + .1, p, dtype=np.float32); U, W = np.meshgrid(u, v, indexing="ij"); f = poligono(U, W, q)
    pi = incl[0] * (U - U.mean()) + incl[1] * (W - W.mean()); e = np.stack([np.abs(z - (za + zb) / 2 - pi) - (zb - za) / 2 for z in w], 2); i, l = f[:, :, None] + sp, e + sp
    return maglia(nome, np.minimum(np.maximum(i, l), 0) + np.hypot(np.maximum(i, 0), np.maximum(l, 0)) - sp, (lo[0], lo[1], za - .1), p, mat)
sin = [(52, 128), (57, 98), (72, 82), (96, 79), (117, 92), (120, 116), (90, 140)]; blocco("L", sin, -.3, .07, .07, GRIGIO, incl=(0, -.5), sposta=(0, .05)); blocco("R", [(448 - a, b) for a, b in sin], -.32, .02, .07, GRIGIO, incl=(0, -.5), sposta=(.03, .08))
blocco("Z", [(322, 100), (330, 84), (352, 83), (386, 97), (402, 112), (398, 126), (370, 122)], -.06, .075, .025, BLUZ, incl=(-.1, -.5), sposta=(-.01, -.012))

# ── le scritte stampate, appoggiate sulla superficie ──
def stampa(ob, sotto, mat, alza=.0012):
    bpy.context.view_layer.update(); dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(ob.evaluated_get(dg)); mw = ob.matrix_world.copy(); bpy.data.objects.remove(ob)
    import bmesh
    b = bmesh.new(); b.from_mesh(me); b.transform(mw); bmesh.ops.triangulate(b, faces=b.faces[:]); bmesh.ops.subdivide_edges(b, edges=b.edges[:], cuts=2, use_grid_fill=True); T_ = BVHTree.FromObject(sotto, dg)
    for v in b.verts:
        h = T_.ray_cast(Vector((v.co.x, v.co.y, 2)), Vector((0, 0, -1)))[0]
        if h: v.co.z = h.z + alza
    b.to_mesh(me); b.free(); me.materials.clear(); me.materials.append(mat); o = bpy.data.objects.new("stampa", me); S.collection.objects.link(o); me.polygons.foreach_set("use_smooth", [True] * len(me.polygons)); return o
def testo(s, x, y, g, spazio=1.):
    c = bpy.data.curves.new("t", "FONT"); c.body = s; c.size = g; c.align_x = c.align_y = "CENTER"; c.space_character = spazio; c.resolution_u = 6
    f = glob.glob(os.path.join(QUI, "../config/includes.chroot/usr/share/fonts/**/SpaceGrotesk.ttf"), recursive=True)
    if f: c.font = bpy.data.fonts.load(f[0], check_existing=True)
    c.offset = g * .012; o = bpy.data.objects.new("t", c); S.collection.objects.link(o); o.location = (x, y, 1); return o
def anello(x, y, r, w, giro=0, sch=1., n=96):
    v = []; c, s = math.cos(giro), math.sin(giro)
    for i in range(n):
        for q in (r - w, r + w): a, b = q * math.cos(2 * math.pi * i / n), q * sch * math.sin(2 * math.pi * i / n); v.append((x + a * c - b * s, y + a * s + b * c, 1))
    m = bpy.data.meshes.new("a"); m.from_pydata(v, [], [(2 * i, 2 * i + 1, (2 * i + 3) % (2 * n), (2 * i + 2) % (2 * n)) for i in range(n)]); o = bpy.data.objects.new("a", m); S.collection.objects.link(o); return o
def disco(x, y, r, n=48): m = bpy.data.meshes.new("d"); m.from_pydata([(x + r * math.cos(2 * math.pi * i / n), y + r * math.sin(2 * math.pi * i / n), 1) for i in range(n)], [], [tuple(range(n))]); o = bpy.data.objects.new("d", m); S.collection.objects.link(o); return o
if MODO == "icona": stampa(anello(0, .385, .062, .014), CORPO, STAMPA, .004); stampa(disco(.044, .429, .026), CORPO, ARANCIO, .007)
else: stampa(testo("ORBITA", .045, .405, .115, 1.12), CORPO, STAMPA); stampa(anello(-.265, .405, .033, .0065), CORPO, STAMPA); stampa(disco(-.243, .43, .0125), CORPO, ARANCIO, .002)
for k, s, g in (("a", "A", .1), ("b", "B", .062), ("x", "X", .062), ("y", "Y", .062)):
    m = {"a": plastica("la", "007A62", .4, 0, 0), "b": plastica("lb", "8E0F1B", .4, 0, 0)}.get(k, OMBRA); stampa(testo(s, *PEZZI[k][0], g), T[k], m, .0008)
for a in range(4):
    c, s = math.cos(a * math.pi / 2), math.sin(a * math.pi / 2); q = [(.105, 0), (.078, .017), (.078, -.017)]; m = bpy.data.meshes.new("f"); m.from_pydata([(DX[0] + u * c - w * s, DX[1] + u * s + w * c, 1) for u, w in q], [], [(0, 1, 2)]); o = bpy.data.objects.new("f", m); S.collection.objects.link(o); stampa(o, T["dir"], OMBRA, .0008)

# ── «icona»: la stessa forma con il materiale, la luce e la camera di tutti gli altri oggetti (app3d.py) ──
if MODO == "icona":
    import tempfile
    dg = bpy.context.evaluated_depsgraph_get(); pezzi = []
    for o in [o for o in S.collection.objects if o.type == "MESH"]:
        m = o.data.materials[0].name.split(".")[0]
        if m in ("lettere", "la", "lb"): continue
        me = bpy.data.meshes.new_from_object(o.evaluated_get(dg)); me.materials.clear(); me.name = "pz_" + m; me.transform(o.matrix_world); pezzi.append(me)
    f = os.path.join(tempfile.mkdtemp(), "pezzi.blend"); bpy.data.libraries.write(f, set(pezzi)); sys.argv = [sys.argv[0], "--", os.path.dirname(OUT)]
    K = {"__file__": os.path.join(QUI, "app3d.py"), "__name__": "app3d"}; exec(open(K["__file__"]).read().split("# ── oggetti ──")[0], K); K["camera"]()
    with bpy.data.libraries.load(f) as (da, a_): a_.meshes = [n for n in da.meshes if n.startswith("pz_")]
    COL = {"viola": "5A4BC4", "viola ghiera": "4336A0", "grigio": "D5E2F4", "levetta": "C3D2EA", "verde": "1FA36A", "rosso": "E2434A", "giallo": "FFB02E", "tasto z": "14286A", "dentro": "0C1B4A", "stampa": "F5F8FD", "pianeta": "FF8A1E"}
    fatti = {}
    with K["gira"](-14, -16, 0, .8, (0, -.03, 0)):
        for me in a_.meshes:
            n = me.name[3:].split(".")[0]; fatti[n] = fatti.get(n) or K["V"](COL[n]); me.materials.clear(); me.materials.append(fatti[n]); o = bpy.data.objects.new(n, me); bpy.context.collection.objects.link(o)
    s_ = bpy.context.scene; s_.cycles.samples = CAMP; s_.render.filepath = OUT; bpy.ops.render.render(write_still=True); print("FATTO"); sys.stdout.flush(); os._exit(0)

# ── scena ──
giu = min((v.co.z for v in CORPO.data.vertices)); radice = bpy.data.objects.new("radice", None); S.collection.objects.link(radice)
for o in list(S.collection.objects):
    if o is not radice: o.parent = radice
radice.rotation_euler = (math.radians(4), 0, math.radians(14))
bpy.context.view_layer.update(); basso = min((CORPO.matrix_world @ v.co).z for v in CORPO.data.vertices); radice.location.z = -basso
bpy.ops.mesh.primitive_plane_add(size=60, location=(0, 0, 0)); piano = bpy.context.object
if MODO == "icona": piano.is_shadow_catcher = True
else:
    m = bpy.data.materials.new("piano"); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = lin("E4E6EA"); b.inputs["Roughness"].default_value = .55; piano.data.materials.append(m)
C = bpy.data.cameras.new("c"); cam = bpy.data.objects.new("c", C); S.collection.objects.link(cam); S.camera = cam; C.lens = 100
el, az, dist = math.radians(60), math.radians(-90), 8.4; mira = Vector((0, -.05, .22)); cam.location = mira + Vector((math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el))) * dist; cam.rotation_euler = (mira - cam.location).to_track_quat("-Z", "Y").to_euler()
C.dof.use_dof = True; C.dof.focus_distance = dist - .25; C.dof.aperture_fstop = 5.6
def luce(pos, dim, w, col=(1, 1, 1), verso=(0, 0, .2)):
    l = bpy.data.lights.new("l", "AREA"); l.shape = "RECTANGLE"; l.size, l.size_y = dim; l.energy = w; l.color = col; o = bpy.data.objects.new("l", l); S.collection.objects.link(o); o.location = pos; o.rotation_euler = (Vector(verso) - o.location).to_track_quat("-Z", "Y").to_euler()
luce((-2.6, 2.6, 3.6), (2.2, 1.6), 265, (1, .94, .86)); luce((3.4, 1.2, 2.2), (.45, 2.6), 95, (.86, .92, 1)); luce((0, 4.2, 1.6), (4, .5), 60); luce((-.5, -4.5, 3), (4, 2), 20, (.92, .95, 1))
w = bpy.data.worlds.new("w"); S.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.75, .82, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .17
S.render.engine = "CYCLES"; pr = bpy.context.preferences.addons["cycles"].preferences
try: pr.compute_device_type = "METAL"; pr.get_devices(); [setattr(x, "use", True) for x in pr.devices]; S.cycles.device = "GPU"
except Exception as e: print("CPU", e)
S.cycles.samples = CAMP; S.cycles.use_denoising = True; S.cycles.max_bounces = 10; S.render.film_transparent = MODO == "icona"
S.render.resolution_x = LATO; S.render.resolution_y = LATO if MODO == "icona" else int(LATO * .8); S.render.image_settings.file_format = "PNG"; S.render.image_settings.color_mode = "RGBA"
S.view_settings.view_transform = "AgX"
try: S.view_settings.look = "AgX - Medium High Contrast"
except TypeError: pass
S.view_settings.exposure = .25; S.render.filepath = OUT; bpy.ops.render.render(write_still=True)
