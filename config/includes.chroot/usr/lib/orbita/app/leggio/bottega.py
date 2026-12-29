"""La bottega di Leggio: tutto quello che tocca l'interno di un PDF sta qui, in un processo a parte. Se un file rotto lo fa cadere, la finestra resta in piedi.
Una richiesta JSON per riga in entrata, una risposta per riga in uscita. Le password arrivano solo da qui, mai fra gli argomenti e mai nei registri.
Le misure sono quelle della pagina come si vede: punti, dall'angolo in alto a sinistra, con la rotazione del file già fatta."""
import io, json, math, os, re, subprocess, sys, zlib
import pikepdf
from pikepdf import Array, Dictionary, Name, Pdf, Stream, String

MAX_PAGINE, MAX_VOCI = 20000, 5000
LIMITI = ["prlimit", "--as=2500000000", "--cpu=60"]
NOI = "orbita-"
APP = None


class Guaio(Exception): pass


def num(x, d=0.0):
    try: v = float(x)
    except (TypeError, ValueError, ArithmeticError): return d
    return v if math.isfinite(v) and abs(v) < 5e9 else d
def testo(x, m=20000):
    try: return str(x)[:m].replace("\0", "")
    except Exception: return ""
def og(o):
    try: return o.objgen
    except Exception: return (0, 0)
def prendi(d, k, v=None):
    try: x = d.get(k, v); return v if x is None else x
    except Exception: return v
def salendo(o, k, v=None):
    """un valore che può stare anche più in alto (pagine e campi ereditano)"""
    for _ in range(40):
        if not isinstance(o, Dictionary): break
        x = prendi(o, k)
        if x is not None: return x
        o = prendi(o, "/Parent")
    return v


# ── la pagina ──
def riquadro(p):
    def leggi(k):
        b = salendo(p, k)
        try: a = [num(x) for x in b]; return [min(a[0], a[2]), min(a[1], a[3]), max(a[0], a[2]), max(a[1], a[3])]
        except Exception: return None
    m = leggi("/MediaBox") or [0, 0, 612, 792]; c = leggi("/CropBox")
    if c: c = [max(m[0], c[0]), max(m[1], c[1]), min(m[2], c[2]), min(m[3], c[3])]
    b = c if c and c[2] - c[0] > 1 and c[3] - c[1] > 1 else m
    return b if b[2] - b[0] > 1 and b[3] - b[1] > 1 else [0, 0, 612, 792]


class Vista:
    """dalla pagina come si vede ai numeri del file, e ritorno"""
    def __init__(s, p):
        s.b = riquadro(p); s.r = int(num(salendo(p, "/Rotate", 0))) // 90 * 90 % 360; w, h = s.b[2] - s.b[0], s.b[3] - s.b[1]; s.w, s.h = (h, w) if s.r % 180 else (w, h)
    def file(s, x, y):
        a, b, c, d = s.b
        return {0: (a + x, d - y), 90: (a + y, b + x), 180: (c - x, b + y), 270: (c - y, d - x)}[s.r]
    def vista(s, x, y):
        a, b, c, d = s.b
        return {0: (x - a, d - y), 90: (y - b, x - a), 180: (c - x, y - b), 270: (d - y, c - x)}[s.r]
    def ret(s, r):
        r = [num(v) for v in r]; a, b = s.vista(r[0], r[1]), s.vista(r[2], r[3]); return [min(a[0], b[0]), min(a[1], b[1]), abs(a[0] - b[0]), abs(a[1] - b[1])]
    def tutto(s, punti, bordo=0):
        q = [s.file(*p) for p in punti]; xs, ys = [a for a, _ in q], [b for _, b in q]
        return [round(v, 3) for v in (min(xs) - bordo, min(ys) - bordo, max(xs) + bordo, max(ys) + bordo)]


# ── aprire ──
def apri_file(f, pw=""):
    try: return Pdf.open(f, password=pw or "")
    except pikepdf.PasswordError: raise Guaio("password")
    except MemoryError: raise Guaio("grande")
    except Exception: raise Guaio("rotto")


class Mete:
    """dove porta un collegamento interno"""
    def __init__(s, pdf):
        s.n = {og(p.obj): i for i, p in enumerate(pdf.pages)}; s.nomi = {}
        try:
            for k, v in dict(prendi(pdf.Root, "/Dests", {})).items(): s.nomi[str(k)[1:]] = v
        except Exception: pass
        try:
            for i, (k, v) in enumerate(pikepdf.NameTree(pdf.Root.Names.Dests).items()):
                if i > 50000: break
                s.nomi[str(k)] = v
        except Exception: pass
    def pagina(s, d, giri=0):
        """→ (numero o None, y del file o None); (-1, …) se porta a una pagina che non c'è più"""
        try:
            if isinstance(d, Dictionary) and "/D" in d: d = d.D
            if isinstance(d, (String, Name)): t = str(d); d = s.nomi.get(t[1:] if isinstance(d, Name) else t); return s.pagina(d, giri + 1) if d is not None and giri < 4 else (None, None)
            if not isinstance(d, Array) or not len(d): return None, None
            y = None
            if len(d) > 3 and str(d[1]) == "/XYZ" and d[3] is not None: y = num(d[3], None)
            elif len(d) > 2 and str(d[1]) in ("/FitH", "/FitBH") and d[2] is not None: y = num(d[2], None)
            if isinstance(d[0], int): return (d[0] if 0 <= d[0] < len(s.n) else None), y
            return s.n.get(og(d[0]), -1), y
        except Exception: return None, None
    def di(s, v):
        """voce d'indice o collegamento → meta interna"""
        d = prendi(v, "/Dest")
        if d is None:
            a = prendi(v, "/A")
            if a is None or str(prendi(a, "/S")) != "/GoTo": return None, None
            d = prendi(a, "/D")
        return s.pagina(d)


def indice(pdf, mete):
    out, visti = [], set()
    def giu(o, liv):
        while o is not None and len(out) < MAX_VOCI and og(o) not in visti:
            visti.add(og(o)); p, y = mete.di(o); out.append({"t": testo(prendi(o, "/Title", ""), 300).strip(), "p": -1 if p is None else p, "y": -1 if y is None else y, "liv": liv})
            f = prendi(o, "/First")
            if f is not None and liv < 8: giu(f, liv + 1)
            o = prendi(o, "/Next")
    try: giu(prendi(pdf.Root.Outlines, "/First"), 0)
    except Exception: pass
    return out


def nome_campo(o):
    n = []
    for _ in range(40):
        if not isinstance(o, Dictionary): break
        t = prendi(o, "/T")
        if t is not None: n.append(testo(t, 200))
        o = prendi(o, "/Parent")
    return ".".join(reversed(n))


def campo(o, v, n):
    ft, ff, val = str(salendo(o, "/FT", "")), int(num(salendo(o, "/Ff", 0))), salendo(o, "/V")
    r = {"p": n, "r": v.ret(o.Rect), "nome": nome_campo(o) or f"?{og(o)[0]}", "chiuso": bool(ff & 1), "aiuto": testo(prendi(o, "/TU", ""), 200)}
    if int(num(prendi(o, "/F", 0))) & 2 or r["r"][2] < 2 or r["r"][3] < 2: return None
    m = re.search(r"([\d.]+)\s+Tf", testo(salendo(o, "/DA", ""), 500)); r["g"] = num(m[1]) if m else 0
    if ft == "/Tx": r.update(k="testo", v=testo(val if isinstance(val, String) else ""), righe=bool(ff & 4096), segreto=bool(ff & 8192), max=int(num(salendo(o, "/MaxLen", 0))), al=int(num(salendo(o, "/Q", 0))))
    elif ft == "/Btn":
        if ff & 65536: return None
        r.update(k="scelta1" if ff & 32768 else "spunta", v=testo(val if isinstance(val, Name) else "")[1:], on=acceso(o))
    elif ft == "/Ch":
        op = []
        for x in list(salendo(o, "/Opt", []))[:500]: op.append([testo(x[0], 300), testo(x[1], 300)] if isinstance(x, Array) and len(x) > 1 else [testo(x, 300)] * 2)
        if isinstance(val, Array): val = val[0] if len(val) else ""
        r.update(k="elenco", v=testo(val if isinstance(val, String) else ""), op=op)
    elif ft == "/Sig": r.update(k="firma", v="si" if val is not None else "")
    else: return None
    return r


def acceso(o):
    try: return next(str(k)[1:] for k in o.AP.N.keys() if str(k) != "/Off")
    except Exception: return "Yes"


def apri(q):
    pdf = apri_file(q["file"], q.get("password")); n = len(pdf.pages)
    if not n: raise Guaio("vuoto")
    if n > MAX_PAGINE: raise Guaio("grande")
    R = pdf.Root; form = prendi(R, "/AcroForm"); cif = pdf.is_encrypted; al = pdf.allow; padrone = not cif or pdf.owner_password_matched
    tutto = padrone or all((al.modify_other, al.modify_annotation, al.modify_form, al.modify_assembly, al.extract))
    r = {"pagine": [], "campi": [], "link": [], "segni": {}, "cifrato": cif, "modifica": tutto, "copia": padrone or al.extract, "stampa": padrone or al.print_lowres, "senza": False}
    mete = Mete(pdf); nostri = []
    for i, p in enumerate(pdf.pages):
        o = p.obj; v = Vista(o); r["pagine"].append([round(v.w, 2), round(v.h, 2)])
        try: an = list(prendi(o, "/Annots", []))[:5000]
        except Exception: an = []
        for a in an:
            try:
                st = str(prendi(a, "/Subtype"))
                if st == "/Widget":
                    c = campo(a, v, i)
                    if c and len(r["campi"]) < 20000: r["campi"].append(c)
                elif st == "/Link":
                    if len(r["link"]) >= 50000: continue
                    A = prendi(a, "/A"); u = testo(prendi(A, "/URI", ""), 4000) if A is not None and str(prendi(A, "/S")) == "/URI" else ""
                    if u: r["link"].append([i, v.ret(a.Rect), u, -1, -1]); continue
                    m, y = mete.di(a)
                    if m is not None and m >= 0: r["link"].append([i, v.ret(a.Rect), "", m, -1 if y is None else round(Vista(pdf.pages[m].obj).vista(0, y)[1], 1) if Vista(pdf.pages[m].obj).r == 0 else -1])
                elif q.get("base") and tutto and testo(prendi(a, "/NM", ""), 80).startswith(NOI):
                    s = rileggi(a, v, q["base"])
                    if s: r["segni"].setdefault(str(i), []).append(s); nostri.append((o, og(a)))
            except Exception: continue
    r["indice"] = indice(pdf, mete)
    for v in r["indice"]:
        if v["p"] >= 0 and v["y"] >= 0: w = Vista(pdf.pages[v["p"]].obj); v["y"] = round(w.vista(0, v["y"])[1], 1) if w.r == 0 else -1
    r["firmato"] = any(c["k"] == "firma" and c["v"] for c in r["campi"]); r["xfa"] = form is not None and "/XFA" in form and not r["campi"]; r["calcoli"] = form is not None and "/CO" in form
    try: r["allegati"] = len(pdf.attachments)
    except Exception: r["allegati"] = 0
    # una copia di lavoro in chiaro (cartella privata) se il file è protetto, o se dentro ci sono segni nostri da poter ancora spostare
    if q.get("base") and (cif or nostri):
        for o, g in nostri: o.Annots = Array([a for a in o.Annots if og(a) != g])
        f = os.path.join(q["base"], "base.pdf"); pdf.save(f, encryption=False); os.chmod(f, 0o600); r["base"] = f
    return r


# ── i segni: dal file alla finestra ──
def colore(c):
    c = str(c); m = re.fullmatch(r"#?(?:[0-9a-fA-F]{2})?([0-9a-fA-F]{6})", c); c = m[1] if m else "FF7A1A"; return [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
def esa(a, d="#FF7A1A"):
    try: return "#" + "".join("%02X" % round(max(0, min(1, num(x))) * 255) for x in list(a)[:3]) if len(a) == 3 else d
    except Exception: return d


def nostro(a, v, cartella):
    try: return testo(prendi(a, "/NM", ""), 80).startswith(NOI) and rileggi(a, v, cartella) is not None
    except Exception: return False


def rileggi(a, v, cartella):
    k = testo(a.NM, 80)[len(NOI):].split("-")[0]; c = esa(prendi(a, "/C", [])); s = {"k": k, "c": c}
    if k in ("evidenzia", "sottolinea", "barra"):
        if k == "evidenzia": c = esa([(num(x) - .55) / .45 for x in a.C]); s["c"] = c
        q = [num(x) for x in a.QuadPoints]; s["rr"] = []
        for i in range(0, min(len(q), 8000) - 7, 8): t = [v.vista(q[j], q[j + 1]) for j in range(i, i + 8, 2)]; xs, ys = [x for x, _ in t], [y for _, y in t]; s["rr"].append([min(xs), min(ys), max(xs) - min(xs), max(ys) - min(ys)])
        return s if s["rr"] else None
    if k == "penna": s["pts"] = [list(v.vista(num(a.InkList[0][i]), num(a.InkList[0][i + 1]))) for i in range(0, min(len(a.InkList[0]), 40000) - 1, 2)]; s["s"] = num(a.BS.W, 2); return s
    if k == "freccia": l = [num(x) for x in a.L]; s["pts"] = [list(v.vista(l[0], l[1])), list(v.vista(l[2], l[3]))]; s["s"] = num(a.BS.W, 2); return s
    s["x"], s["y"], s["w"], s["h"] = v.ret(a.Rect)
    if k == "nota": s["t"] = testo(prendi(a, "/Contents", "")); return s
    s["g"] = int(num(prendi(a, "/OrbitaG", 0))) // 90 * 90 % 360
    if k == "testo": s["t"] = testo(a.Contents); s["s"] = num(re.search(r"([\d.]+)\s+Tf", testo(a.DA))[1], 14); return s
    if k == "firma":
        from PySide6.QtGui import QImage
        i = a.AP.N.Resources.XObject.Im; w, h = int(i.Width), int(i.Height)
        if not 0 < w * h < 2e7: return None
        rgb, al = i.read_bytes(), i.SMask.read_bytes(); im = QImage(rgb, w, h, w * 3, QImage.Format.Format_RGB888).convertToFormat(QImage.Format.Format_ARGB32); im.setAlphaChannel(QImage(al, w, h, w, QImage.Format.Format_Grayscale8))
        n = f"firma-{og(a)[0]}.png"; im.save(os.path.join(cartella, n)); s["f"] = n; return s
    return None


# ── disegnare ──
def qt():
    global APP
    if APP is None:
        os.environ["QT_QPA_PLATFORM"] = "offscreen"
        from PySide6.QtGui import QGuiApplication, QImageReader
        APP = QGuiApplication(["leggio"]); QImageReader.setAllocationLimit(600)
    return APP


def timbri(lavori):
    """[(larghezza, altezza, funzione(pittore))] → un disegno per ciascuno, con dentro i caratteri che servono (anche greco, arabo, cinese)"""
    qt()
    from PySide6.QtCore import QBuffer, QIODevice, QMarginsF, QSizeF
    from PySide6.QtGui import QPageLayout, QPageSize, QPainter, QPdfWriter
    b = QBuffer(); b.open(QIODevice.OpenModeFlag.ReadWrite); w = QPdfWriter(b); w.setResolution(720)
    def misura(x, y): w.setPageSize(QPageSize(QSizeF(max(8, math.ceil(x)), max(8, math.ceil(y))), QPageSize.Unit.Point, "", QPageSize.SizeMatchPolicy.ExactMatch)); w.setPageMargins(QMarginsF(0, 0, 0, 0), QPageLayout.Unit.Point)
    misura(*lavori[0][:2]); p = QPainter(w)
    for i, (x, y, f) in enumerate(lavori):
        if i: misura(x, y); w.newPage()
        p.save(); f(p); p.restore()
    p.end(); t = Pdf.open(io.BytesIO(bytes(b.data()))); out = []
    for (x, y, _), pg in zip(lavori, t.pages): o = pg.as_form_xobject(); H = float(pg.mediabox[3]); o.BBox = Array([0, H - y, x, H]); out.append((o, H - y))
    return t, out


def carattere(g, peso=600):
    from PySide6.QtGui import QFont
    f = QFont("Manrope"); f.setPixelSize(max(1, round(g * 10))); f.setWeight(QFont.Weight(peso))
    f.setLetterSpacing(QFont.SpacingType.AbsoluteSpacing, .05); return f          # un'aria da niente spegne le legature: quelle di Manrope non si potrebbero più cercare né copiare


def disegna_testo(t, g, c):
    from PySide6.QtGui import QColor, QFontMetricsF
    from PySide6.QtCore import QPointF
    def f(p):
        ft = carattere(g); p.setFont(ft); m = QFontMetricsF(ft, p.device()); p.setPen(QColor.fromRgbF(*colore(c)))
        for i, r in enumerate(t.split("\n")[:2000]): p.drawText(QPointF(0, m.ascent() + i * m.lineSpacing()), r)
    return f


def rgb(c, op): return " ".join(f"{x:.4f}" for x in c) + " " + op
def curva(q):
    """lo stesso tratto morbido della finestra: curve fra i punti di mezzo"""
    s = [f"{q[0][0]:.2f} {q[0][1]:.2f} m"]; a = q[0]
    for i in range(1, len(q) - 1):
        c = q[i]; b = ((c[0] + q[i + 1][0]) / 2, (c[1] + q[i + 1][1]) / 2); s.append(" ".join(f"{v:.2f}" for v in (a[0] + 2 / 3 * (c[0] - a[0]), a[1] + 2 / 3 * (c[1] - a[1]), b[0] + 2 / 3 * (c[0] - b[0]), b[1] + 2 / 3 * (c[1] - b[1]), *b)) + " c"); a = b
    return " ".join(s + [f"{q[-1][0]:.2f} {q[-1][1]:.2f} l"])


def girato(s, x, y):
    """un punto del contenuto dritto (dall'angolo in alto a sinistra) → la pagina, per un riquadro girato di s['g']"""
    X, Y, w, h = s["x"], s["y"], s["w"], s["h"]
    return {0: (X + x, Y + y), 90: (X + w - y, Y + x), 180: (X + w - x, Y + h - y), 270: (X + y, Y + h - x)}[int(s.get("g", 0)) % 360 // 90 * 90]


def posa(v, s, alto):
    """la matrice che mette un disegno (origine in basso, alto «alto») nel suo riquadro"""
    o, u, z = v.file(*girato(s, 0, alto)), v.file(*girato(s, 1, alto)), v.file(*girato(s, 0, alto - 1))
    return " ".join(f"{x:.4f}" for x in (u[0] - o[0], u[1] - o[1], z[0] - o[0], z[1] - o[1], *o)) + " cm"


def segna(pdf, pagina, segni, cartella, n0):
    """i segni diventano annotazioni vere, ognuna col suo aspetto già disegnato: si vedono uguali dappertutto"""
    o = pagina; v = Vista(o); segni = [s for s in segni if s.get("k") != "nascondi"]
    if not segni: return
    tx = [s for s in segni if s["k"] == "testo"]
    if tx: _t, fatti = timbri([((s["w"], s["h"]) if int(s.get("g", 0)) % 180 == 0 else (s["h"], s["w"])) + (disegna_testo(testo(s["t"]), num(s["s"], 14), s["c"]),) for s in tx])
    nuovi = []
    for i, s in enumerate(segni):
        k, c, ris = s["k"], colore(s.get("c")), Dictionary(); d = Dictionary(Type=Name.Annot, F=4, C=Array(c), T=String("Orbita"), NM=String(f"{NOI}{k}-{n0}-{i}")); d.P = o
        if k in ("evidenzia", "sottolinea", "barra"):
            rr = [[num(x) for x in r[:4]] for r in s["rr"][:2000]]; quad = []; op = []
            for x, y, w, h in rr:
                a = [v.file(x, y), v.file(x + w, y), v.file(x, y + h), v.file(x + w, y + h)]; quad += [z for p in a for z in p]
                if k == "evidenzia": op.append("{:.2f} {:.2f} m {:.2f} {:.2f} l {:.2f} {:.2f} l {:.2f} {:.2f} l h f".format(*a[0], *a[1], *a[3], *a[2]))
                else: f = .93 if k == "sottolinea" else .55; op.append("{:.2f} {:.2f} m {:.2f} {:.2f} l S".format(*v.file(x, y + h * f), *v.file(x + w, y + h * f)))
            d.Subtype = Name({"evidenzia": "/Highlight", "sottolinea": "/Underline", "barra": "/StrikeOut"}[k]); d.QuadPoints = Array([round(z, 3) for z in quad]); d.Rect = Array(v.tutto([p for x, y, w, h in rr for p in ((x, y), (x + w, y + h))], 1))
            if k == "evidenzia": c = [.45 * x + .55 for x in c]; d.C = Array([round(x, 4) for x in c]); ris.ExtGState = Dictionary(M=Dictionary(BM=Name.Multiply)); op = "/M gs " + rgb(c, "rg") + " " + " ".join(op)
            else: op = rgb(c, "RG") + f" {max(.8, rr[0][3] * .07):.2f} w " + " ".join(op)
        elif k in ("penna", "freccia"):
            sp = max(.2, min(60, num(s.get("s"), 2))); q = [v.file(num(x), num(y)) for x, y in s["pts"][:20000]]; d.BS = Dictionary(W=sp); op = rgb(c, "RG") + f" {sp:.2f} w 1 J 1 j "
            if k == "penna": q = q if len(q) > 1 else q * 2; d.Subtype = Name.Ink; d.InkList = Array([Array([round(z, 3) for p in q for z in p])]); op += curva(q) + " S"; d.Rect = Array(v.tutto(s["pts"], sp))
            else:
                (x0, y0), (x1, y1) = q[0], q[-1]; L = math.hypot(x1 - x0, y1 - y0) or 1; ux, uy = (x1 - x0) / L, (y1 - y0) / L; t = min(L, 5 + sp * 3.2); bx, by = x1 - ux * t, y1 - uy * t; z = t * .55
                d.Subtype = Name.Line; d.L = Array([round(z_, 3) for z_ in (x0, y0, x1, y1)]); d.LE = Array([Name("/None"), Name.ClosedArrow]); d.IC = Array(c); d.Rect = Array(v.tutto(s["pts"], t))
                op += rgb(c, "rg") + f" {x0:.2f} {y0:.2f} m {bx:.2f} {by:.2f} l S {x1 - ux * sp / 2:.2f} {y1 - uy * sp / 2:.2f} m {bx - uy * z:.2f} {by + ux * z:.2f} l {bx + uy * z:.2f} {by - ux * z:.2f} l h B"
        elif k == "nota":
            s = {**s, "w": 22, "h": 22, "g": 0}; d.Subtype = Name.Text; d.Name = Name.Comment; d.Contents = String(testo(s.get("t"))); d.Rect = Array(v.tutto([(s["x"], s["y"]), (s["x"] + 22, s["y"] + 22)]))
            op = "q " + posa(v, s, 22) + " " + rgb(c, "rg") + " 5 4 m 17 4 l 19.5 4 21 5.5 21 8 c 21 16 l 21 18.5 19.5 20 17 20 c 5 20 l 2.5 20 1 18.5 1 16 c 1 8 l 1 5.5 2.5 4 5 4 c h 5 5 m 5 0.5 l 11 5 l h f 1 1 1 RG 1.8 w 1 J 6 14.5 m 16 14.5 l S 6 9.5 m 12.5 9.5 l S Q"
        elif k == "testo":
            f, sotto = fatti[tx.index(s)]; ris.XObject = Dictionary(Te=pdf.copy_foreign(f)); alto = s["h"] if int(s.get("g", 0)) % 180 == 0 else s["w"]
            d.Subtype = Name.FreeText; d.Contents = String(testo(s["t"])); d.DA = String(f"{rgb(c, 'rg')} /Helv {num(s['s'], 14):g} Tf"); d.OrbitaG = int(s.get("g", 0)); d.Rect = Array(v.tutto([(s["x"], s["y"]), (s["x"] + s["w"], s["y"] + s["h"])])); d.BS = Dictionary(W=0)
            del d["/C"]; d.C = Array(c); d.IT = Name.FreeTextTypeWriter; op = "q " + posa(v, s, alto) + f" 1 0 0 1 0 {-sotto:.3f} cm /Te Do Q"
        elif k == "firma":
            im = immagine_pdf(pdf, os.path.join(cartella, os.path.basename(s["f"]))); ris.XObject = Dictionary(Im=im); w, h = (s["w"], s["h"]) if int(s.get("g", 0)) % 180 == 0 else (s["h"], s["w"])
            d.Subtype = Name.Stamp; d.Name = Name.Orbita; d.OrbitaG = int(s.get("g", 0)); d.Rect = Array(v.tutto([(s["x"], s["y"]), (s["x"] + s["w"], s["y"] + s["h"])])); op = "q " + posa(v, s, h) + f" {w:.3f} 0 0 {h:.3f} 0 0 cm /Im Do Q"
        else: continue
        d.AP = Dictionary(N=pdf.make_indirect(Stream(pdf, op.encode(), Type=Name.XObject, Subtype=Name.Form, BBox=Array(list(d.Rect)), Resources=ris))); nuovi.append(pdf.make_indirect(d))
    vecchi = prendi(o, "/Annots"); o.Annots = Array((list(vecchi) if isinstance(vecchi, Array) else []) + nuovi)


def immagine_pdf(pdf, f):
    qt()
    from PySide6.QtGui import QImage
    i = QImage(f)
    if i.isNull(): raise Guaio("firma")
    if i.width() > 1600: i = i.scaledToWidth(1600)
    i = i.convertToFormat(QImage.Format.Format_ARGB32); w, h = i.width(), i.height(); al = i.convertToFormat(QImage.Format.Format_Alpha8); c = i.convertToFormat(QImage.Format.Format_RGB888)
    def righe(x, n): b, l = bytes(x.constBits()), x.bytesPerLine(); return b"".join(b[y * l:y * l + n] for y in range(h))
    m = Stream(pdf, righe(al, w), Type=Name.XObject, Subtype=Name.Image, Width=w, Height=h, ColorSpace=Name.DeviceGray, BitsPerComponent=8)
    return pdf.make_indirect(Stream(pdf, righe(c, w * 3), Type=Name.XObject, Subtype=Name.Image, Width=w, Height=h, ColorSpace=Name.DeviceRGB, BitsPerComponent=8, SMask=pdf.make_indirect(m)))


# ── moduli ──
def compila(pdf, valori):
    """scrive i valori nei campi e ne disegna l'aspetto, così si leggono in ogni programma"""
    if not valori: return
    form = prendi(pdf.Root, "/AcroForm"); scritte = []
    if form is not None:
        for k in ("/XFA", "/NeedAppearances"):
            if k in form: del form[k]
    for p in pdf.pages:
        v = Vista(p.obj)
        for a in list(prendi(p.obj, "/Annots", [])):
            try:
                if str(prendi(a, "/Subtype")) != "/Widget": continue
                n = nome_campo(a) or f"?{og(a)[0]}"
                if n not in valori: continue
                x = testo(valori[n]); ft = str(salendo(a, "/FT")); capo = a
                while "/FT" not in capo and "/Parent" in capo: capo = capo.Parent
                if "/T" not in capo and "/Parent" in capo: capo = capo.Parent
            except Exception: continue
            if ft == "/Btn":
                on = acceso(a); capo.V = Name("/" + (x or "Off")); a.AS = Name("/" + on) if x and x == on else Name.Off
                if "/AP" not in a: spunta(pdf, a, on)
                continue
            capo.V = String(x); capo.pop("/RV", None) if hasattr(capo, "pop") else None
            if ft == "/Ch":
                op = [(testo(y[0]), testo(y[1])) if isinstance(y, Array) and len(y) > 1 else (testo(y),) * 2 for y in list(salendo(a, "/Opt", []))]; x = next((b for q, b in op if q == x), x)
                if "/I" in capo: del capo["/I"]
            elif int(num(salendo(a, "/Ff", 0))) & 8192: x = "•" * len(x)
            scritte.append((a, x))
    if not scritte: return
    from PySide6.QtCore import QRectF, Qt
    from PySide6.QtGui import QColor, QFontMetricsF
    qt(); lavori = []; dati = []
    for a, x in scritte:
        r = [num(z) for z in a.Rect]; w, h = abs(r[2] - r[0]), abs(r[3] - r[1]); mk = prendi(a, "/MK", Dictionary()); gira = int(num(prendi(mk, "/R", 0))) % 360
        if gira % 180: w, h = h, w
        ff = int(num(salendo(a, "/Ff", 0))); righe = bool(ff & 4096) and str(salendo(a, "/FT")) == "/Tx"; da = testo(salendo(a, "/DA", ""), 500); m = re.search(r"([\d.]+)\s+Tf", da); g = num(m[1]) if m else 0
        if not g: g = 12 if righe else max(4, min(12, h * .68))
        co = re.findall(r"([\d. ]+)\s(rg|g)\b", da); co = [num(z) for z in co[-1][0].split()] if co else [0]; co = [min(1, max(0, z)) for z in (co * 3 if len(co) == 1 else co)][:3]; co = co if len(co) == 3 else [0, 0, 0]
        q = int(num(salendo(a, "/Q", 0))); caselle = int(num(salendo(a, "/MaxLen", 0))) if ff & (1 << 24) else 0
        def f(p, x=x, w=w, h=h, g=g, co=co, q=q, righe=righe, caselle=caselle):
            p.setPen(QColor.fromRgbF(*co)); ft = carattere(g, 500); ax = (Qt.AlignmentFlag.AlignLeft, Qt.AlignmentFlag.AlignHCenter, Qt.AlignmentFlag.AlignRight)[q if q in (1, 2) else 0]
            if caselle:
                p.setFont(ft)
                for i, l in enumerate(x[:caselle]): p.drawText(QRectF(i * w * 10 / caselle, 0, w * 10 / caselle, h * 10), int(Qt.AlignmentFlag.AlignCenter), l)
                return
            R = QRectF(20, 10 if righe else 0, w * 10 - 40, h * 10 - (20 if righe else 0)); fl = int(ax | (Qt.AlignmentFlag.AlignTop if righe else Qt.AlignmentFlag.AlignVCenter)) | int(Qt.TextFlag.TextWordWrap if righe else Qt.TextFlag.TextSingleLine)
            for _ in range(12):            # se non ci sta si rimpicciolisce
                b = QFontMetricsF(ft, p.device()).boundingRect(R, fl, x)
                if (b.width() <= R.width() + 1 and b.height() <= R.height() + 20) or g <= 5: break
                g *= .9; ft = carattere(g, 500)
            p.setFont(ft); p.drawText(R, fl, x)
        lavori.append((max(w, 4), max(h, 4), f)); dati.append((a, w, h, mk, gira))
    _t, fatti = timbri(lavori)
    for (a, w, h, mk, gira), (t, sotto) in zip(dati, fatti):
        def tinta(k, op): c = [num(z) for z in prendi(mk, k, [])]; return " ".join(f"{z:g}" for z in c) + " " + op[len(c)] + " " if len(c) in op else ""
        fondo, bordo, sp = tinta("/BG", {1: "g", 3: "rg", 4: "k"}), tinta("/BC", {1: "G", 3: "RG", 4: "K"}), num(prendi(prendi(a, "/BS", Dictionary()), "/W", 1), 1)
        s = (f"{fondo}0 0 {w:.2f} {h:.2f} re f " if fondo else "") + (f"{bordo}{sp:g} w {sp / 2:g} {sp / 2:g} {w - sp:.2f} {h - sp:.2f} re S " if bordo and sp > 0 else "") + f"/Tx BMC q 1 0 0 1 0 {-sotto:.3f} cm /Te Do Q EMC"
        M = {0: [1, 0, 0, 1, 0, 0], 90: [0, 1, -1, 0, h, 0], 180: [-1, 0, 0, -1, w, h], 270: [0, -1, 1, 0, 0, w]}.get(gira, [1, 0, 0, 1, 0, 0])
        a.AP = Dictionary(N=pdf.make_indirect(Stream(pdf, s.encode(), Type=Name.XObject, Subtype=Name.Form, BBox=Array([0, 0, round(w, 3), round(h, 3)]), Matrix=Array(M), Resources=Dictionary(XObject=Dictionary(Te=pdf.copy_foreign(t))))))


def spunta(pdf, a, on):
    r = [num(z) for z in a.Rect]; w, h = abs(r[2] - r[0]), abs(r[3] - r[1]); f = lambda s: pdf.make_indirect(Stream(pdf, s.encode(), Type=Name.XObject, Subtype=Name.Form, BBox=Array([0, 0, w, h])))
    a.AP = Dictionary(N=Dictionary({"/" + on: f(f"0 G {min(w, h) * .13:.2f} w 1 J 1 j {w * .22:.2f} {h * .5:.2f} m {w * .43:.2f} {h * .27:.2f} l {w * .8:.2f} {h * .76:.2f} l S"), "/Off": f("")}))


def pota(pdf):
    """i campi delle pagine che non ci sono più se ne vanno con quello che c'era scritto; quelli delle pagine arrivate da fuori entrano nel modulo"""
    vivi, radici = set(), {}
    for p in pdf.pages:
        for a in list(prendi(p.obj, "/Annots", [])):
            if str(prendi(a, "/Subtype")) != "/Widget": continue
            vivi.add(og(a)); r = a
            for _ in range(40):
                if "/Parent" not in r: break
                r = r.Parent
            radici.setdefault(og(r), r)
    form = prendi(pdf.Root, "/AcroForm")
    if form is None:
        if not radici: return
        pdf.Root.AcroForm = pdf.make_indirect(Dictionary(Fields=Array([]))); form = pdf.Root.AcroForm
    def tieni(f, giri=0):
        kids = prendi(f, "/Kids")
        if kids is None or giri > 30: return og(f) in vivi or giri > 30
        buoni = Array([k for k in kids if tieni(k, giri + 1)])
        if len(buoni) != len(kids): f.Kids = buoni
        if len(buoni): return True
        svuota(f); return False
    fuori = []; dentro = set(); nomi = set()
    for f in list(prendi(form, "/Fields", [])):
        if tieni(f): fuori.append(f); dentro.add(og(f)); nomi.add(testo(prendi(f, "/T", "")))
        elif og(f) != (0, 0): svuota(f)
    for g, r in radici.items():
        if g in dentro or g == (0, 0): continue
        tieni(r); t = b = testo(prendi(r, "/T", "")); i = 2
        while t and t in nomi: t = f"{b} {i}"; i += 1
        if t != b: r.T = String(t)
        nomi.add(t); fuori.append(r)
    form.Fields = Array(fuori)
    if "/CO" in form: del form["/CO"]


def svuota(o):
    try:
        for k in list(o.keys()): del o[k]
    except Exception: pass


# ── comporre ──
def componi(q):
    S = q["sorgenti"]; pagine = q["pagine"]; mod = {}
    if not pagine: raise Guaio("vuoto")
    for k, v in (q.get("moduli") or {}).items(): s, _, n = k.partition("|"); mod.setdefault(int(s), {})[n] = v
    pdf = apri_file(S[0], q.get("chiave"))
    if q.get("chiave"):                    # si riparte dal file protetto, per tenergli le sue password: i nostri segni sono già fra quelli da rimettere
        for p in pdf.pages:
            v = Vista(p.obj); an = prendi(p.obj, "/Annots")
            if isinstance(an, Array) and any(testo(prendi(a, "/NM", ""), 80).startswith(NOI) for a in an): p.obj.Annots = Array([a for a in an if not nostro(a, v, q["cartella"])])
    compila(pdf, mod.get(0)); altri = {}; prima = list(pdf.pages); intatte = len(pagine) == len(prima) and all(p["s"] == 0 and p["n"] == i for i, p in enumerate(pagine)); tolte = []
    if not intatte:
        for p in prima:                  # quello che la pagina ereditava dal gruppo se lo porta dietro
            for k in ("/MediaBox", "/CropBox", "/Rotate", "/Resources"):
                if k not in p.obj and (x := salendo(p.obj, k)) is not None: p.obj[k] = x
        nuove = []
        for p in pagine:
            if p["s"] == 0: nuove.append(prima[p["n"]]); continue
            if p["s"] not in altri: altri[p["s"]] = apri_file(S[p["s"]]); compila(altri[p["s"]], mod.get(p["s"]))
            nuove.append(altri[p["s"]].pages[p["n"]])
        tenute = {p["n"] for p in pagine if p["s"] == 0}; tolte = [p.obj for i, p in enumerate(prima) if i not in tenute]
        del pdf.pages[:]; pdf.pages.extend(nuove)
    for i, (st, p) in enumerate(zip(pagine, pdf.pages)):
        o = p.obj
        if st.get("segni"): segna(pdf, o, st["segni"], q["cartella"], i)
        if st.get("g"): o.Rotate = (int(num(salendo(o, "/Rotate", 0))) + int(st["g"])) % 360
    if not intatte: pota(pdf)
    if tolte: dimentica(pdf, tolte, q.get("solo"))
    da_coprire = {i: [s for s in p.get("segni", []) if s.get("k") == "nascondi"] for i, p in enumerate(pagine)}; da_coprire = {i: v for i, v in da_coprire.items() if v}; r = {}
    if da_coprire: pdf, r = copri(pdf, da_coprire, pagine, q["cartella"])
    if q.get("leggero"): alleggerisci(pdf, q["leggero"])
    c = q.get("cifra"); n = len(pdf.pages); come = pikepdf.Encryption(owner=c["padrone"], user=c["apre"], R=6) if c else False
    if q.get("chiave") and not c:          # le password di prima; se la pagina coperta ha rifatto il file, quella che la persona conosce
        c = {"padrone": q["chiave"]}; come = True if pdf.is_encrypted else pikepdf.Encryption(owner=q["chiave"], user=q["chiave"], R=6)
    pdf.save(q["esci"], object_stream_mode=pikepdf.ObjectStreamMode.generate, encryption=come)
    pdf.close()
    with apri_file(q["esci"], c["padrone"] if c else "") as z:          # si rilegge prima di dire che è fatta
        if len(z.pages) != n: raise Guaio("verifica")
    r["peso"] = os.path.getsize(q["esci"]); return r


def dimentica(pdf, tolte, solo):
    """una pagina tolta deve sparire dal file, anche se l'indice o un collegamento la nominano ancora"""
    morte = {og(o) for o in tolte}; R = pdf.Root
    for o in tolte:
        for a in list(prendi(o, "/Annots", [])):
            if og(a) != (0, 0): svuota(a)
        svuota(o)
    mete = Mete(pdf)
    if "/Outlines" in R: pota_indice(pdf, lambda o: mete.di(o)[0] == -1)
    for p in pdf.pages:
        an = prendi(p.obj, "/Annots")
        if isinstance(an, Array): b = [a for a in an if not (str(prendi(a, "/Subtype")) == "/Link" and mete.di(a)[0] == -1)]; len(b) != len(an) and p.obj.__setitem__("/Annots", Array(b))
    if "/StructTreeRoot" in R:
        for o in pdf.objects:
            if isinstance(o, Dictionary) and "/S" in o and og(prendi(o, "/Pg")) in morte: [o.__delitem__(k) for k in ("/ActualText", "/Alt", "/E", "/T", "/K") if k in o]
    if solo and "/Names" in R:
        for k in ("/EmbeddedFiles", "/JavaScript"):
            if k in R.Names: del R.Names[k]
    pdf.remove_unreferenced_resources()


def pota_indice(pdf, via):
    """toglie le voci che via(voce) indica, con tutto quello che hanno sotto"""
    visti = set()
    def giu(padre):
        buoni = []; o = prendi(padre, "/First")
        while o is not None and og(o) not in visti and len(visti) < 50000:
            visti.add(og(o)); dopo = prendi(o, "/Next")
            if via(o): svuota(o)
            else: giu(o); buoni.append(o)
            o = dopo
        for k in ("/First", "/Last", "/Count"):
            if k in padre: del padre[k]
        for i, o in enumerate(buoni):
            for k, j in (("/Prev", i - 1), ("/Next", i + 1)):
                if 0 <= j < len(buoni): o[k] = buoni[j]
                elif k in o: del o[k]
        if buoni: padre.First, padre.Last, padre.Count = buoni[0], buoni[-1], len(buoni)
    giu(pdf.Root.Outlines)


# ── nascondere davvero ──
def fuori(cmd, t=90):
    try: r = subprocess.run(LIMITI + cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=t)
    except subprocess.TimeoutExpired: raise Guaio("tempo")
    if r.returncode: raise Guaio("verifica")
    return r.stdout


def parole(f, n):
    x = fuori(["pdftotext", "-bbox", "-cropbox", "-f", str(n), "-l", str(n), f, "-"]).decode("utf-8", "replace"); import html
    return [(float(a), float(b), float(c), float(d), html.unescape(t)) for a, b, c, d, t in re.findall(r'<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(.*?)</word>', x)]


def copri(pdf, dove, pagine, cartella):
    """la pagina diventa un'immagine con i riquadri neri dentro: sotto non resta niente, né testo né disegni né campi"""
    qt()
    from PySide6.QtCore import QBuffer, QIODevice, QRectF, Qt
    from PySide6.QtGui import QImage, QPainter
    f1 = os.path.join(cartella, "passo.pdf"); frasi = []
    try:
        pdf.save(f1, encryption=False); os.chmod(f1, 0o600); pdf.close(); pdf = apri_file(f1)
        for i, ss in dove.items():
            o = pdf.pages[i].obj; v = Vista(o); g = int(pagine[i].get("g", 0)) % 360; rr = []
            bw, bh = (v.h, v.w) if g % 180 else (v.w, v.h)          # la pagina prima del giro dato qui
            for s in ss:
                a = [{0: (x, y), 90: (bh - y, x), 180: (bw - x, bh - y), 270: (y, bw - x)}[g] for x, y in ((s["x"], s["y"]), (s["x"] + s["w"], s["y"] + s["h"]))]
                rr.append((min(a[0][0], a[1][0]) - .7, min(a[0][1], a[1][1]) - .7, max(a[0][0], a[1][0]) + .7, max(a[0][1], a[1][1]) + .7))
            pp = parole(f1, i + 1)
            for x0, y0, x1, y1 in rr:
                t = [w[4] for w in pp if w[0] < x1 and w[2] > x0 and w[1] < y1 and w[3] > y0]
                if t: frasi.append(" ".join(t)); frasi += [w for w in t if len(w) > 3 and (w[0].isupper() or any(c.isdigit() for c in w))]
            k = min(200 / 72, math.sqrt(16e6 / (v.w * v.h))); W, H = max(1, round(v.w * k)), max(1, round(v.h * k))
            b = fuori(["pdftoppm", "-q", "-cropbox", "-f", str(i + 1), "-l", str(i + 1), "-scale-to-x", str(W), "-scale-to-y", str(H), f1]); im = QImage.fromData(b, "PPM")
            if im.isNull(): raise Guaio("verifica")
            im = im.convertToFormat(QImage.Format.Format_RGB32); W, H = im.width(), im.height(); p = QPainter(im); p.setRenderHint(QPainter.RenderHint.Antialiasing, False)
            for x0, y0, x1, y1 in rr: X, Y = math.floor(x0 * W / v.w), math.floor(y0 * H / v.h); p.fillRect(X, Y, math.ceil(x1 * W / v.w) - X, math.ceil(y1 * H / v.h) - Y, Qt.GlobalColor.black)
            p.end(); u = QBuffer(); u.open(QIODevice.OpenModeFlag.WriteOnly); im.save(u, "JPG", 88)
            for a in list(prendi(o, "/Annots", [])):
                if og(a) != (0, 0) and str(prendi(a, "/Subtype")) != "/Widget": svuota(a)
            su = o.Parent; w, h = v.w, v.h
            for k_ in list(o.keys()):
                if k_ not in ("/Type", "/Parent"): del o[k_]
            o.Parent = su; o.MediaBox = Array([0, 0, round(w, 3), round(h, 3)]); o.CropBox = Array(list(o.MediaBox)); o.Rotate = 0
            o.Resources = Dictionary(XObject=Dictionary(Im=pdf.make_indirect(Stream(pdf, bytes(u.data()), Type=Name.XObject, Subtype=Name.Image, Width=W, Height=H, ColorSpace=Name.DeviceRGB, BitsPerComponent=8, Filter=Name.DCTDecode))))
            o.Contents = pdf.make_indirect(Stream(pdf, f"q {w:.3f} 0 0 {h:.3f} 0 0 cm /Im Do Q".encode()))
        if "/AcroForm" in pdf.Root: pota(pdf); [pdf.Root.AcroForm.__delitem__(k) for k in ("/XFA",) if k in pdf.Root.AcroForm]
        # quello che ripete il testo fuori dalle pagine: proprietà, struttura per i lettori, allegati, script
        R = pdf.Root
        for k in ("/Metadata", "/StructTreeRoot", "/MarkInfo", "/PieceInfo", "/OpenAction", "/AA", "/Threads", "/SpiderInfo"):
            if k in R: del R[k]
        if "/Names" in R: [R.Names.__delitem__(k) for k in ("/EmbeddedFiles", "/JavaScript", "/AlternatePresentations", "/Renditions") if k in R.Names]
        if "/AF" in R: del R["/AF"]
        svuota(pdf.docinfo); piatto = lambda t: re.sub(r"\s+", " ", t).casefold(); chiavi = {piatto(t) for t in frasi if len(t) > 2}
        if "/Outlines" in R: pota_indice(pdf, lambda o: any(c in piatto(testo(prendi(o, "/Title", ""), 500)) for c in chiavi))
        for p in pdf.pages: [p.obj.__delitem__(k) for k in ("/PieceInfo", "/Thumb", "/B") if k in p.obj]
        pdf.remove_unreferenced_resources(); f2 = os.path.join(cartella, "passo2.pdf"); pdf.save(f2, encryption=False); os.chmod(f2, 0o600); pdf.close()
        t = fuori(["pdftotext", "-q", f2, "-"], 240).decode("utf-8", "replace").split("\f")
        for i in dove:
            if t[i].strip(): raise Guaio("nascondi")
        altrove = []
        for c in dict.fromkeys(frasi):
            pg = [i + 1 for i, x in enumerate(t) if len(c) > 3 and piatto(c) in piatto(x)]
            if pg and not any(piatto(c) in piatto(y["t"]) for y in altrove): altrove.append({"t": c[:80], "pagine": pg[:30]})
        dati = open(f2, "rb").read(); pdf = Pdf.open(io.BytesIO(dati)); return pdf, {"coperte": len(dove), "altrove": altrove[:6]}
    finally:
        for n in ("passo.pdf", "passo2.pdf"):
            try: os.unlink(os.path.join(cartella, n))
            except OSError: pass


# ── più leggero ──
def alleggerisci(pdf, livello):
    qt()
    from PySide6.QtCore import QBuffer, QIODevice, Qt
    from PySide6.QtGui import QImage
    lato, qual = {"poco": (2200, 82), "medio": (1500, 72), "tanto": (1000, 55)}.get(livello, (1500, 72)); F = QImage.Format; masc = set()
    for o in pdf.objects:
        if isinstance(o, Stream) and "/SMask" in o: masc.add(og(o.SMask))
    for o in pdf.objects:
        try:
            if not isinstance(o, Stream) or str(prendi(o, "/Subtype")) != "/Image" or og(o) in masc or prendi(o, "/ImageMask") or "/Decode" in o or "/Mask" in o: continue
            w, h = int(o.Width), int(o.Height); cs = o.ColorSpace; fil = prendi(o, "/Filter"); fil = str(fil[0]) if isinstance(fil, Array) and len(fil) == 1 else str(fil)
            if w * h < 40000 or w * h > 1.2e8 or int(num(prendi(o, "/BitsPerComponent", 8))) != 8: continue
            n = {"/DeviceRGB": 3, "/DeviceGray": 1, "/CalRGB": 3, "/CalGray": 1}.get(str(cs[0]) if isinstance(cs, Array) and str(cs[0]) != "/ICCBased" else str(cs) if isinstance(cs, Name) else "") or (int(cs[1].N) if isinstance(cs, Array) and str(cs[0]) == "/ICCBased" else 0)
            if n not in (1, 3): continue
            grezzi = len(o.read_raw_bytes())
            if fil == "/DCTDecode": im = QImage.fromData(o.read_raw_bytes(), "JPG")
            elif fil in ("/FlateDecode", "/LZWDecode", "/RunLengthDecode", "None"): b = o.read_bytes(); im = QImage(b, w, h, w * n, F.Format_RGB888 if n == 3 else F.Format_Grayscale8).copy() if len(b) >= w * h * n else QImage()
            else: continue
            if im.isNull() or (n == 1) != (im.format() == F.Format_Grayscale8): continue
            if max(w, h) > lato: im = im.scaled(lato, lato, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
            im = im.convertToFormat(F.Format_Grayscale8 if n == 1 else F.Format_RGB888); u = QBuffer(); u.open(QIODevice.OpenModeFlag.WriteOnly); im.save(u, "JPG", qual); j = bytes(u.data()); m = re.search(rb"\xff[\xc0-\xc2]..\x08....(.)", j, re.S)
            if len(j) > grezzi * .9 or not m or m[1][0] != n: continue
            o.write(j, filter=Name.DCTDecode); o.Width, o.Height, o.BitsPerComponent = im.width(), im.height(), 8
        except Exception: continue
    for p in pdf.pages: [p.obj.__delitem__(k) for k in ("/Thumb", "/PieceInfo") if k in p.obj]
    pdf.remove_unreferenced_resources()


def foto(q):
    """un'immagine diventa una pagina: si ridisegna, così posizione e dati nascosti della foto restano fuori"""
    qt()
    from PySide6.QtCore import QBuffer, QIODevice, QSize, Qt
    from PySide6.QtGui import QImage, QImageReader, QPainter
    r = QImageReader(q["file"]); r.setAutoTransform(True); d = r.size()
    if d.isValid() and max(d.width(), d.height()) > 4000: r.setScaledSize(d.scaled(QSize(4000, 4000), Qt.AspectRatioMode.KeepAspectRatio))
    i = r.read()
    if i.isNull(): raise Guaio("immagine")
    if i.hasAlphaChannel(): f = QImage(i.size(), QImage.Format.Format_RGB32); f.fill(Qt.GlobalColor.white); p = QPainter(f); p.drawImage(0, 0, i); p.end(); i = f
    i = i.convertToFormat(QImage.Format.Format_RGB888); w, h = i.width(), i.height(); u = QBuffer(); u.open(QIODevice.OpenModeFlag.WriteOnly); i.save(u, "JPG", 92); k = 841.89 / max(w, h); W, H = round(w * k, 2), round(h * k, 2)
    pdf = Pdf.new(); im = Stream(pdf, bytes(u.data()), Type=Name.XObject, Subtype=Name.Image, Width=w, Height=h, ColorSpace=Name.DeviceRGB, BitsPerComponent=8, Filter=Name.DCTDecode)
    pdf.pages.append(pikepdf.Page(pdf.make_indirect(Dictionary(Type=Name.Page, MediaBox=Array([0, 0, W, H]), Resources=Dictionary(XObject=Dictionary(Im=pdf.make_indirect(im))), Contents=pdf.make_indirect(Stream(pdf, f"q {W} 0 0 {H} 0 0 cm /Im Do Q".encode()))))))
    pdf.save(q["esci"]); os.chmod(q["esci"], 0o600); return {"pagine": [[W, H]]}


COSE = {"apri": apri, "componi": componi, "foto": foto}


def main():
    fuori_ = os.fdopen(os.dup(1), "w", encoding="utf-8"); os.dup2(2, 1)          # quello che scrivono le librerie non finisce fra le risposte
    import logging; logging.disable(logging.CRITICAL)
    for riga in sys.stdin:
        q = {}
        try: q = json.loads(riga); r = {"ok": True, **COSE[q["cosa"]](q)}
        except Guaio as x: r = {"ok": False, "perche": str(x)}
        except MemoryError: r = {"ok": False, "perche": "grande"}
        except OSError as x: r = {"ok": False, "perche": "disco" if x.errno in (28, 13, 30, 122) else "rotto"}
        except Exception as x:
            r = {"ok": False, "perche": "rotto"}
            if os.environ.get("PARLA"): import traceback; traceback.print_exc()
        fuori_.write(json.dumps(r) + "\n"); fuori_.flush()


if __name__ == "__main__": main()
