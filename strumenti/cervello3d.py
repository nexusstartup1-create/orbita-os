"""L'anello di luce al centro del cervello di Mente: i raggi si piegano davvero (metrica di Schwarzschild) e il disco dietro si vede sopra e sotto.
  blender -b -P strumenti/cervello3d.py -- CARTELLA/anello.png        (fa anche le stelle; serve solo il numpy di Blender; disegno originale)
Fondo trasparente: si appoggia sul cielo dell'app e si ingrandisce con lei."""
import os, sys, numpy as np, bpy
OUT = sys.argv[sys.argv.index("--") + 1]; W, H = 1600, 1000; SS = 1
FOV = 27.0; D = 17.0; INC = np.radians(86.6)      # distanza in raggi dell'orizzonte, inclinazione dall'alto
y, x = np.mgrid[0:H, 0:W].astype(np.float32); s = FOV / W; px = (x - W / 2 + .5) * s; py = (H / 2 - y - .5) * s
cam = np.array([0, -np.sin(INC) * D, np.cos(INC) * D], np.float32); f = -cam / np.linalg.norm(cam); r = np.array([1, 0, 0], np.float32); u = np.cross(r, f)
d = f[None, None] * D + px[..., None] * r + py[..., None] * u; v = (d / np.linalg.norm(d, axis=-1, keepdims=True)).reshape(-1, 3).astype(np.float32)
p = np.broadcast_to(cam, v.shape).astype(np.float32).copy(); h2 = (np.cross(p, v) ** 2).sum(-1); luce = np.zeros(len(p), np.float32); vivo = np.ones(len(p), bool); buio = np.zeros(len(p), bool); passa = np.ones(len(p), np.float32)
IN, EST = 2.35, 7.2
def disco(q):
    R = np.hypot(q[:, 0], q[:, 1]); a = np.arctan2(q[:, 1], q[:, 0]); t = np.clip((R - IN) / (EST - IN), 0, 1)
    b = np.where((R > IN) & (R < EST), np.minimum(1, (R - IN) * 5) * (1 - t) ** 2.1 * (IN / np.maximum(R, .1)) ** 1.1, 0)
    return b * (1 + .05 * np.sin(R * 6 + a * 2)), b      # il gas è quasi liscio
for n in range(900):
    i = np.nonzero(vivo)[0]
    if not len(i): break
    P, V = p[i], v[i]; R = np.linalg.norm(P, axis=1); dt = np.clip(R * .035, .02, .45)[:, None]
    A = -1.5 * h2[i][:, None] * P / (R ** 5)[:, None]; V2 = V + A * dt; Q = P + V2 * dt
    c = np.nonzero((P[:, 2] > 0) != (Q[:, 2] > 0))[0]
    if len(c):
        k = (P[c, 2] / (P[c, 2] - Q[c, 2]))[:, None]; X = P[c] + (Q[c] - P[c]) * k; e, op = disco(X); j = i[c]; luce[j] += passa[j] * e * 2.6; passa[j] *= 1 - np.clip(op * .75, 0, .9)
    p[i], v[i] = Q, V2; R = np.linalg.norm(Q, axis=1); buio[i[R < 1.02]] = True; vivo[i[(R < 1.02) | (R > D * 1.35)]] = False
L = luce.reshape(H, W)
def sfoca(a, q):
    n = int(q * 3); k = np.exp(-.5 * (np.arange(-n, n + 1) / q) ** 2); k /= k.sum(); N = 2 ** int(np.ceil(np.log2(max(a.shape) + 2 * n + 1)))
    K = np.fft.rfft(k, N); 
    for ax in (0, 1): a = np.take(np.fft.irfft(np.fft.rfft(a, N, axis=ax) * (K[:, None] if ax == 0 else K[None]), N, axis=ax), np.arange(n, n + a.shape[ax]), axis=ax)
    return np.maximum(a, 0)
caldo = np.array([1.0, .88, .72]); bianco = np.array([1.0, .975, .93])
L = sfoca(L, 3.2) * .62 + sfoca(L, 9) * .5
alone = sfoca(L, 12) * .5 + sfoca(L, 30) * .62 + sfoca(L, 75) * .85 + sfoca(L, 150) * .95
C = 1 - np.exp(-(L[..., None] * 2.6 * bianco + alone[..., None] * .95 * caldo))      # dove c'è tanta luce diventa bianca, l'alone resta caldo
# bordo che svanisce: niente tagli dritti
gx = np.clip(np.minimum(x, W - 1 - x) / (W * .22), 0, 1); gy = np.clip(np.minimum(y, H - 1 - y) / (H * .22), 0, 1); g = (gx * gx * (3 - 2 * gx)) * (gy * gy * (3 - 2 * gy)); C = C * g[..., None]
A = np.clip(C.max(-1), 0, 1); RGB = np.where(A[..., None] > 1e-4, np.clip(C / np.maximum(C.max(-1, keepdims=True), 1e-4), 0, 1), 1)
rng = np.random.default_rng(3); A = np.clip(A + (rng.random(A.shape) - .5) / 255 * (A > .004), 0, 1)
im = bpy.data.images.new("o", W, H, alpha=True); im.alpha_mode = "STRAIGHT"; im.pixels.foreach_set(np.dstack([RGB, A])[::-1].astype(np.float32).ravel()); im.filepath_raw = OUT; im.file_format = "PNG"; im.save()
# le stelle: un nucleo bianco e un alone del suo colore, da ingrandire e rimpicciolire
n = 128; yy, xx = np.mgrid[0:n, 0:n]; rr = np.hypot(xx - n / 2 + .5, yy - n / 2 + .5) / (n / 2)
for nome, c in dict(bianca=(1, .97, .92), blu=(.52, .7, 1), celeste=(.6, .9, 1), arancio=(1, .68, .34), verde=(.55, 1, .74), viola=(.75, .62, 1), rosa=(1, .6, .76)).items():
    cuore = np.exp(-(rr / .085) ** 2); luce2 = .62 * np.exp(-(rr / .2) ** 2) + .2 * np.exp(-(rr / .45) ** 2); a = np.clip(cuore + luce2, 0, 1) * np.clip((1 - rr) * 4, 0, 1); k = np.clip(cuore * 1.3, 0, 1)[..., None]
    im = bpy.data.images.new("s", n, n, alpha=True); im.alpha_mode = "STRAIGHT"; im.pixels.foreach_set(np.dstack([k + (1 - k) * (np.array(c) * .72 + .28), a])[::-1].astype(np.float32).ravel()); im.filepath_raw = os.path.join(os.path.dirname(OUT), f"stella-{nome}.png"); im.file_format = "PNG"; im.save()
