"""I tre sfondi di vetro di Orbita: i bordi di due mondi che si incrociano, calcolati punto per punto.
   1 lama, 2 incontro, 3 orizzonti; giorno e notte.
   python sfondi-vetro.py CARTELLA [LARGHEZZA=3840] [1 2 3]
   Servono numpy (va bene il Python dentro Blender) e cjpeg di libjpeg-turbo. Un minuto circa per coppia, a 4K.
   Le tabelle del JPEG sono su misura: precise nelle sfumature lente (anche di colore), larghe nel rumore fine. Quelle normali cancellano la grana e fanno tornare i gradini."""
import sys, os, subprocess
import numpy as np
OUT, LATO = sys.argv[1], int((sys.argv + ["3840"])[2]); QUALI = [int(x) for x in sys.argv[3:]] or [1, 2, 3]
col = lambda h: np.array([int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)], np.float32)
def liscio(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
_T = {}
def rampa(x, tappe):
    """Sfumatura continua fra più colori: tabella interpolata e poi ammorbidita, così non si vedono i passaggi."""
    if tappe not in _T:
        a, b = tappe[0][0], tappe[-1][0]; m = (b - a) * .25; g = np.linspace(a - m, b + m, 3000); C = np.stack([np.interp(g, [t[0] for t in tappe], [col(t[1])[i] for t in tappe]) for i in range(3)], -1)
        k = np.exp(-np.linspace(-3, 3, 361) ** 2 / 2); k /= k.sum(); C = np.stack([np.convolve(np.pad(C[:, i], 180, mode="edge"), k, "valid") for i in range(3)], -1); _T[tappe] = (g[0], g[-1], C.astype(np.float32))
    a, b, C = _T[tappe]; p = np.clip((np.asarray(x) - a) / (b - a), 0, 1) * (len(C) - 1.001); i = p.astype(np.int32); f = (p - i)[..., None]; return C[i] * (1 - f) + C[i + 1] * f
NOMI = {1: "lama", 2: "incontro", 3: "orizzonti"}
vers = lambda g: np.array((np.cos(np.radians(g)), np.sin(np.radians(g))), np.float32)
def copri(c, h, k): k = np.clip(k, 0, 1)[..., None]; return c * (1 - k) + col(h) * k

class Lente:
    """Un disco enorme di vetro spesso: bordo tondo, corpo satinato."""
    def __init__(s, c, R, corpo, bordo, prof, luce, pieno, scorre=(0, 0), largo=20): s.largo = largo; s.c, s.R, s.corpo, s.w, s.prof, s.luce, s.pieno, s.scorre = np.array(c, np.float32), R, corpo, bordo, prof, luce, pieno, scorre
    def dentro(s, p): v = p - s.c; r = np.linalg.norm(v, axis=-1); return s.R - r, v / np.maximum(r, 1e-6)[..., None]

def vedi(p, strati, fondo, N, px, lama, vero=None):
    """vero = il punto non rifratto: il bordo di un vetro visto attraverso un altro resta dov'e', altrimenti si vedrebbe due volte."""
    if not strati: return fondo(p)
    L, sotto = strati[-1], strati[:-1]; d, n = L.dentro(p if vero is None else vero); D = np.maximum(d, 0); lit = np.clip((n @ vers(L.luce)) * .5 + .5, 0, 1); an = np.degrees(np.arccos(np.clip(n @ vers(L.luce), -1, 1))); fin = np.exp(-(an / L.largo) ** 2)      # il riflesso nasce e muore lungo la curva
    fuori = vedi(p, sotto, fondo, N, px, lama); e = np.maximum(-d, 0)
    # ombra larga che stacca la lente da quello che ha dietro, più chiara dove passa la luce
    fuori = copri(fuori, "01061C" if N else "2C93F2", (np.exp(-(e / .055)) * .42 + np.exp(-(e / .012)) * .20) * (1 - .55 * lit) * (1 if N else .55))
    if d.max() < -px: return fuori
    s = np.clip(1 - D / L.w, 0, 1)                                          # 1 sull'orlo, 0 dove finisce la curva del bordo
    q = p - n * (s ** 2.4 * L.w * 2.3)[..., None]; dietro = vedi(q, sotto, fondo, N, px, lama, p)
    x = D / L.prof + L.scorre[1] * ((p - L.c) @ vers(L.scorre[0])) / L.R; corpo = rampa(x, L.corpo)
    a = L.pieno * (.30 + .70 * liscio(0, 1.6, D / L.w)); c = dietro * (1 - a[..., None]) + corpo * a[..., None]
    if sotto:
        # l'incursione: dove i due vetri si sommano la luce si concentra in una lama, accesa su un orlo e sfumata verso l'altro
        db, nb = sotto[-1].dentro(p); inc = np.clip(db / px + .5, 0, 1); B = np.maximum(db, 0); C, dirz, lung, lar, vigore = lama; tq = np.abs((p - np.array(C)) @ vers(dirz)) / lung; cala = np.exp(-(tq ** 2.2))
        c = copri(c, "2F8BFF" if N else "0F74F5", inc * .55 * np.exp(-(B / (lar * 4.5)))); c = copri(c, "8CCBFF" if N else "A9DBFF", inc * cala * .85 * np.exp(-(B / (lar * 1.5)) ** 1.1) * vigore); c = copri(c, "FFFFFF", inc * cala * np.exp(-(B / (lar * .55)) ** 1.25) * vigore)
        c = copri(c, "FFFFFF", inc * np.exp(-(B / .0013) ** 1.5) * .9)
    # il bordo: fascia scura rifratta, riflesso grande e morbido, filo di luce netto
    c = copri(c, "03103F" if N else "1F86F0", liscio(.35, .80, s) * liscio(1.02, .86, s) * (.62 if N else .38) * (1 - .45 * lit))
    c = copri(c, "FFFFFF" if not N else "CFE7FF", np.exp(-((s - .47) / (.055 + .15 * fin)) ** 2) * fin * (.95 if N else 1)); c = copri(c, "6FB6FF" if N else "D8EEFF", np.exp(-(D / (L.w * 2.4)) ** 1.25) * (.10 + .55 * fin))
    c = copri(c, "5FA8FF" if N else "FFFFFF", np.exp(-((s - .30) / .10) ** 2) * (1 - lit) ** 3 * .30)
    c = copri(c, "FFFFFF", np.exp(-(D / .0011) ** 1.6) * (.30 + .70 * fin))
    m = np.clip(d / px + .5, 0, 1)[..., None]; return fuori * (1 - m) + c * m

NA = ((-.1, "3E9BFF"), (.08, "1668EC"), (.35, "0B3FB8"), (.75, "061F6C"), (1.2, "020B30")); NB = ((-.1, "79BEFF"), (.10, "2F86FA"), (.40, "1352D2"), (.80, "0A2F8E"), (1.25, "04124A"))
GA = ((-.1, "8FD0FF"), (.08, "3C9DFF"), (.35, "0F6FF2"), (.75, "0752D0"), (1.2, "053EA8")); GB = ((-.1, "DDF2FF"), (.10, "93D0FF"), (.42, "44A0FB"), (.85, "1A7BF0"), (1.3, "0C62DA"))
FN = ((0, "0C3FAE"), (.35, "06226E"), (.75, "020A2A"), (1, "010619")); FG = ((0, "7CC2FF"), (.35, "C2E3FF"), (.75, "EAF6FF"), (1, "FFFFFF"))

def scena(q, n):
    ga, gb, f = (NA, NB, FN) if n else (GA, GB, FG)
    if q == 1:      # due mondi, uno per lato: la lama scende al centro
        ax = vers(16); C = np.array((.135, -.02)); A = Lente(C - ax * .74, .80, ga, .070, .46, 27, .94, (-50, .16), 13); B = Lente(C + ax * .62, .665, gb, .062, .44, 163, .80, (60, -.14), 15); return [A, B], (lambda p: rampa((p[..., 1] + .28) * 1.6 + p[..., 0] * .1, f)), (tuple(C), 106, .27, .030, 1)
    if q == 2:      # un orizzonte dal basso, un mondo che scende dall'alto a destra
        ax = vers(64); C = np.array((.150, -.065)); A = Lente(C + ax * .56, .600, gb, .070, .46, 212, .90, (-30, .12), 22); B = Lente(C - ax * 1.20, 1.245, ga, .064, .38, 86, .84, (-20, .10), 11); return [A, B], (lambda p: rampa((p[..., 1] + .28) * 1.1 - p[..., 0] * .45 + .22, f)), (tuple(C), 154, .30, .026, 1)
    # due orizzonti che salgono dal basso e si attraversano: sopra resta tutto vuoto
    C = np.array((.105, -.050)); A = Lente((-.46, -1.00), 1.105, ga, .066, .40, 74, .94, (-10, .10), 12); B = Lente((.72, -.80), .970, gb, .066, .42, 121, .78, (200, .10), 12); return [A, B], (lambda p: rampa((p[..., 1] + .28) * 1.55 + .10, f)), ((.105, -.03), 100, .30, .042, 1)

def scrivi(b, percorso):
    """JPEG con tabelle proprie: luce circa qualita' 95, colore esatto nelle frequenze basse e quasi muto in quelle alte."""
    luce = [16,11,10,16,24,40,51,61,12,12,14,19,26,58,60,55,14,13,16,24,40,57,69,56,14,17,22,29,51,87,80,62,18,22,37,56,68,109,103,77,24,35,55,64,81,104,113,92,49,64,78,87,103,121,120,101,72,92,95,98,112,100,103,99]
    y = [1 if i % 8 + i // 8 < 2 else max(1, round(v * float(os.environ.get("LUCE", .12)))) for i, v in enumerate(luce)]; c = [1 if i % 8 + i // 8 < 2 else (4 if i % 8 + i // 8 < 4 else 16) for i in range(64)]
    t = percorso + ".tab"; open(t, "w").write(" ".join(map(str, y)) + "\n" + " ".join(map(str, c)) + "\n")
    subprocess.run(["cjpeg", "-quality", "50", "-qtables", t, "-qslots", "0,1", "-sample", "1x1", "-optimize", "-progressive", "-outfile", percorso], input=b"P6 %d %d 255\n" % (b.shape[1], b.shape[0]) + b.tobytes(), check=True); os.remove(t)

if __name__ == "__main__":
    H = LATO * 9 // 16
    for q in QUALI:
        for n, nome in enumerate(("giorno", "notte")):
            righe = []
            for y0 in range(0, H, 120):
                y1 = min(H, y0 + 120); acc = 0
                for ox, oy in ((.25, .125), (.75, .375), (.25, .625), (.75, .875)):
                    X, Y = np.meshgrid((np.arange(LATO) + ox) / LATO - .5, (H / 2 - (np.arange(y0, y1) + oy)) / LATO); st, fo, la = scena(q, n); acc = acc + vedi(np.stack((X, Y), -1).astype(np.float32), st, fo, n, 1 / LATO, la)
                righe.append(acc / 4)
            c = np.clip(np.concatenate(righe), 0, 1); c[..., 1] = np.maximum(c[..., 1], c[..., 0] + .33 * (c[..., 2] - c[..., 0])); g = np.random.default_rng(7); r = (g.random(c.shape[:2] + (1,)) - g.random(c.shape[:2] + (1,))) * 1.8
            assert np.isfinite(c).all(); b = np.clip(np.round(c * 255 + r), 0, 255).astype(np.uint8); scrivi(b, os.path.join(OUT, f"{NOMI[q]}-{nome}.jpg"))
