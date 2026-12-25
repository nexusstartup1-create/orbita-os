"""Le animazioni del README, fatte con il motore vero del comando «pianeta».   python strumenti/vetrina.py CARTELLA [apertura|scene]   (servono Pillow e img2webp)"""
import importlib.machinery, importlib.util, math, os, subprocess, sys, tempfile
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont
sys.dont_write_bytecode = True
Q = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(Q, "../config/includes.chroot"); F = R + "/usr/share/fonts/truetype/orbita-bundled/"
l = importlib.machinery.SourceFileLoader("pianeta", R + "/usr/local/bin/pianeta"); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("pianeta", l)); l.exec_module(m)
CW, CH = 9, 18; m.CELLA = CH / CW; NERO = (2, 3, 10)
mono = ImageFont.truetype(F + "RobotoMono-500.ttf", 15); _g = {}


def rgb(c): return tuple(int(x) for x in c.split(";"))


def segno(c):
    if c not in _g: i = Image.new("L", (CW, CH)); ImageDraw.Draw(i).text((0, -2), c, font=mono, fill=255); _g[c] = i
    return _g[c]


def disegna(g):
    o = Image.new("RGB", (len(g[0]) * CW, len(g) * CH), NERO); d = ImageDraw.Draw(o)
    for y, r in enumerate(g):
        for x, (c, fg, bg) in enumerate(r):
            if bg: d.rectangle((x * CW, y * CH, x * CW + CW - 1, y * CH + CH - 1), fill=rgb(bg))
            if c != " " and fg: o.paste(rgb(fg), (x * CW, y * CH), segno(c))
    return o


def nome(testo, righe):
    """il nome scritto coi caratteri: ogni cella prende il segno che le somiglia di più"""
    f = ImageFont.truetype(F + "orbita/SpaceGrotesk.ttf", righe * CH * 1.32); f.set_variation_by_axes([700]); b = f.getbbox(testo)
    w = math.ceil((b[2] - b[0]) / CW) + 1; i = Image.new("L", (w * CW, righe * CH)); ImageDraw.Draw(i).text((-b[0], (righe * CH - b[3] + b[1]) // 2 - b[1]), testo, font=f, fill=255)
    px = i.load(); out = []
    for y in range(righe):
        r = []
        for x in range(w):
            q = [sum(px[x * CW + a, y * CH + e] for a in range(ax, ax + CW // 2) for e in range(ey, ey + CH // 3)) / (255 * (CW // 2) * (CH // 3)) for ey in (0, 6, 12) for ax in (0, CW // 2 + 1)]
            p = sum(q) / 6
            r.append("@" if p > .93 else "#" if p > .75 else " " if p < .06 else min("""_.,-'"`/\\|()=+*%;:""", key=lambda c: sum((u - v) ** 2 for u, v in zip(q, forma(c)))))
        out.append(r)
    return out


_f = {}
def forma(c):
    if c not in _f:
        px = segno(c).load(); _f[c] = [min(1, 2.6 * sum(px[a, e] for a in range(ax, ax + CW // 2) for e in range(ey, ey + CH // 3)) / (255 * (CW // 2) * (CH // 3))) for ey in (0, 6, 12) for ax in (0, CW // 2 + 1)]
    return _f[c]


def finestra(i, titolo, bordo=34):
    """la finestra del terminale, con i tre tastini di Orbita"""
    w, h = i.width, i.height + bordo; k = 3; o = Image.new("RGB", (w, h), (11, 16, 40)); o.paste(i, (0, bordo)); s = Image.new("RGB", (w * k, bordo * k), (11, 16, 40)); d = ImageDraw.Draw(s)
    for n, c in enumerate(((255, 95, 87), (255, 170, 60), (60, 140, 255))): d.ellipse(((18 + n * 22) * k, 11 * k, (30 + n * 22) * k, 23 * k), fill=c)
    o.paste(s.resize((w, bordo), Image.LANCZOS), (0, 0)); ImageDraw.Draw(o).text((w // 2, bordo // 2), titolo, font=ImageFont.truetype(F + "RobotoMono-400.ttf", 13), fill=(130, 145, 190), anchor="mm")
    z = Image.new("L", (w * 2, h * 2)); ImageDraw.Draw(z).rounded_rectangle((0, 0, w * 2 - 1, h * 2 - 1), 32, fill=255); o.putalpha(z.resize((w, h), Image.LANCZOS)); return o


W, H = 132, 36
def apertura(a):
    n, tot, dur, cart = a; t = n / tot * dur; m.VISTA.update(scena=0, zoom=1.0, x=0, y=0)
    g = [list(r) for r in m.scene(W, H, t + 30 * dur, cx=101, riempi=True)]
    lume = (n / tot * 2 % 1) * 1.8 - .4
    for k, (testo, y0) in enumerate((("orbita", 9), ("os", 18))):
        L = nome(testo, 8)
        for y, r in enumerate(L):
            for x, c in enumerate(r):
                sotto = g[y0 + y][5 + x][2]
                if c == " " or sotto and sum(rgb(sotto)) > 150: continue      # il pianeta ci passa davanti
                u = (x + k * 6) / 58; b = max(0, 1 - abs(u + y * .02 - lume) * 6); j = [int(p + (q - p) * min(1, y / 8 + k * .25)) for p, q in zip((244, 248, 255), (90, 150, 255))]
                g[y0 + y][5 + x] = (c, ";".join(str(int(p + (255 - p) * b)) for p in j), sotto)
    def scrivi(x, y, s, c):
        for i, ch in enumerate(s): g[y][x + i] = (ch, c, g[y][x + i][2])
    scrivi(5, 28, "A whole Linux desktop, in its own little orbit.", "170;190;235"); scrivi(5, 31, ">", "255;160;60"); scrivi(7, 31, "orbita", "235;241;255")
    if int(t * 2) % 2 == 0: g[31][14] = (" ", None, "255;160;60")
    finestra(disegna(g), "orbita@home: ~").save(f"{cart}/{n:04}.png", compress_level=1)


def scene(a):
    n, tot, dur, cart = a; o = Image.new("RGBA", (1200, 760), (0, 0, 0, 0))
    for k, nm in enumerate(("transit", "sunrise from orbit", "the ringed giant", "one step from the star")):
        m.VISTA.update(scena=k, zoom=1.0, x=0, y=0); d = 18 if k == 0 else 12
        i = finestra(disegna(m.scene(112, 32, n / tot * d + (30.45 if k == 1 else 30) * d, riempi=True)), nm, 44).resize((594, 366), Image.LANCZOS); o.paste(i, (k % 2 * 606, k // 2 * 380))
    o.save(f"{cart}/{n:04}.png", compress_level=1)


if __name__ == "__main__":
    out = sys.argv[1]; quali = sys.argv[2:] or ["apertura", "scene"]; PROVA = os.environ.get("PROVA")
    for f, tot, dur, qual in ((apertura, 180, 18, 42), (scene, 96, 12, 40)):
        if f.__name__ not in quali: continue
        with tempfile.TemporaryDirectory() as c, ProcessPoolExecutor(8) as p:
            L = [int(x) for x in PROVA.split(",")] if PROVA else range(tot); list(p.map(f, [(n, tot, dur, c) for n in L], chunksize=1 if PROVA else 6))
            if PROVA: [os.replace(f"{c}/{n:04}.png", f"{out}/{f.__name__}-{n}.png") for n in L]; continue
            subprocess.run(["img2webp", "-loop", "0", "-min_size", "-lossy", "-q", str(qual), "-m", "4", "-d", str(round(dur / tot * 1000)), *[f"{c}/{n:04}.png" for n in L], "-o", f"{out}/{f.__name__}.webp"], check=True, stdout=subprocess.DEVNULL)
            print(f.__name__, os.path.getsize(f"{out}/{f.__name__}.webp") // 1024, "KB")
