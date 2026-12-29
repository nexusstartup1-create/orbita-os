"""Traccia legge e scrive SVG.  leggi(byte) → (disegno, cose non capite)     scrivi(disegno) → testo
Un file è roba di altri: niente script, niente rete, niente file del computer, misure e profondità con un limite.
Quello che Traccia non sa fare si conta e si dice, non sparisce in silenzio."""
import base64, math, re, sys, zlib
import xml.etree.ElementTree as ET

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, QRectF
from PySide6.QtGui import QColor, QFontDatabase, QFontMetricsF, QImageReader, QTransform

mo = sys.modules["traccia_modello"]; T, M, figura, pieno = mo.T, mo.M, mo.figura, mo.pieno
SVG, XL, OR, INK, SODI = "http://www.w3.org/2000/svg", "http://www.w3.org/1999/xlink", "https://orbita.os/traccia", "http://www.inkscape.org/namespaces/inkscape", "http://sodipodi.sourceforge.net/DTD/sodipodi-0.dtd"
PESO, FIGURE, FONDO, LARGO = 30_000_000, 20000, 60, 1e6          # byte, figure, gruppi uno nell'altro, misura della tavola


class NonSiApre(Exception): pass


# ── scrivere ──
def n(x): s = f"{float(x):.4f}".rstrip("0").rstrip("."); return "0" if s in ("-0", "") else s
def esc(s): return re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\ufffe\uffff]", "", str(s)).replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;")
def mat(m, nome="transform"): return "" if all(abs(a - b) < 1e-9 for a, b in zip(m, mo.UNO)) else f' {nome}="matrix({" ".join(f"{float(x):.7g}" for x in m)})"'


def linee(sub):
    out = []
    for s in sub:
        q = s["n"]; out.append(f"M{n(q[0][0])} {n(q[0][1])}")
        for a, b in zip(q, q[1:] + q[:1] if s["ch"] else q[1:]):
            dritto = a[4:6] == a[0:2] and b[2:4] == b[0:2]
            if dritto and s["ch"] and b is q[0]: continue
            out.append(f"L{n(b[0])} {n(b[1])}" if dritto else "C" + " ".join(map(n, (a[4], a[5], b[2], b[3], b[0], b[1]))))
        if s["ch"]: out.append("Z")
    return "".join(out)


def scrivi(d, solo=None, area=None):
    defs, out = [], []
    tav = d["tavole"]; r = QRectF()
    for t in tav: r = r.united(QRectF(t["x"], t["y"], t["w"], t["h"]))
    if area is not None: r = area

    def vernice(k, v, o):
        if not v: return f' {k}="none"'
        if v["t"] == "pieno": return f' {k}="{v["c"].lower()}"' + (f' {k}-opacity="{n(v["a"])}"' if v["a"] < 1 else "")
        i = f"s{len(defs) + 1}"; x1, y1, x2, y2 = v["p"]; b = mo.misura(o); g = T(v.get("gm") or mo.UNO) * QTransform(max(b.width(), 1e-3), 0, 0, max(b.height(), 1e-3), b.x(), b.y())
        tap = "".join(f'<stop offset="{n(s)}" stop-color="{q.lower()}"' + (f' stop-opacity="{n(a)}"' if a < 1 else "") + "/>" for s, q, a in v["s"])
        p = lambda x: f"{x:.6g}"
        if v["t"] == "lin": defs.append(f'<linearGradient id="{i}" gradientUnits="userSpaceOnUse" x1="{p(x1)}" y1="{p(y1)}" x2="{p(x2)}" y2="{p(y2)}"{mat(M(g), "gradientTransform")}>{tap}</linearGradient>')
        else: defs.append(f'<radialGradient id="{i}" gradientUnits="userSpaceOnUse" cx="{p(x1)}" cy="{p(y1)}" r="{p(math.dist((x1, y1), (x2, y2)))}"{mat(M(g), "gradientTransform")}>{tap}</radialGradient>')
        return f' {k}="url(#{i})"'

    def una(o):
        k = o["k"]; a = (f' orbita:nome="{esc(o["nome"])}"' if o["nome"] else "") + ("" if o["vis"] else ' display="none"') + (' orbita:blocca="1"' if o["blocca"] else "") + (f' opacity="{n(o["op"])}"' if o["op"] < 1 else "") + mat(o["m"])
        if k == "gruppo":
            if o.get("clip"): i = f"r{len(defs) + 1}"; defs.append(f'<clipPath id="{i}"><path d="{linee(o["clip"]["sub"])}"' + ("" if o["clip"]["reg"] else ' clip-rule="evenodd"') + "/></clipPath>"); a += f' clip-path="url(#{i})"'
            return f"<g{a}>" + "".join(map(una, o["figli"])) + "</g>"
        if k == "img": return f'<image{a} width="{n(o["w"])}" height="{n(o["h"])}" preserveAspectRatio="none" xlink:href="{esc(o["src"])}"/>'
        a += vernice("fill", o["riemp"], o); c = o["cont"]
        if c and c["p"]:
            a += vernice("stroke", c["p"], o) + f' stroke-width="{n(c["w"])}"' + ("" if c["capo"] == 0 else f' stroke-linecap="{("butt", "round", "square")[c["capo"]]}"') + ("" if c["giunto"] == 0 else f' stroke-linejoin="{("miter", "round", "bevel")[c["giunto"]]}"')
            if c["tratto"]: a += f' stroke-dasharray="{" ".join(map(n, c["tratto"]))}"'
        if k == "rett": return f'<rect{a} width="{n(o["w"])}" height="{n(o["h"])}"' + (f' rx="{n(o["r"])}"' if o["r"] else "") + "/>"
        if k == "ell": return f'<ellipse{a} cx="{n(o["w"] / 2)}" cy="{n(o["h"] / 2)}" rx="{n(o["w"] / 2)}" ry="{n(o["h"] / 2)}"/>'
        if k in ("poli", "stella"):
            x = "".join(f' orbita:{q}="{o[q] if q == "lati" else n(o[q])}"' for q in ("lati", "w", "h", "r") + (("dentro",) if k == "stella" else ()))
            return f'<path{a} orbita:k="{k}"{x} d="{linee(mo.a_punti(mo.forma(o)))}"/>'
        if k == "testo":
            fm = QFontMetricsF(mo.carattere(o)); alt = fm.height() * o["inter"] * o["corpo"] / 100
            a += f' font-family="{esc(o["font"])}" font-size="{n(o["corpo"])}" font-weight="{int(o["peso"])}"' + (' font-style="italic"' if o["corsivo"] else "") + (f' text-anchor="{("start", "middle", "end")[o["allinea"]]}"' if o["allinea"] else "") + (f' letter-spacing="{n(o["spazio"])}"' if o.get("spazio") else "")
            return f'<text{a} orbita:inter="{n(o["inter"])}" xml:space="preserve">' + "".join(f'<tspan x="0" y="{n(i * alt)}">{esc(x)}</tspan>' for i, x in enumerate(o["t"].split("\n"))) + "</text>"
        return f'<path{a}' + ("" if o["reg"] else ' fill-rule="evenodd"') + f' d="{linee(o["sub"])}"/>'

    corpo = "\n".join(map(una, d["ogg"] if solo is None else solo)); meta = ""
    if solo is None:
        out = [f'<rect orbita:sfondo="1" x="{n(t["x"])}" y="{n(t["y"])}" width="{n(t["w"])}" height="{n(t["h"])}" fill="{t["sfondo"].lower()}"/>' for t in tav if t["sfondo"]]
        meta = f'<metadata><orbita:disegno unita="{d["unita"]}" griglia="{n(d["passo"])}" verticali="{" ".join(map(n, d["guide"]["v"]))}" orizzontali="{" ".join(map(n, d["guide"]["o"]))}">' + "".join(f'<orbita:tavola nome="{esc(t["nome"])}" x="{n(t["x"])}" y="{n(t["y"])}" w="{n(t["w"])}" h="{n(t["h"])}" sfondo="{t["sfondo"].lower()}"/>' for t in tav) + "</orbita:disegno></metadata>\n"
    mm = d["unita"] != "px"; mis = (lambda x: n(x * 25.4 / 96) + "mm") if mm else n
    return (f'<svg xmlns="{SVG}" xmlns:xlink="{XL}" xmlns:orbita="{OR}" width="{mis(r.width())}" height="{mis(r.height())}" viewBox="{n(r.x())} {n(r.y())} {n(r.width())} {n(r.height())}">\n{meta}'
            + (f"<defs>{''.join(defs)}</defs>\n" if defs else "") + "\n".join(out + [corpo]) + "\n</svg>\n")


# ── leggere ──
UN = {"": 1, "px": 1, "pt": 96 / 72, "pc": 16, "mm": 96 / 25.4, "cm": 96 / 2.54, "in": 96, "q": 96 / 101.6}
NUM = re.compile(r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?")
def numeri(s): return [x if math.isfinite(x := float(v)) and abs(x) < 1e9 else 0.0 for v in NUM.findall(s or "")]


def lungo(s, tutto=100.0, corpo=16.0, se=0.0):
    m = re.match(r"\s*([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)\s*([a-zA-Z%]*)", s or "")
    if not m: return se
    v, u = float(m[1]), m[2].lower(); v = v * tutto / 100 if u == "%" else v * corpo if u in ("em", "rem") else v * corpo / 2 if u == "ex" else v * UN.get(u, 1)
    return v if math.isfinite(v) and abs(v) < 1e9 else se


def colore(s, ora="#000000"):
    """→ (colore, trasparenza) o None"""
    s = (s or "").strip().lower()
    if s in ("none", ""): return None
    if s == "transparent": return "#000000", 0.0
    if s == "currentcolor": return ora, 1.0
    if m := re.fullmatch(r"#([0-9a-f]{3,8})", s):
        h = m[1]
        if len(h) in (3, 4): h = "".join(c * 2 for c in h)
        return ("#" + h[:6], int(h[6:8], 16) / 255 if len(h) == 8 else 1.0) if len(h) in (6, 8) else None
    if m := re.fullmatch(r"(rgb|hsl)a?\((.*)\)", s):
        p = [x for x in re.split(r"[\s,/]+", m[2].strip()) if x]
        try:
            v = [float(x.rstrip("%degratun")) / (100 if x.endswith("%") else 1) for x in p]; a = max(0, min(1, v[3])) if len(v) > 3 else 1.0
            if m[1] == "rgb": return QColor(*(max(0, min(255, round(x * 255 if q.endswith("%") else x))) for x, q in zip(v[:3], p))).name(), a
            return QColor.fromHslF((v[0] % 360) / 360, max(0, min(1, v[1])), max(0, min(1, v[2]))).name(), a
        except (ValueError, IndexError): return None
    q = QColor(s) if re.fullmatch(r"[a-z]+", s) else QColor(); return (q.name(), 1.0) if q.isValid() else None


def trasforma(s):
    t = QTransform()
    for f, a in re.findall(r"(matrix|translate|scale|rotate|skewX|skewY)\s*\(([^)]*)\)", s or ""):
        v = numeri(a); q = QTransform()
        if f == "matrix" and len(v) == 6: q = T(v)
        elif f == "translate" and v: q = QTransform.fromTranslate(v[0], v[1] if len(v) > 1 else 0)
        elif f == "scale" and v: q = QTransform.fromScale(v[0], v[1] if len(v) > 1 else v[0])
        elif f == "rotate" and v:
            c, k = math.cos(math.radians(v[0])), math.sin(math.radians(v[0])); q = QTransform(c, k, -k, c, 0, 0)
            if len(v) > 2: q = QTransform.fromTranslate(-v[1], -v[2]) * q * QTransform.fromTranslate(v[1], v[2])
        elif v: k = math.tan(math.radians(v[0])); q = QTransform(1, 0, k, 1, 0, 0) if f == "skewX" else QTransform(1, k, 0, 1, 0, 0)
        t = q * t
    return t


def arco(x1, y1, rx, ry, giro, grande, verso, x2, y2):
    """arco dell'SVG → curve"""
    rx, ry = abs(rx), abs(ry)
    if rx < 1e-9 or ry < 1e-9 or (x1 == x2 and y1 == y2): return [(x1, y1, x2, y2, x2, y2)]
    c, s = math.cos(math.radians(giro)), math.sin(math.radians(giro)); dx, dy = (x1 - x2) / 2, (y1 - y2) / 2; u, v = c * dx + s * dy, -s * dx + c * dy
    l = (u / rx) ** 2 + (v / ry) ** 2
    if l > 1: rx *= math.sqrt(l); ry *= math.sqrt(l)
    k = max(0, (rx * ry) ** 2 - (rx * v) ** 2 - (ry * u) ** 2) / max(1e-18, (rx * v) ** 2 + (ry * u) ** 2); k = math.sqrt(k) * (-1 if bool(grande) == bool(verso) else 1)
    a, b = k * rx * v / ry, -k * ry * u / rx; cx, cy = c * a - s * b + (x1 + x2) / 2, s * a + c * b + (y1 + y2) / 2
    t1 = math.atan2((v - b) / ry, (u - a) / rx); d = math.atan2((-v - b) / ry, (-u - a) / rx) - t1
    if verso and d < 0: d += math.tau
    if not verso and d > 0: d -= math.tau
    m = max(1, math.ceil(abs(d) / (math.pi / 2) - 1e-9)); d /= m; h = 4 / 3 * math.tan(d / 4); out = []
    P = lambda x, y: (cx + c * rx * x - s * ry * y, cy + s * rx * x + c * ry * y)
    for i in range(m):
        p, q = t1 + i * d, t1 + (i + 1) * d
        out.append((*P(math.cos(p) - h * math.sin(p), math.sin(p) + h * math.cos(p)), *P(math.cos(q) + h * math.sin(q), math.sin(q) - h * math.cos(q)), *P(math.cos(q), math.sin(q))))
    out[-1] = (*out[-1][:4], x2, y2); return out


ARG = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}
def tracciato(d):
    """i comandi di un path → sub"""
    sub, q, x, y, x0, y0, pc, pq = [], None, 0.0, 0.0, 0.0, 0.0, None, None
    def curva(a, b, c, e, f, g): q["n"][-1][4:6] = [a, b]; q["n"].append([f, g, c, e, f, g, 0])
    for c, s in re.findall(r"([MmLlHhVvCcSsQqTtAaZz])([^MmLlHhVvCcSsQqTtAaZz]*)", d or ""):
        C, rel = c.upper(), c.islower(); k = ARG[C]
        if C == "Z":
            if q: q["ch"] = True; x, y = x0, y0; q = None
            pc = pq = None; continue
        if C == "A":       # i due 0/1 possono stare attaccati al numero dopo
            v = []
            for g in re.finditer(r"\s*,?\s*".join([r"([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)"] * 3 + ["([01])", "([01])"] + [r"([-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?)"] * 2), s): v += map(float, g.groups())
        else: v = numeri(s)
        for i in range(0, len(v) - k + 1, k):
            a = v[i:i + k]
            if C == "M" and i == 0: x, y = (x + a[0], y + a[1]) if rel else a; x0, y0 = x, y; q = {"ch": False, "n": [[x, y] * 3 + [0]]}; sub.append(q); pc = pq = None; continue
            if q is None: q = {"ch": False, "n": [[x, y] * 3 + [0]]}; sub.append(q); x0, y0 = x, y
            if rel: a = [b + (x if (C != "V" and j % 2 == 0) else y) for j, b in enumerate(a)] if C != "A" else a[:5] + [a[5] + x, a[6] + y]
            nc = nq = None
            if C in "MLHV": x, y = (a[0], y) if C == "H" else (x, a[0]) if C == "V" else a; q["n"].append([x, y] * 3 + [0])
            elif C == "A":
                for z in arco(x, y, *a): curva(*z)
                x, y = a[5:7]
            elif C in "CS":
                if C == "S": a = [*((2 * x - pc[0], 2 * y - pc[1]) if pc else (x, y)), *a]
                curva(*a); nc = a[2:4]; x, y = a[4:6]
            else:
                if C == "T": a = [*((2 * x - pq[0], 2 * y - pq[1]) if pq else (x, y)), *a]
                u, w, e, f = a; curva(x + (u - x) * 2 / 3, y + (w - y) * 2 / 3, e + (u - e) * 2 / 3, f + (w - f) * 2 / 3, e, f); nq = [u, w]; x, y = e, f
            pc, pq = nc, nq
    # chiusi: il punto finale uguale al primo è di troppo.  Liscio dove le maniglie sono in fila
    return mo.a_punti(mo.da_punti([s for s in sub if len(s["n"]) > 1 or s["ch"]]))


EREDI = ("fill", "fill-opacity", "fill-rule", "stroke", "stroke-opacity", "stroke-width", "stroke-linecap", "stroke-linejoin", "stroke-dasharray", "color", "font-family", "font-size", "font-weight", "font-style", "text-anchor", "letter-spacing", "visibility", "clip-rule", "marker-start", "marker-mid", "marker-end", "marker")
ALTRI = ("opacity", "display", "clip-path", "mask", "filter", "stop-color", "stop-opacity", "mix-blend-mode", "transform", "text-decoration", "baseline-shift", "dominant-baseline", "writing-mode", "textLength", "rotate", "vector-effect", "paint-order")
MUTI = {"title", "desc", "metadata", "namedview", "defs", "symbol", "linearGradient", "radialGradient", "clipPath", "style", "marker", "mask", "filter", "pattern", "view", "cursor", "font", "font-face", "hatch", "mesh", "page"}
DETTO = {"script": "Programmi dentro il file (mai eseguiti)", "foreignObject": "Pezzi di pagina web", "pattern": "Riempimenti a motivo", "mask": "Maschere sfumate", "filter": "Filtri (ombre, sfocature)", "marker": "Punte di freccia e segni sulle linee", "css": "Regole di stile complesse",
         "anima": "Animazioni", "rete": "Immagini che stanno fuori dal file", "img": "Immagini che non si leggono", "fuso": "Fusioni fra colori", "testo": "Effetti sul testo", "font": "Caratteri che qui non ci sono: %1", "fondo": "Gruppi troppo profondi", "ripete": "Sfumature che si ripetono", "use": "Copie collegate che non si trovano", "altro": "Elementi sconosciuti: %1", "clip": "Ritagli che non si leggono"}


class Lettore:
    def __init__(self, dati):
        if len(dati) > PESO: raise NonSiApre("Il file è troppo grande per Traccia.")
        if dati[:2] == b"\x1f\x8b":
            try: dati = zlib.decompressobj(31).decompress(dati, PESO + 1)
            except zlib.error: raise NonSiApre("Questo file è rovinato.") from None
            if len(dati) > PESO: raise NonSiApre("Il file è troppo grande per Traccia.")
        # le abbreviazioni di Illustrator (<!ENTITY ns "…">) vanno bene; quelle una dentro l'altra servono solo a far esplodere la memoria
        v = re.findall(rb"<!ENTITY\s+(%\s+)?\S+\s+(SYSTEM|PUBLIC)?\s*(\"[^\"]*\"|'[^']*')", dati[:200000])
        if dati.count(b"<!ENTITY") != len(v) or len(v) > 60 or any(a or b or b"&" in c or len(c) > 500 for a, b, c in v): raise NonSiApre("Questo file contiene definizioni pericolose: Traccia non lo apre.")
        try: self.r = ET.fromstring(dati)
        except (ET.ParseError, ValueError, LookupError): raise NonSiApre("Questo file non è un SVG, o è rovinato.") from None
        if self.tag(self.r) != "svg": raise NonSiApre("Questo file non è un SVG, o è rovinato.")
        self.no, self.nomi, self.quanti, self.css = {}, {"font": set(), "altro": set()}, 0, []; self.id = {}; self.usi = []
        for e in self.r.iter():
            if isinstance(e.tag, str) and e.get("id"): self.id.setdefault(e.get("id"), e)
            if self.tag(e) == "style": self.stile_css("".join(e.itertext()))
        self.fam = {f.lower(): f for f in QFontDatabase.families()}

    @staticmethod
    def tag(e): return e.tag.rsplit("}", 1)[-1] if isinstance(e.tag, str) and (e.tag[0] != "{" or e.tag.startswith("{" + SVG)) else ""
    def manca(self, k, nome=""):
        self.no[k] = self.no.get(k, 0) + 1
        if nome: self.nomi[k].add(nome)

    def stile_css(self, s):
        s = re.sub(r"/\*.*?\*/|<!--|-->", "", s, flags=re.S)
        if "@" in s: self.manca("css"); s = re.sub(r"@[^{;]*(;|\{(?:[^{}]*\{[^{}]*\})*[^{}]*\})", "", s)
        for sel, corpo in re.findall(r"([^{}]+)\{([^{}]*)\}", s):
            p = self.coppie(corpo)
            for x in sel.split(","):
                if m := re.fullmatch(r"([a-zA-Z*]*)((?:[.#][\w-]+)*)", x.strip()): self.css.append((2 * m[2].count("#") * 50 + m[2].count(".") * 10 + bool(m[1]), len(self.css), m[1].replace("*", ""), re.findall(r"[.#][\w-]+", m[2]), p))
                else: self.manca("css")
        self.css.sort(key=lambda x: x[:2])

    @staticmethod
    def coppie(s): return {k.strip().lower(): v.replace("!important", "").strip() for k, _, v in (x.partition(":") for x in (s or "").split(";")) if v}

    def stile(self, e, su):
        s = {k: v for k, v in su.items() if k in EREDI}; p = {k: e.get(k) for k in EREDI + ALTRI if e.get(k) is not None}
        if self.css:
            cl = {"." + c for c in (e.get("class") or "").split()} | {"#" + (e.get("id") or "")}; t = self.tag(e)
            for _, _, g, q, v in self.css:
                if (not g or g == t) and all(x in cl for x in q): p.update(v)
        p.update(self.coppie(e.get("style")))
        c = su["_corpo"]
        if "font-size" in p: c = lungo(p["font-size"], c, c, {"small": 13, "medium": 16, "large": 18}.get(p["font-size"], c))
        s.update({k: v for k, v in p.items() if v != "inherit"}); s["_corpo"] = max(.01, c); return s

    def rif(self, v):
        m = re.match(r"""\s*url\(\s*["']?#([^)"']+)["']?\s*\)\s*(.*)""", v or ""); return (self.id.get(m[1]), m[2].strip()) if m else (None, "")

    def vernice(self, s, k, box):
        v = s.get(k, "black" if k == "fill" else "none"); a = lungo(s.get(k + "-opacity"), 1, 1, 1.0); ora = (colore(s.get("color"), "#000000") or ("#000000", 1))[0]
        if v.strip().startswith("url"):
            e, dopo = self.rif(v); t = self.tag(e) if e is not None else ""
            if t in ("linearGradient", "radialGradient"): return self.sfuma(e, t, box, max(0, min(1, a)), s)
            if t: self.manca("pattern")
            v = dopo or ("#9AA7BC" if t else "none")
        c = colore(v, ora); return pieno(c[0], round(c[1] * max(0, min(1, a)), 4)) if c else None

    def sfuma(self, e, t, box, a, su):
        cat, x = [], e
        while x is not None and x not in cat and len(cat) < 12: h = x.get("{%s}href" % XL) or x.get("href") or ""; cat.append(x); x = self.id.get(h[1:]) if h.startswith("#") else None
        g = lambda k, d=None: next((x.get(k) for x in cat if x.get(k) is not None), d); st = []
        for x in cat:
            f = [y for y in x if self.tag(y) == "stop"]
            if f:
                for y in f:
                    s = self.stile(y, {**su, "_corpo": su["_corpo"]}); c = colore(s.get("stop-color", "black"), (colore(s.get("color")) or ("#000000", 1))[0]) or ("#000000", 0.0)
                    st.append([max(st[-1][0] if st else 0, min(1, max(0, lungo(y.get("offset"), 1, 1)))), c[0], round(c[1] * lungo(s.get("stop-opacity"), 1, 1, 1.0) * a, 4)])
                break
        if not st: return None
        if len(st) == 1: return pieno(*st[0][1:])
        if g("spreadMethod", "pad") != "pad": self.manca("ripete")
        bb = g("gradientUnits", "objectBoundingBox") != "userSpaceOnUse"; B = QTransform(max(box.width(), 1e-3), 0, 0, max(box.height(), 1e-3), box.x(), box.y())
        W, H = (1, 1) if bb else (self.vw, self.vh); L = lambda k, d, w: lungo(g(k), w, 16, lungo(d, w))
        if t == "linearGradient": p = [L("x1", "0%", W), L("y1", "0%", H), L("x2", "100%", W), L("y2", "0%", H)]
        else: r = L("r", "50%", 1 if bb else math.hypot(W, H) / math.sqrt(2)); p = [L("cx", "50%", W), L("cy", "50%", H)]; p += [p[0] + r, p[1]]
        if math.dist(p[:2], p[2:]) < 1e-9: return pieno(*st[-1][1:])
        m = trasforma(g("gradientTransform")); m = m if bb else m * B.inverted()[0]
        return {"t": "lin" if t == "linearGradient" else "rad", "s": st, "p": p, "gm": M(m)}

    def veste(self, o, s, box=None):
        """riempimento e contorno.  box: dove sta la figura nelle coordinate del file, se è stata spostata all'origine"""
        b = box or mo.misura(o); o["riemp"] = self.vernice(s, "fill", b); p = self.vernice(s, "stroke", b); w = lungo(s.get("stroke-width"), math.hypot(self.vw, self.vh) / math.sqrt(2), s["_corpo"], 1.0)
        tr = [] if s.get("stroke-dasharray", "none") == "none" else [abs(lungo(x, 100, s["_corpo"])) for x in re.split(r"[\s,]+", s["stroke-dasharray"].strip()) if x][:16]
        o["cont"] = {"p": p if w > 0 else None, "w": w or 1.0, "tratto": tr, "capo": {"round": 1, "square": 2}.get(s.get("stroke-linecap"), 0), "giunto": {"round": 1, "bevel": 2}.get(s.get("stroke-linejoin"), 0)}
        if any(s.get(k, "none") != "none" for k in ("marker", "marker-start", "marker-mid", "marker-end")): self.manca("marker")
        return o

    def leggi(self):
        r = self.r; self.vw = self.vh = 100.0; vb = numeri(r.get("viewBox")); w0, h0 = (vb[2], vb[3]) if len(vb) == 4 and vb[2] > 0 and vb[3] > 0 else (300.0, 150.0)
        w, h = lungo(r.get("width"), w0, se=w0) or w0, lungo(r.get("height"), h0, se=h0) or h0
        if len(vb) == 4 and vb[2] > 0 and vb[3] > 0:
            if r.get("width") is None and r.get("height") is not None: w = h * vb[2] / vb[3]
            elif r.get("height") is None and r.get("width") is not None: h = w * vb[3] / vb[2]
        w, h = max(1, min(LARGO, abs(w))), max(1, min(LARGO, abs(h))); self.vw, self.vh = (vb[2], vb[3]) if len(vb) == 4 else (w, h)
        mio = r.find(f"{{{SVG}}}metadata/{{{OR}}}disegno"); s0 = self.stile(r, {"_corpo": 16.0})
        t = QTransform() if mio is not None else self.porta(vb, w, h, r.get("preserveAspectRatio"))
        d = {"tavole": [{"id": mo.nid(), "nome": "", "x": 0.0, "y": 0.0, "w": w, "h": h, "sfondo": "#FFFFFF"}], "guide": {"v": [], "o": []}, "passo": 10.0, "unita": "mm" if re.search(r"(mm|cm|in|pt)\s*$", r.get("width") or "") else "px"}
        if mio is not None:
            tv = [{"id": mo.nid(), "nome": (x.get("nome") or "")[:80], "x": lungo(x.get("x")), "y": lungo(x.get("y")), "w": max(1, min(LARGO, lungo(x.get("w"), se=100))), "h": max(1, min(LARGO, lungo(x.get("h"), se=100))), "sfondo": (colore(x.get("sfondo")) or ("",))[0]} for x in list(mio)[:200]]
            d.update(tavole=tv or d["tavole"], guide={"v": numeri(mio.get("verticali"))[:200], "o": numeri(mio.get("orizzontali"))[:200]}, passo=max(.5, lungo(mio.get("griglia"), se=10)), unita="mm" if mio.get("unita") == "mm" else "px")
        d["ogg"] = self.figli(r, s0, t, 0); self.mio = mio is not None
        for k in ("font", "altro"):
            if k in self.no: self.no[k] = len(self.nomi[k])
        return d, [[DETTO[k], ", ".join(sorted(self.nomi.get(k, ())))[:200], q] for k, q in self.no.items()]

    @staticmethod
    def porta(vb, w, h, par):
        """viewBox → misura vera"""
        if len(vb) != 4 or vb[2] <= 0 or vb[3] <= 0: return QTransform()
        kx, ky = w / vb[2], h / vb[3]; par = par or "xMidYMid"
        if "none" in par: return QTransform(kx, 0, 0, ky, -vb[0] * kx, -vb[1] * ky)
        k = max(kx, ky) if "slice" in par else min(kx, ky); ax = 0 if "xMin" in par else 1 if "xMax" in par else .5; ay = 0 if "YMin" in par else 1 if "YMax" in par else .5
        return QTransform(k, 0, 0, k, -vb[0] * k + (w - vb[2] * k) * ax, -vb[1] * k + (h - vb[3] * k) * ay)

    def figli(self, e, s, t, f):
        out = []
        for x in e:
            o = self.uno(x, s, t, f)
            if o: out += o
        return out

    def uno(self, e, su, t, f):
        """→ figure, con la matrice già unita a t"""
        k = self.tag(e)
        if k in MUTI or not k: return []
        if k == "script": self.manca("script"); return []
        if k in ("animate", "animateTransform", "animateMotion", "set", "animateColor"): self.manca("anima"); return []
        if k == "foreignObject": self.manca(k); return []
        if f > FONDO: self.manca("fondo"); return []
        self.quanti += 1
        if self.quanti > FIGURE: raise NonSiApre("Il disegno ha troppe figure per Traccia.")
        s = self.stile(e, su); m = trasforma(s.get("transform")) * t; o = None
        if e.get(f"{{{OR}}}sfondo"): return []
        X, Y = lambda a, d=0.0: lungo(e.get(a), self.vw, s["_corpo"], d), lambda a, d=0.0: lungo(e.get(a), self.vh, s["_corpo"], d)
        if s.get("mask", "none") != "none": self.manca("mask")
        if s.get("filter", "none") != "none": self.manca("filter")
        if s.get("mix-blend-mode", "normal") != "normal": self.manca("fuso")
        vis = s.get("display") != "none" and (s.get("visibility", "visible") == "visible" or k in ("g", "svg", "a", "switch")); op = max(0.0, min(1.0, lungo(s.get("opacity"), 1, 1, 1.0)))
        nome = (e.get(f"{{{OR}}}nome") or e.get(f"{{{INK}}}label") or e.findtext(f"{{{SVG}}}title") or "")[:80]; blocca = bool(e.get(f"{{{OR}}}blocca") or e.get(f"{{{SODI}}}insensitive"))
        base = dict(nome=nome, vis=vis, blocca=blocca, op=op, m=M(m)); clip = self.ritaglio(s, e, su)
        if k in ("g", "a", "switch", "svg", "use"):
            q = QTransform()
            if k == "switch": g = next((x for x in e if self.tag(x) and self.tag(x) != "foreignObject"), None); fi = self.uno(g, s, q, f + 1) if g is not None else []
            elif k == "use":
                h = e.get("{%s}href" % XL) or e.get("href") or ""; x = self.id.get(h[1:]) if h.startswith("#") else None
                if x is None or x in self.usi or len(self.usi) > 8: self.manca("use"); return []
                q = QTransform.fromTranslate(X("x"), Y("y")); self.usi.append(x)
                if self.tag(x) in ("symbol", "svg"):
                    vb = numeri(x.get("viewBox"))
                    if len(vb) == 4: q = self.porta(vb, X("width", vb[2]) or vb[2], Y("height", vb[3]) or vb[3], x.get("preserveAspectRatio")) * q
                    fi = self.figli(x, self.stile(x, s), q, f + 1)
                else: fi = self.uno(x, s, q, f + 1)
                self.usi.pop()
            else:
                if k == "svg": vb = numeri(e.get("viewBox")); q = self.porta(vb, X("width", self.vw), Y("height", self.vh), e.get("preserveAspectRatio")) * QTransform.fromTranslate(X("x"), Y("y"))
                fi = self.figli(e, s, q, f + 1)
            if not fi: return []
            if not clip and op == 1 and vis and not blocca and not nome and (len(fi) == 1 or k in ("a", "switch", "use")):       # un gruppo che non serve a niente non si tiene
                for x in fi: x["m"] = M(T(x["m"]) * m); mo.assesta(x, True)
                return fi
            o = figura("gruppo", **base, cont=None, figli=fi, clip=clip)
            mo.assesta(o, True); return [o]
        try: o = self.forma(e, k, s, base, X, Y)
        except (ValueError, IndexError, OverflowError): o = None
        if o is None: return []
        if clip:
            for x in ("nome", "op"): base[x] = o[x]
            o.update(nome="", op=1.0, m=list(mo.UNO)); o = figura("gruppo", **base, cont=None, figli=[o], clip=clip)
        mo.assesta(o, True); return [o]

    def ritaglio(self, s, e, su):
        if s.get("clip-path", "none") == "none": return None
        c, _ = self.rif(s["clip-path"]); p = None
        if c is None or self.tag(c) != "clipPath": self.manca("clip"); return None
        u = QTransform()
        if c.get("clipPathUnits") == "objectBoundingBox": self.manca("clip"); return None
        if c in self.usi or len(self.usi) > 8: return None
        self.usi.append(c)
        for x in self.figli(c, self.stile(c, {"_corpo": 16.0}), u, 1):
            for y in mo.tutte([x]): y["riemp"] = y["riemp"] or pieno("#000000")
            q = mo.sagoma(x, T(x["m"])); p = q if p is None else p.united(q)
        self.usi.pop(); p = trasforma(c.get("transform")).map(p) if p is not None else None
        return {"sub": mo.a_punti(p) if p is not None else [], "reg": int(p is None or p.fillRule().value == 1)}

    def forma(self, e, k, s, base, X, Y):
        kk = e.get(f"{{{OR}}}k")
        if k == "path" and kk in ("poli", "stella"):
            g = lambda a, d=0.0: lungo(e.get(f"{{{OR}}}{a}"), se=d); return self.veste(figura(kk, **base, w=max(.01, g("w")), h=max(.01, g("h")), r=max(0, g("r")), lati=int(max(3, min(60, g("lati", 5)))), **({"dentro": max(.05, min(1, g("dentro", .5)))} if kk == "stella" else {})), s)
        if k in ("path", "polyline", "polygon", "line"):
            if k == "path": sub = tracciato(e.get("d"))
            else:
                v = [X("x1"), Y("y1"), X("x2"), Y("y2")] if k == "line" else numeri(e.get("points")); q = [[a, b] * 3 + [0] for a, b in zip(v[::2], v[1::2])]; sub = [{"ch": k == "polygon", "n": q}] if len(q) > 1 else []
            return self.veste(figura("tracciato", **base, sub=sub, reg=int(s.get("fill-rule") != "evenodd")), s) if sub else None
        if k in ("rect", "image"): x, y, w, h = X("x"), Y("y"), X("width"), Y("height")
        elif k in ("circle", "ellipse"): rx, ry = (X("r"),) * 2 if k == "circle" else (X("rx"), Y("ry")); x, y, w, h = X("cx") - rx, Y("cy") - ry, 2 * rx, 2 * ry
        elif k == "text": return self.testo(e, s, base)
        else: self.manca("altro", k); return None
        if k == "image":
            src = re.sub(r"\s+", "", e.get("{%s}href" % XL) or e.get("href") or ""); g = re.match(r"data:image/(png|jpe?g|webp|gif|bmp);base64,", src, re.I)
            if not src.startswith("data:"): self.manca("rete"); return None
            q = misura_foto(src) if g else None
            if not q: self.manca("img"); return None
            w, h = w or q[0], h or q[1]
            if "none" not in (e.get("preserveAspectRatio") or ""): z = min(w / q[0], h / q[1]); x += (w - q[0] * z) / 2; y += (h - q[1] * z) / 2; w, h = q[0] * z, q[1] * z
        if w <= 0 or h <= 0: return None
        base["m"] = M(QTransform.fromTranslate(x, y) * T(base["m"]))
        if k == "image": return figura("img", **base, w=w, h=h, src=src)
        if k == "rect":
            rx, ry = e.get("rx"), e.get("ry"); r = X("rx") if rx not in (None, "auto") else Y("ry"); r2 = Y("ry") if ry not in (None, "auto") else r
            o = figura("rett", **base, w=w, h=h, r=max(0, min(r, w / 2, h / 2)))
            if abs(min(r, w / 2) - min(r2, h / 2)) > 1e-3 and min(r, r2) > 0:      # angoli ovali: diventa un tracciato
                q = mo.QPainterPath(); q.addRoundedRect(0, 0, w, h, min(r, w / 2), min(r2, h / 2)); o = figura("tracciato", **base, sub=mo.a_punti(q), reg=1)
        else: o = figura("ell", **base, w=w, h=h)
        # le sfumature in coordinate del disegno vanno riferite alla forma spostata all'origine
        return self.veste(o, s, QRectF(x, y, w, h))

    def testo(self, e, s, base):
        """righe e pezzi con aspetti diversi: uno per testo; se sono solo righe dello stesso testo, uno solo"""
        pezzi, tieni = [], e.get("{http://www.w3.org/XML/1998/namespace}space") == "preserve" or "pre" in (e.get("style") or "").replace(" ", "").split("white-space:")[-1][:8]
        for k in ("textLength", "rotate", "writing-mode", "text-decoration", "baseline-shift"):
            if any(x.get(k) or k in (x.get("style") or "") for x in e.iter() if isinstance(x.tag, str)): self.manca("testo"); break
        def giu(x, st, primo):
            p = {k: x.get(k) for k in ("x", "y", "dx", "dy")}
            def dai(t):
                nonlocal p
                if t is None: return
                t = re.sub(r"[\n\r\t]", " " if tieni else "", t) if tieni else re.sub(r"\s+", " ", t)
                if t.strip() or (tieni and t) or (t and pezzi and not p.get("x")): pezzi.append([t, st, p]); p = {}
            dai(x.text)
            for y in x:
                k = self.tag(y)
                if k == "tspan": z = self.stile(y, st); z.get("display") != "none" and giu(y, z, False)
                elif k == "textPath": self.manca("testo"); giu(y, self.stile(y, st), False)
                elif k == "a": giu(y, self.stile(y, st), False)
                dai(y.tail)
        giu(e, s, True)
        if not pezzi: return None
        out, cx, cy, ult = [], 0.0, 0.0, None; V = lambda v, w, c: lungo(v.split()[0].split(",")[0], w, c) if v and v.split() else None
        for i, (t, st, p) in enumerate(pezzi):
            c = st["_corpo"]; x, y = V(p.get("x"), self.vw, c), V(p.get("y"), self.vh, c); dx, dy = V(p.get("dx"), self.vw, c) or 0, V(p.get("dy"), self.vh, c) or 0; nuovo = x is not None or y is not None or bool(dy)
            if not tieni:
                if x is not None or not out or out[-1]["t"].endswith(" "): t = t.lstrip()
                if i == len(pezzi) - 1 or pezzi[i + 1][2].get("x"): t = t.rstrip()
                if not t: continue
            cx = (x if x is not None else cx) + dx; cy = (y if y is not None else cy) + dy
            fam = [f.strip().strip("'\"") for f in (st.get("font-family") or "").split(",") if f.strip()]; gen = {"sans-serif": "Manrope", "serif": "Noto Serif", "monospace": "JetBrains Mono", "system-ui": "Manrope"}
            f = next((self.fam[q.lower()] for q in fam if q.lower() in self.fam), None)
            if not f:
                f = next((gen[q.lower()] for q in fam if q.lower() in gen), "Manrope" if not fam else fam[0])
            if fam and fam[0].lower() not in self.fam and fam[0].lower() not in gen: self.manca("font", fam[0])
            pw = {"normal": 400, "bold": 700, "bolder": 700, "lighter": 300}.get(st.get("font-weight", "normal")) or int(max(1, min(1000, lungo(st.get("font-weight"), se=400)))); al = {"middle": 1, "end": 2}.get(st.get("text-anchor"), 0)
            o = figura("testo", **{**base, "nome": ""}, t=t[:20000], font=f, corpo=c, peso=pw, corsivo=st.get("font-style") in ("italic", "oblique"), allinea=al, inter=1.0, spazio=lungo(st.get("letter-spacing"), c, c)); o["_xy"] = (cx, cy, x is not None); o["_st"] = st
            la = QFontMetricsF(mo.carattere(o)).horizontalAdvance(t) * c / 100
            if ult is not None and not nuovo and al: self.manca("testo")
            cx += la if al == 0 else 0; ult = o; out.append(o)
        if not out: return None
        U = lambda o: tuple(o[k] for k in ("font", "corpo", "peso", "corsivo", "allinea", "spazio")) + tuple(o["_st"].get(k) for k in ("fill", "stroke", "stroke-width", "fill-opacity", "stroke-opacity"))
        g, passi = out[0], [b["_xy"][1] - a["_xy"][1] for a, b in zip(out, out[1:])]
        if len(out) > 1 and all(U(o) == U(g) and abs(o["_xy"][0] - g["_xy"][0]) < .01 and o["_xy"][2] for o in out[1:]) and min(passi) > 0 and max(passi) - min(passi) < .02 * passi[0]:
            alt = QFontMetricsF(mo.carattere(g)).height() * g["corpo"] / 100; g["t"] = "\n".join(o["t"] for o in out); g["inter"] = lungo(e.get(f"{{{OR}}}inter"), se=round(passi[0] / alt, 4)); out = [g]
        elif e.get(f"{{{OR}}}inter"): g["inter"] = lungo(e.get(f"{{{OR}}}inter"), se=1.0)
        mm = T(base["m"])
        for o in out:
            st, (x, y, _) = o.pop("_st"), o.pop("_xy"); mo.tocca(o); self.veste(o, st, mo.misura(o).translated(x, y))
            o["m"] = M(QTransform.fromTranslate(x, y) * (mm if len(out) == 1 else QTransform())); mo.tocca(o)
        if len(out) == 1: out[0]["nome"] = base["nome"]; return out[0]
        for o in out: o.update(op=1.0, vis=True, blocca=False)
        return figura("gruppo", **base, cont=None, figli=out, clip=None)


def misura_foto(src):
    """larghezza e altezza di una foto dentro il file, se si può leggere e non è enorme"""
    try: b = QByteArray(base64.b64decode(src.split(",", 1)[1]))
    except (ValueError, IndexError): return None
    q = QBuffer(b); q.open(QIODevice.OpenModeFlag.ReadOnly); z = QImageReader(q).size(); return (z.width(), z.height()) if 0 < z.width() <= 12000 and 0 < z.height() <= 12000 and z.width() * z.height() <= 60e6 else None


def leggi(dati):
    l = Lettore(dati)
    try: d, no = l.leggi()
    except RecursionError: raise NonSiApre("Il disegno ha troppe figure per Traccia.") from None
    return d, no, l.mio
