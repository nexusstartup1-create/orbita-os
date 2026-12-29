"""Un colpo di pennello, di gomma, di timbro o di cerotto. Lavora a quadretti: si ridipinge solo dove si passa, e annullare costa poco."""
import math

from PySide6.QtCore import QPointF, QRect, QRectF, Qt
from PySide6.QtGui import QColor, QImage, QPainter, QPainterPath, QPen, QRadialGradient

L = 256


class Tratto:
    """mo: Motore · pid: la Pezza da dipingere · tm: dai suoi punti a quelli della tela · tinta: colore · togli: cancella invece di mettere
    da: per il timbro, (stato, fin dove, dx, dy): la pittura è la foto presa da un'altra parte · sel: dove si può dipingere"""
    def __init__(s, R, mo, st, pid, tm, raggio, durezza, op, tinta, togli=False, sel=None, da=None, velo=False):
        s.R = R; s.mo = mo; s.st = st; s.pid = pid; s.tm = tm; s.inv = tm.inverted()[0]; s.fatt = math.sqrt(abs(tm.determinant())) or 1; s.r = max(.5, raggio / s.fatt); s.dur = durezza; s.op = op; s.tinta = QColor(tinta); s.togli = togli; s.sel = sel; s.da = da; s.velo = velo
        s.q = {}; s.pts = []; s.resto = 0.0; s.corr = (0, 0, 0); s.pieno = durezza >= .95 or s.r < 3
        z = mo.pezze[pid]; s.masc = z.img.format() == R.A8 if not z.img.isNull() else False; s.lim = s.inv.mapRect(QRectF(0, 0, st["W"], st["H"]))
        if s.masc: s.lim = s.lim.intersected(z.misura())
        if not s.pieno:            # il timbro morbido: pieno al centro, sfuma verso il bordo
            n = math.ceil(s.r) * 2 + 2; s.dab = R.vuota(n, n); p = QPainter(s.dab); g = QRadialGradient(n / 2, n / 2, s.r)
            for i in range(11): t = i / 10; u = 0 if t <= s.dur else (t - s.dur) / (1 - s.dur); g.setColorAt(t, QColor(255, 255, 255, round(110 * (1 - u * u * (3 - 2 * u)))))
            p.fillRect(s.dab.rect(), g); p.end()

    def vai(s, punti):
        """punti della tela → il rettangolo della tela da ridisegnare"""
        o = []
        for x, y in punti:
            q = s.inv.map(QPointF(x, y))
            if s.pts and abs(q.x() - s.pts[-1].x()) + abs(q.y() - s.pts[-1].y()) < .3: continue
            s.pts.append(q); n = len(s.pts)
            if n == 1: o += [q] * (1 if s.pieno else 6)
            else:
                a = s.pts[-3] if n > 2 else s.pts[-2]; b = s.pts[-2]; a, z = ((a + b) / 2 if n > 2 else b), (b + q) / 2; o += s._passi(a, b, z)
        return s._posa(o)

    def fine(s):
        """l'ultimo mezzo passo, poi i pezzi cambiati: [(x, y, prima, dopo)]"""
        if len(s.pts) > 1: s._posa(s._passi((s.pts[-2] + s.pts[-1]) / 2, (s.pts[-2] + s.pts[-1]) / 2, s.pts[-1]))
        z = s.mo.pezze[s.pid]; f = s.R.A8 if s.masc else s.R.F
        return [(x * L, y * L, t[1].convertToFormat(f), z.pezzo(x * L, y * L, L, L).convertToFormat(f)) for (x, y), t in s.q.items()]

    def _passi(s, a, b, z):
        """punti lungo una curva dolce da a a z, alla distanza giusta uno dall'altro"""
        d = math.hypot(b.x() - a.x(), b.y() - a.y()) + math.hypot(z.x() - b.x(), z.y() - b.y()); p = max(1.0, s.r * (.12 if s.pieno else .2)); o = []; n = max(1, math.ceil(d)); prec = a
        for i in range(1, n + 1):
            t = i / n; q = a * ((1 - t) ** 2) + b * (2 * t * (1 - t)) + z * (t * t); s.resto += math.hypot(q.x() - prec.x(), q.y() - prec.y()); prec = q
            if s.resto >= p: o.append(q); s.resto = 0
        return o if not s.pieno else [a] + o + [z]

    def _posa(s, o):
        if not o: return QRectF()
        xs = [q.x() for q in o]; ys = [q.y() for q in o]; m = s.r + 2; b = QRectF(min(xs) - m, min(ys) - m, max(xs) - min(xs) + 2 * m, max(ys) - min(ys) + 2 * m).intersected(s.lim)
        if b.isEmpty(): return QRectF()
        g = None
        if s.pieno:
            g = QPainterPath(o[0]); [g.lineTo(q) for q in o[1:]]
            if len(o) == 1: g.lineTo(o[0] + QPointF(.01, 0))
        for y in range(int(b.top()) // L, int(math.ceil(b.bottom()) - 1) // L + 1):
            for x in range(int(b.left() // L), int(math.ceil(b.right()) - 1) // L + 1):
                r = QRectF(x * L - m, y * L - m, L + 2 * m, L + 2 * m); v = [q for q in o if r.contains(q)] if not s.pieno else o
                if not v or (s.pieno and not g.boundingRect().adjusted(-m, -m, m, m).intersects(QRectF(x * L, y * L, L, L))): continue
                t = s._quadro(x, y); p = QPainter(t[0]); p.translate(-x * L, -y * L)
                if s.pieno: p.setRenderHint(QPainter.RenderHint.Antialiasing); p.strokePath(g, QPen(QColor("white"), s.r * 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
                else:
                    h = s.dab.width() / 2
                    for q in v: p.drawImage(round(q.x() - h), round(q.y() - h), s.dab)
                p.end(); s._ridipingi(x, y, t)
        return s.tm.mapRect(b)

    def _quadro(s, x, y):
        if (x, y) not in s.q: s.q[x, y] = [s.R.vuota(L, L), s.mo.pezze[s.pid].pezzo(x * L, y * L, L, L), None]
        return s.q[x, y]

    def _pittura(s, x, y, t):
        if s.velo or not s.da: i = QImage(L, L, s.R.F); i.fill(s.tinta); return i
        if t[2] is None:           # la foto di un'altra parte, un quadretto alla volta
            st, fin, dx, dy = s.da; i = s.mo.tela(st, QRectF(x * L + dx, y * L + dy, L, L), 1, fino=fin)
            if any(s.corr):        # portata alla luce del posto dove va
                i = i.convertToFormat(s.R.RGB)
                for giro in (1, -1):
                    c = QColor(*(max(0, giro * v) for v in s.corr)); p = QPainter(i); p.setCompositionMode(s.R.M("Plus")); p.fillRect(i.rect(), c); p.end(); i.invertPixels()
                i = i.convertToFormat(s.R.F)
            t[2] = i
        return t[2].copy()

    def _ridipingi(s, x, y, t):
        i = s._pittura(x, y, t); s.R.dipingi(i, "DestinationIn", t[0])
        if s.sel is not None:
            if s.tm.isIdentity(): m = s.sel.copy(QRect(x * L, y * L, L, L)).convertToFormat(s.R.F)
            else: m = s.R.vuota(L, L); p = QPainter(m); p.setRenderHints(s.R.HINT); p.translate(-x * L, -y * L); p.setTransform(s.inv, True); p.drawImage(0, 0, s.sel); p.end()
            s.R.dipingi(i, "DestinationIn", m)
        o = s.R.dipingi(t[1].copy(), "DestinationOut" if s.togli else "SourceOver", i, op=.5 if s.velo else s.op); z = s.mo.pezze[s.pid]
        if s.masc:                 # la maschera finisce dove finisce il livello
            r = QRect(x * L, y * L, L, L).intersected(z.misura().toRect())
            if not r.isEmpty(): z.metti(r.x(), r.y(), o.copy(r.translated(-x * L, -y * L)).convertToFormat(s.R.A8))
        else: z.metti(x * L, y * L, o)

    def guarisci(s, dentro):
        """cerotto: cerca lì intorno il pezzo che combacia meglio con il bordo della macchia e lo mette al suo posto, con la stessa luce"""
        xs = [q.x() for q in s.pts]; ys = [q.y() for q in s.pts]; m = s.r * 1.5 + 3; b = QRectF(min(xs) - m, min(ys) - m, max(xs) - min(xs) + 2 * m, max(ys) - min(ys) + 2 * m); st, fin = s.da[:2]; k = min(1, 28 / max(b.width(), b.height())); k = max(k, .01)
        def guarda(dx, dy): i = s.mo.tela(st, b.translated(dx, dy), k, fino=fin).convertToFormat(s.R.RGB); return bytes(i.constBits()), i.width(), i.height()
        base, w, h = guarda(0, 0); o = max(1, round(min(w, h) * .14)); orlo = [(y * w + x) * 4 for y in range(h) for x in range(w) if x < o or y < o or x >= w - o or y >= h - o]; meglio = None
        for giro in (1.1, 1.6, 2.3):
            for a in range(16):
                a = a * math.pi / 8 + giro; dx, dy = round(math.cos(a) * b.width() * giro), round(math.sin(a) * b.height() * giro)
                if not dentro.contains(b.translated(dx, dy)): continue
                v = guarda(dx, dy)[0]; d = [sum(base[i + c] - v[i + c] for i in orlo) / len(orlo) for c in range(3)]; e = sum(abs(base[i + c] - v[i + c] - d[c]) for i in orlo for c in range(3)) / len(orlo) + sum(map(abs, d)) * .8 + giro
                if meglio is None or e < meglio[0]: meglio = (e, dx, dy, d)
        if not meglio: return False
        _, dx, dy, d = meglio; s.da = (st, fin, dx, dy); s.corr = tuple(max(-40, min(40, round(d[c]))) for c in (2, 1, 0)); s.velo = False; s.op = 1
        for (x, y), t in s.q.items(): t[2] = None; s._ridipingi(x, y, t)
        return True
