"""Geometria per i simboli: percorsi SVG ↔ QPainterPath, tratti che diventano forme, unioni e ritagli (servono PySide6 e Pillow)."""
import math, re
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QTransform
from PIL import Image, ImageChops
K = 64                                      # si lavora in grande: i ritagli di Qt sono precisi solo così


def _arco(p, x0, y0, rx, ry, rot, big, sw, x, y):
    if (x0, y0) == (x, y) or not rx or not ry: return p.lineTo(x, y)
    f = math.radians(rot); c, s = math.cos(f), math.sin(f); dx, dy = (x0 - x) / 2, (y0 - y) / 2; a, b = c * dx + s * dy, -s * dx + c * dy
    l = a * a / rx / rx + b * b / ry / ry
    if l > 1: rx *= math.sqrt(l); ry *= math.sqrt(l)
    q = max(0, (rx * rx * ry * ry - rx * rx * b * b - ry * ry * a * a) / (rx * rx * b * b + ry * ry * a * a)); k = math.sqrt(q) * (-1 if big == sw else 1)
    u, v = k * rx * b / ry, -k * ry * a / rx; cx, cy = c * u - s * v + (x0 + x) / 2, s * u + c * v + (y0 + y) / 2
    t0 = math.atan2((b - v) / ry, (a - u) / rx); d = math.atan2((-b - v) / ry, (-a - u) / rx) - t0
    if sw and d < 0: d += math.tau
    if not sw and d > 0: d -= math.tau
    n = max(1, math.ceil(abs(d) / (math.pi / 4) - 1e-6)); e = d / n; h = 4 / 3 * math.tan(e / 4)
    P = lambda m, w: QPointF(cx + rx * m * c - ry * w * s, cy + rx * m * s + ry * w * c)
    for i in range(n):
        t = t0 + i * e; w = t + e; p.cubicTo(P(math.cos(t) - h * math.sin(t), math.sin(t) + h * math.cos(t)), P(math.cos(w) + h * math.sin(w), math.sin(w) - h * math.cos(w)), P(math.cos(w), math.sin(w)))


def leggi(d):
    p = QPainterPath(); p.setFillRule(Qt.FillRule.WindingFill); x = y = sx = sy = 0.0; ult = None
    for cmd, resto in re.findall(r"([MmLlHhVvCcSsQqAaZz])([^MmLlHhVvCcSsQqAaZz]*)", d):
        C = cmd.upper(); rel = cmd.islower()
        if C == "Z": p.closeSubpath(); x, y = sx, sy; ult = None; continue
        if C == "A":
            n = []
            for m in re.finditer(r"[\s,]*(-?[\d.]+(?:e-?\d+)?|-?\.\d+)[\s,]*(-?\d*\.?\d+)[\s,]*(-?\d*\.?\d+)[\s,]*([01])[\s,]*([01])[\s,]*(-?\d*\.?\d+)[\s,]*(-?\d*\.?\d+)", resto): n += [float(v) for v in m.groups()]
        else: n = [float(v) for v in re.findall(r"-?(?:\d+\.\d*|\.\d+|\d+)", resto)]
        k = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "A": 7}[C]
        for i in range(0, len(n) - k + 1, k):
            v = n[i:i + k]; ox, oy = (x, y) if rel else (0, 0)
            if C == "M":
                x, y = ox + v[0], oy + v[1]
                if i == 0: p.moveTo(x, y); sx, sy = x, y
                else: p.lineTo(x, y)
            elif C == "L": x, y = ox + v[0], oy + v[1]; p.lineTo(x, y)
            elif C == "H": x = ox + v[0]; p.lineTo(x, y)
            elif C == "V": y = oy + v[0]; p.lineTo(x, y)
            elif C in "CS":
                if C == "S": v = [*( (2 * x - ult[0] - ox, 2 * y - ult[1] - oy) if ult else (x - ox, y - oy)), *v]
                p.cubicTo(ox + v[0], oy + v[1], ox + v[2], oy + v[3], ox + v[4], oy + v[5]); ult = (ox + v[2], oy + v[3]); x, y = ox + v[4], oy + v[5]; continue
            elif C == "Q": p.quadTo(ox + v[0], oy + v[1], ox + v[2], oy + v[3]); x, y = ox + v[2], oy + v[3]
            elif C == "A": nx, ny = ox + v[5], oy + v[6]; _arco(p, x, y, abs(v[0]), abs(v[1]), v[2], v[3] == 1, v[4] == 1, nx, ny); x, y = nx, ny
            ult = None
    r = QTransform.fromScale(K, K).map(p); r.setFillRule(Qt.FillRule.WindingFill); return r


# I ritagli si fanno in grande sui punti (le operazioni di Qt sui percorsi si piantano): una maschera 0–1 per forma,
# poi si ricalca il bordo a metà grigio, che è preciso a meno di un centesimo di unità.
G = 24; LATO = 26 * G                       # punti per unità; il quadro va da −1 a 25


def maschera(p, w=0.0):
    """la forma piena (w = 0) o il suo tratto largo w"""
    im = QImage(LATO, LATO, QImage.Format.Format_Grayscale8); im.fill(0); g = QPainter(im); g.setRenderHint(QPainter.RenderHint.Antialiasing)
    g.scale(G / K, G / K); g.translate(K, K); b = QColor("white")
    if w: g.setPen(QPen(b, w * K, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)); g.setBrush(Qt.BrushStyle.NoBrush)
    else: g.setPen(Qt.PenStyle.NoPen); g.setBrush(b)
    g.drawPath(p); g.end(); return Image.frombuffer("L", (LATO, LATO), bytes(im.constBits()), "raw", "L", im.bytesPerLine(), 1)


su = ImageChops.lighter
def giu(a, b): return ImageChops.darker(a, ImageChops.invert(b))


def _semplice(q, tol):
    """Douglas–Peucker su un giro chiuso"""
    if len(q) < 8: return q
    j = max(range(len(q)), key=lambda i: (q[i][0] - q[0][0]) ** 2 + (q[i][1] - q[0][1]) ** 2); tieni = {0, j}; pila = [(0, j), (j, len(q))]; c = q + q[:1]
    while pila:
        a, b = pila.pop()
        if b - a < 2: continue
        vx, vy = c[b][0] - c[a][0], c[b][1] - c[a][1]; l = math.hypot(vx, vy) or 1e-9
        d, k = max((abs((c[i][0] - c[a][0]) * vy - (c[i][1] - c[a][1]) * vx) / l, i) for i in range(a + 1, b))
        if d > tol: tieni.add(k % len(q)); pila += [(a, k), (k, b)]
    return [q[i] for i in sorted(tieni)]


CASI = {1: [("B", "L")], 2: [("R", "B")], 3: [("R", "L")], 4: [("T", "R")], 5: [("T", "L"), ("B", "R")], 6: [("T", "B")], 7: [("T", "L")], 8: [("L", "T")], 9: [("B", "T")], 10: [("L", "B"), ("R", "T")], 11: [("R", "T")], 12: [("L", "R")], 13: [("B", "R")], 14: [("L", "B")]}


def scrivi(m, tol=.012):
    d = m.tobytes(); L = LATO; lati = {}; f = lambda a, b: (127.5 - a) / (b - a)
    for y in range(L - 1):
        r, s = d[y * L:(y + 1) * L], d[(y + 1) * L:(y + 2) * L]
        if (max(r) < 128 and max(s) < 128) or (min(r) > 127 and min(s) > 127): continue
        for x in range(L - 1):
            a, b, e, c = r[x], r[x + 1], s[x], s[x + 1]                 # c in basso a destra, e in basso a sinistra
            n = (a > 127) * 8 + (b > 127) * 4 + (c > 127) * 2 + (e > 127)
            if n in (0, 15): continue
            P = {"T": (("o", y, x), lambda: (x + f(a, b), y)), "R": (("v", y, x + 1), lambda: (x + 1, y + f(b, c))), "B": (("o", y + 1, x), lambda: (x + f(e, c), y + 1)), "L": (("v", y, x), lambda: (x, y + f(a, e)))}
            for u, w in CASI[n]: lati[P[u][0]] = (P[w][0], P[u][1]())
    o = ""; t = lambda z: "0" if abs(z) < .005 else f"{z:.2f}".rstrip("0").rstrip(".")
    while lati:
        k = next(iter(lati)); q = []
        while k in lati: k, p = lati.pop(k); q.append(((p[0] + .5) / G - 1, (p[1] + .5) / G - 1))
        if len(q) < 10: continue
        q = [((q[i - 1][0] + q[i][0] + q[(i + 1) % len(q)][0]) / 3, (q[i - 1][1] + q[i][1] + q[(i + 1) % len(q)][1]) / 3) for i in range(len(q))]
        o += "M" + "L".join(f"{t(x)} {t(y)}" for x, y in _semplice(q, tol)) + "z"
    return o
