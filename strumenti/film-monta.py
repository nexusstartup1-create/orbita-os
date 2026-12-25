"""Monta i filmati girati da film-stella.py: bagliore dell'obiettivo, sviluppo, giunta invisibile fra fine e inizio, colori ridotti.
  Blender -b -P strumenti/film-monta.py -- CARTELLA USCITA [prova]      prova: solo una PNG per ogni fotogramma trovato
Il file: testata JSON su una riga, poi lzma con, per ogni fotogramma, la luce (L×H, 0 = trasparente) e la tinta (L/2×H/2, indice nella tavolozza)."""
import glob, json, lzma, os, re, sys
import numpy as np
import bpy
A = sys.argv[sys.argv.index("--") + 1:]; DA, OUT = A[0], A[1]; PROVA = len(A) > 2; INCROCIO = 20; os.makedirs(OUT, exist_ok=True)
ESP = {"orbita": 1.0, "alba": 1.0, "anelli": 1.0, "fuoco": 0.9}; ALONE = {"orbita": 1.0, "alba": 2.4, "anelli": 0.35, "fuoco": 1.0}
def sfoca(a, r):
    """gaussiana per righe e colonne"""
    k = np.exp(-0.5 * (np.arange(-int(r * 3), int(r * 3) + 1) / r) ** 2); k /= k.sum(); n = len(k) // 2
    for ax in (0, 1):
        p = np.pad(a, [(n, n) if i == ax else (0, 0) for i in range(3)], mode="constant"); a = np.apply_along_axis(lambda v: np.convolve(v, k, "valid"), ax, p)
    return a
def picc(a, n): h, w = a.shape[0] // n * n, a.shape[1] // n * n; return a[:h, :w].reshape(h // n, n, w // n, n, -1).mean((1, 3))
def grand(a, n, sh):
    y = np.clip((np.arange(sh[0]) + 0.5) / n - 0.5, 0, a.shape[0] - 1); x = np.clip((np.arange(sh[1]) + 0.5) / n - 0.5, 0, a.shape[1] - 1); i, j = y.astype(int), x.astype(int); u, v = (y - i)[:, None, None], (x - j)[None, :, None]; i2, j2 = np.minimum(i + 1, a.shape[0] - 1), np.minimum(j + 1, a.shape[1] - 1)
    return (a[i][:, j] * (1 - v) + a[i][:, j2] * v) * (1 - u) + (a[i2][:, j] * (1 - v) + a[i2][:, j2] * v) * u
def sviluppa(a, scena):
    c, al = a[..., :3].astype(np.float32) * ESP[scena], a[..., 3].astype(np.float32); c = c * (0.42 + 0.58 * al.clip(0, 1))[..., None]; forte = np.minimum(c, 12.0); k = ALONE[scena]
    p2, p8 = picc(np.maximum(forte - 0.7, 0), 2), picc(np.maximum(forte - 0.7, 0), 8)
    c = c + k * (0.10 * grand(sfoca(p2, 2.0), 2, c.shape) + 0.10 * grand(sfoca(p8, 2.2), 8, c.shape) + 0.055 * grand(sfoca(p8, 6.0), 8, c.shape) * np.array([1.0, 0.75, 0.7]))
    x = c * 0.72; x = x * (2.51 * x + 0.03) / (x * (2.43 * x + 0.59) + 0.14); x = np.clip(x, 0, 1) ** (1 / 2.2)                 # la curva di una pellicola
    h, w = al.shape; yy, xx = np.mgrid[0:h, 0:w]; b = np.minimum(np.minimum(xx, w - 1 - xx) / 44, np.minimum(yy, h - 1 - yy) / 26).clip(0, 1); b = b * b * (3 - 2 * b)      # il bagliore finisce prima dell'orlo
    solido = al > 0.6
    if scena != "orbita": return x, solido                       # le altre riempiono sempre tutto lo schermo
    x = np.where(solido[..., None], x, x * b[..., None]); return x, solido
scene = {}
for f in sorted(glob.glob(DA + "/*-[0-9]*.npy")): scene.setdefault(re.match(r"(\w+)-", os.path.basename(f))[1], []).append(f)
def png(x, f):
    h, w = x.shape[:2]; im = bpy.data.images.new("x", w, h); im.colorspace_settings.name = "sRGB"; im.pixels.foreach_set(np.dstack([x, np.ones((h, w), np.float32)])[::-1].astype(np.float32).ravel()); im.filepath_raw = f; im.file_format = "PNG"; im.save(); bpy.data.images.remove(im)
for nome, F in scene.items():
    if PROVA:
        for f in F: png(sviluppa(np.load(f), nome)[0], f"{OUT}/{os.path.basename(f)[:-4]}.png")
        continue
    X, SO = zip(*(sviluppa(np.load(f), nome) for f in F)); N = len(X) - INCROCIO; X = list(X); SO = list(SO)
    for i in range(INCROCIO): q = (i + 0.5) / INCROCIO; X[i] = X[i] * q + X[N + i] * (1 - q); SO[i] = SO[i] | SO[N + i] if q < 0.5 else SO[i]
    X, SO = X[:N], SO[:N]
    # la tavolozza: 63 tinte alla massima luminosità, scelte raggruppando i colori veri
    cam = np.concatenate([picc(x, 4).reshape(-1, 3) for x in X[::6]]); v = cam.max(1); cam = cam[v > 0.06] / v[v > 0.06][:, None]; rng = np.random.default_rng(1); cam = cam[rng.choice(len(cam), min(len(cam), 30000), False)]; C = cam[rng.choice(len(cam), 63, False)]
    for _ in range(14):
        d = ((cam[:, None] - C[None]) ** 2).sum(2).argmin(1); C = np.array([cam[d == i].mean(0) if (d == i).any() else cam[rng.integers(len(cam))] for i in range(63)])
    C = C[np.argsort(C[:, 2] - C[:, 0])]; dati = {1: bytearray(), 2: bytearray(), 3: bytearray()}
    for x, so in zip(X, SO):
        for n in (1, 2, 3):
            y, z = (x, so) if n == 1 else (picc(x, n), picc(so[..., None].astype(np.float32), n)[..., 0] > 0.5); l = np.round(y.max(2) * 63).astype(np.uint8); l = np.where(z, np.maximum(l, 1), np.where(l == 1, 0, l))       # 1 vuol dire «nero pieno»: copre le stelle
            t = picc(y, 2); t = t / np.maximum(t.max(2, keepdims=True), 1e-4); t = ((t.reshape(-1, 1, 3) - C[None]) ** 2).sum(2).argmin(1).astype(np.uint8); dati[n] += l.tobytes() + t.tobytes()
    h, w = X[0].shape[:2]
    for n, su in ((1, "grande"), (2, "medio"), (3, "piccolo")):
        t = json.dumps({"l": w // n, "h": h // n, "n": N, "fps": 20, "tinte": [[round(float(q) * 255) for q in c] for c in C]}).encode() + b"\n"; z = lzma.compress(bytes(dati[n]), format=lzma.FORMAT_XZ, preset=6, filters=None); open(f"{OUT}/{nome}-{su}.film", "wb").write(t + z); print(nome, su, len(z) // 1024, "KB")
