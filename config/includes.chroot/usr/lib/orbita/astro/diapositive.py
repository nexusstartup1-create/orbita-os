"""Scrive un file .pptx vero, tutto modificabile, impaginato come lo farebbe un grafico.   scrivi(percorso, titolo, sotto, diapositive, fonti, lingua, copertina, stile)
Una diapositiva è {titolo, punti: [testo], foto: {file, largo, alto, png, didascalia} | None, fonti: [(testo, indirizzo)], note}, oppure con "tipo":
  linea (date: [(anno, testo)]) · scheda (dati: [(che cosa, valore)]) · grafico (grafico: {tipo, titolo, nomi, serie, num}) · ricorda (punti).
La composizione (piena, cifra, mosaico, affianco, frase, elenco) la sceglie il contenuto: un numero forte diventa gigante, una foto grande prende tutto lo schermo.
Mai due uguali di fila.  Ogni pezzo entra con la sua animazione e fra una diapositiva e l'altra c'è Morph, con la dissolvenza per chi non ce l'ha."""
import os, re, struct, tempfile, zipfile
from xml.sax.saxutils import escape, quoteattr

EMU = 12700; W, H = 960, 540                                              # in punti: 13,33 × 7,5 pollici
X = None                                                                  # foglio.py, per i grafici: lo mette lavori.py
NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
T = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'; REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
BIANCO = "FFFFFF"
e = lambda t: escape("".join(c for c in str(t) if c >= " " or c == "\t"))

# le direzioni grafiche.  T e B: caratteri dei titoli e del testo · alto: titoli maiuscoli · spazio: fra le lettere, in centesimi di punto · tondo: gli angoli dei riquadri
STILI = {
    "orbita":    dict(T="Space Grotesk", B="Manrope", grasso=True, alto=False, spazio=-100, riga=90, massimo=64, fondo="FFFFFF", carta="EAF2FE", inch="0E1A33", tenue="5A6679", acc="1F7CF0", due="FF8A2A", scuro="0C1F52", suscuro="BFD5FA", filo="CFDDF1", tondo=.07),
    "rivista":   dict(T="Noto Serif Display", B="Inter", grasso=True, alto=False, spazio=-80, riga=92, massimo=72, fondo="F6F1E7", carta="EAE1D0", inch="1B1613", tenue="6E6257", acc="A8281C", due="C28F2C", scuro="1E1916", suscuro="D9CDBB", filo="CFC3AE", tondo=0),
    "manifesto": dict(T="Bebas Neue", B="Inter", grasso=True, alto=True, spazio=0, riga=84, massimo=96, fondo="F3F2EE", carta="E3E1DA", inch="0B0B0B", tenue="5C5A55", acc="E3170A", due="0B0B0B", scuro="0B0B0B", suscuro="D6D3CB", filo="C6C3BA", tondo=0),
    "notte":     dict(T="Inter Display", B="Inter", grasso=True, alto=False, spazio=-150, riga=92, massimo=66, fondo="0A0F1C", carta="172036", inch="F3F6FC", tenue="9DABC4", acc="3E8BFF", due="FF9440", scuro="050812", suscuro="B4C3DE", filo="2A3753", tondo=.05),
}
_ADATTI = (("manifesto", r"calci\w*|squadra|sport\w*|campion\w+|atlet\w+|pilot\w|formula 1|automobil\w+|motocicl\w+|olimpi\w+|basket|pallacanestro|tennis\w*|cicli\w+|pugil\w+|musical\w*|cantant\w+|rapper|gruppo rock|band|album|concert\w|videogioc\w+|football\w*|racing|driver|singer|rock band|video game|basketball|championship"),
           ("notte", r"spazi\w+|astronom\w+|galassi\w+|stell[ae]|pianet[ai]|sistema solare|buc(?:o|hi) ner\w|universo|cosmolog\w+|fisic[ao]|quantistic\w+|intelligenza artificiale|informatic\w+|computer|software|internet|tecnolog\w+|robot\w*|film|cinema\w*|regista|space|astronom\w+|galaxy|star|planet|black hole|physics|quantum|artificial intelligence|technology|movie|director|ocean\w+|abiss\w+"),
           ("rivista", r"storic\w|storia|guerr[ae]|battagli[ae]|imperator\w+|impero|re d\w+|regin[ae]|rivoluzion\w+|politic[oi]|generale|pittor\w+|pittura|scultor\w+|architett\w+|artist\w+|rinasciment\w+|barocc\w+|scrittor\w+|poet\w+|romanz\w+|filosof\w+|letterat\w+|civilt\w+|antic\w+|medioev\w+|mitolog\w+|religio\w+|cucina|gastronom\w+|moda|vino|war|battle|emperor|empire|king|queen|revolution|painter|sculptor|writer|poet|philosoph\w+|ancient|medieval|history|fashion|cuisine"))
def adatto(testo):
    """lo stile che sta bene con un argomento: lo dicono le prime parole della voce, e chi viene prima conta di più"""
    t = testo.lower()[:700]; v = {}
    for n, p in _ADATTI:
        for m in re.finditer(rf"\b(?:{p})\b", t): v[n] = v.get(n, 0) + 1 / (1 + m.start() / 120)
    return max(v, key=v.get) if v and max(v.values()) > .3 else "orbita"


S = STILI["orbita"]                                                       # quello di adesso: lo cambia scrivi()


def _xf(x, y, w, h): return f'<a:xfrm><a:off x="{round(x * EMU)}" y="{round(y * EMU)}"/><a:ext cx="{round(w * EMU)}" cy="{round(h * EMU)}"/></a:xfrm>'
def _pieno(c, a=100): return f'<a:solidFill><a:srgbClr val="{c}">' + (f'<a:alpha val="{round(a * 1000)}"/>' if a < 100 else "") + "</a:srgbClr></a:solidFill>"
def _velo(c, tappe, angolo): return '<a:gradFill rotWithShape="1"><a:gsLst>' + "".join(f'<a:gs pos="{p * 1000}"><a:srgbClr val="{c}"><a:alpha val="{a * 1000}"/></a:srgbClr></a:gs>' for p, a in tappe) + f'</a:gsLst><a:lin ang="{angolo * 60000}" scaled="0"/></a:gradFill>'
def _misto(a, b, k): return "".join(f"{round(int(a[i:i + 2], 16) * (1 - k) + int(b[i:i + 2], 16) * k):02X}" for i in (0, 2, 4))


# ── quanto è largo un testo: si legge dal carattere vero, così i titoli possono essere enormi senza uscire dal bordo ──
DOVE = ("/usr/share/fonts/truetype/orbita-bundled/", "/usr/share/fonts/truetype/noto/", "/usr/share/fonts/opentype/inter/", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../../share/fonts/truetype/orbita-bundled/"))
FILE = {"Space Grotesk": ("orbita/SpaceGrotesk.ttf", 1.07), "Manrope": ("orbita/Manrope.ttf", 1.06), "Bebas Neue": ("BebasNeue-Bold.otf", 1), "Noto Serif Display": ("NotoSerifDisplay-Bold.ttf", 1), "Inter": ("Inter-SemiBold.otf", 1), "Inter Display": ("InterDisplay-Bold.otf", 1)}
MEDIA = {"Bebas Neue": .43, "Noto Serif Display": .64, "Space Grotesk": .62, "Inter Display": .61}; _LARGHE = {}


def _tavola(font):
    if font in _LARGHE: return _LARGHE[font]
    v = {}
    try:
        f, k = FILE[font]; p = next(d + f for d in DOVE if os.path.exists(d + f)); b = open(p, "rb").read(); t = {b[12 + 16 * i:16 + 16 * i].decode("latin1"): struct.unpack(">I", b[20 + 16 * i:24 + 16 * i])[0] for i in range(struct.unpack(">H", b[4:6])[0])}
        em = struct.unpack(">H", b[t["head"] + 18:t["head"] + 20])[0]; nh = struct.unpack(">H", b[t["hhea"] + 34:t["hhea"] + 36])[0]; c = t["cmap"]
        for i in range(struct.unpack(">H", b[c + 2:c + 4])[0]):
            q = c + struct.unpack(">I", b[c + 8 + 8 * i:c + 12 + 8 * i])[0]
            if struct.unpack(">H", b[q:q + 2])[0] != 4: continue
            n = struct.unpack(">H", b[q + 6:q + 8])[0] // 2; H_ = lambda o, k_: struct.unpack(f">{n}H", b[q + o:q + o + 2 * n]); fi, da, de, ro = H_(14, 0), H_(16 + 2 * n, 0), H_(16 + 4 * n, 0), H_(16 + 6 * n, 0)
            for ch in range(32, 0x2030):
                j = next((j for j in range(n) if fi[j] >= ch), None)
                if j is None or da[j] > ch: continue
                g = (ch + de[j]) & 0xFFFF if not ro[j] else (lambda z: (z + de[j]) & 0xFFFF if z else 0)(struct.unpack(">H", b[(o := q + 16 + 6 * n + 2 * j + ro[j] + 2 * (ch - da[j])):o + 2])[0])
                m = t["hmtx"] + 4 * min(g, nh - 1); v[chr(ch)] = struct.unpack(">H", b[m:m + 2])[0] / em * k
            break
    except (StopIteration, OSError, KeyError, struct.error, IndexError): v = {}
    _LARGHE[font] = v; return v


def largo(t, c, font): v = _tavola(font); m = MEDIA.get(font, .57); return sum(v.get(x, m) for x in t) * c
def _righe(t, c, w, font):
    n, r = 1, 0.; sp = largo(" ", c, font)
    for p in t.split():
        l = largo(p, c, font)
        if l > w: return 99                                                # una parola sola non ci sta: più piccolo
        if r and r + sp + l > w: n += 1; r = l
        else: r += (sp if r else 0) + l
    return n
def spezza(t, c, w, font):
    """le righe di un titolo, decise qui: così chi impagina dopo non le conta diverse"""
    v = []
    for p in t.split():
        if v and largo(v[-1] + " " + p, c, font) <= w: v[-1] += " " + p
        else: v.append(p)
    return v
def misura(t, w, h, font, massimo, minimo=11, riga=1.0, righe=99):
    """(corpo, righe): il carattere più grande con cui il testo sta nel riquadro"""
    c = massimo
    while c > minimo:
        n = _righe(t, c, w * .97, font)
        if n <= righe and n * c * riga * 1.18 <= h: return c, n
        c -= 1 if c < 40 else 2
    return minimo, _righe(t, minimo, w, font)


INTERA = re.compile(r"\b(?:att[oi]|monet[ae]|mapp[ae]|cart(?:a|e|ina) |schema|grafico|diagramma|document[oi]|manoscritt|lettera|coins?|map|chart|diagram|manuscript|letter|certificate)\b", re.I)      # queste, tagliate, non si leggono più
def _disegno(f): return f.get("png") or f["largo"] / f["alto"] > (1.1 if INTERA.search(f.get("didascalia") or "") else 2.4)
_CIFRA = re.compile(r"(?<![\d.,])(?:[€$£]\s?)?\d+(?:[.,]\d+)*\s?(?:%|per cento|percent\b|(?:milioni|miliardi|mila|million|billion|thousand)\b(?:\s?(?:di (?:euro|dollari)|€|euro|dollars))?|(?:km²|km|metri|chilometri|kg|tonnellate|anni|ore|°C|kilometres|metres|tonnes|years|hours)(?!\w))|(?<![\d.,])\d{1,3}(?:[.,  ]\d{3})+(?![\d.,]*\d)", re.I)
_FORTE = re.compile(rf"{_CIFRA.pattern}|\b(?:1\d{{3}}|20\d\d)\b", re.I)
def cifra(p): m = _CIFRA.search(p); return " ".join(m[0].split()) if m else ""


class _Dia:
    def __init__(s, L): s.n = 1; s.x = []; s.rel = [("slideLayout", "../slideLayouts/slideLayout1.xml", "")]; s.L = "it-IT" if L == "it" else "en-US"; s.nota = ""; s.moti = []
    def _id(s): s.n += 1; return s.n
    def _collega(s, u):
        s.rel.append(("hyperlink", u, ' TargetMode="External"')); return f"rId{len(s.rel)}"
    def entra(s, come, dopo=0): s.moti.append((s.n, come, dopo))                       # l'ultimo pezzo messo: sale | appare | cresce | destra | basso

    def forma(s, x, y, w, h, colore, tipo="rect", nome="Forma", tondo=None, contorno=None, alfa=100, velo=None):
        av = f'<a:avLst><a:gd name="adj" fmla="val {round(tondo * 100000)}"/></a:avLst>' if tondo else "<a:avLst/>"; tipo = "roundRect" if tondo else tipo
        pieno = velo or (_pieno(colore, alfa) if not contorno else "<a:noFill/>"); ln = f'<a:ln w="{round(contorno * EMU)}">{_pieno(colore, alfa)}</a:ln>' if contorno else "<a:ln><a:noFill/></a:ln>"
        s.x.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{s._id()}" name="{nome}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>{_xf(x, y, w, h)}<a:prstGeom prst="{tipo}">{av}</a:prstGeom>{pieno}{ln}</p:spPr></p:sp>')

    def testo(s, x, y, w, h, righe, corpo, colore=None, font=None, grasso=False, posto="", ancora="t", dopo=0, riga=100, nome="Testo", lato="l", corsivo=False, spazio=0, forte=None, alfa=100):
        """righe: testo oppure (testo, indirizzo).  forte: il colore con cui spiccano numeri e date"""
        colore = colore or S["inch"]; font = font or S["B"]; p = ""
        def pezzo(t, c, b, col=""): return f'<a:r><a:rPr lang="{s.L}" sz="{round(corpo * 100)}" b="{int(b)}" i="{int(corsivo)}"{f" spc={chr(34)}{spazio}{chr(34)}" if spazio else ""} dirty="0">{_pieno(c, alfa)}<a:latin typeface="{font}"/><a:ea typeface="{font}"/><a:cs typeface="{font}"/>{col}</a:rPr><a:t>{e(t)}</a:t></a:r>'
        for r in righe:
            t, u = r if isinstance(r, tuple) else (r, ""); c = _link(s._collega(u)) if u else ""; z = 0; q = ""
            if forte:
                for m in _FORTE.finditer(t): q += (pezzo(t[z:m.start()], colore, grasso) if m.start() > z else "") + pezzo(m[0], forte, True); z = m.end()
            q += pezzo(t[z:], colore, grasso, c) if t[z:] or not q else ""
            p += f'<a:p><a:pPr marL="0" indent="0" algn="{lato}"><a:lnSpc><a:spcPct val="{riga * 1000}"/></a:lnSpc><a:spcBef><a:spcPts val="0"/></a:spcBef><a:spcAft><a:spcPts val="{dopo * 100}"/></a:spcAft><a:buNone/></a:pPr>{q}</a:p>'
        s.x.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{s._id()}" name="{nome}"/><p:cNvSpPr{"" if posto else " txBox=" + chr(34) + "1" + chr(34)}/><p:nvPr>{posto}</p:nvPr></p:nvSpPr><p:spPr>{_xf(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
                   f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="{ancora}"><a:noAutofit/></a:bodyPr><a:lstStyle/>{p}</p:txBody></p:sp>')

    def titolo(s, x, y, w, h, t, colore=None, massimo=None, ancora="t", righe=3, posto=True):
        """il titolo, grande quanto si può → quanto è alto"""
        t = t.upper() if S["alto"] else t; k = S["riga"] / 100; c, n = misura(t, w, h, S["T"], massimo or S["massimo"], 20, k, righe)
        s.testo(x, y, w, h, [t], c, colore, S["T"], S["grasso"], TITOLO if posto else "", ancora, riga=S["riga"], nome="Titolo", spazio=S["spazio"] if c > 26 else 0); return n * c * k * 1.18

    def foto(s, x, y, w, h, f, media, tondo=0, descr="", forma="rect"):
        """riempie il riquadro senza deformarla: taglia ai lati, o sotto (nei ritratti la testa sta in alto)"""
        a, b = f["largo"] / f["alto"], w / h; l = t = d = g = 0
        if _disegno(f):                                                    # disegni e schemi: interi, su un fondo chiaro
            s.forma(x, y, w, h, "FFFFFF" if S["fondo"] != "FFFFFF" else S["carta"], nome="Fondo", tondo=tondo); k = min((w - 40) / f["largo"], (h - 40) / f["alto"]); x, y, w, h = x + (w - f["largo"] * k) / 2, y + (h - f["alto"] * k) / 2, f["largo"] * k, f["alto"] * k; b = a; tondo = 0; forma = "rect"
        if a > b: l = d = round((1 - b / a) / 2 * 100000)
        else: k = 1 - a / b; t = round(k * .18 * 100000); g = round(k * .82 * 100000)
        s.rel.append(("image", "../media/" + media, "")); n = len(s.rel); geo = f'<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val {round(tondo * 100000)}"/></a:avLst></a:prstGeom>' if tondo else f'<a:prstGeom prst="{forma}"><a:avLst/></a:prstGeom>'
        s.x.append(f'<p:pic><p:nvPicPr><p:cNvPr id="{s._id()}" name="Foto" descr={quoteattr(e(descr))}/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId{n}"/><a:srcRect l="{l}" t="{t}" r="{d}" b="{g}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr>{_xf(x, y, w, h)}{geo}</p:spPr></p:pic>')

    def fonti(s, x, y, w, prima, v, colore, dida=""):
        """una riga piccola in fondo: che cosa si vede nella foto e da dove viene il testo"""
        c = lambda t, u="": f'<a:r><a:rPr lang="{s.L}" sz="900" dirty="0">{_pieno(colore)}<a:latin typeface="{S["B"]}"/>' + (_link(s._collega(u)) if u else "") + f"</a:rPr><a:t>{e(t)}</a:t></a:r>"
        r = ([c(dida)] if dida else []) + ([c(prima) + c("  ·  ").join(c(a, u) for a, u in v)] if v else [])
        if r: s.x.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{s._id()}" name="Fonte"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>{_xf(x, y, w, 26)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr><p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="b"><a:noAutofit/></a:bodyPr><a:lstStyle/>{"".join(f"<a:p>{z}</a:p>" for z in r)}</p:txBody></p:sp>')

    def grafico(s, x, y, w, h, n, descr):
        s.rel.append(("chart", f"../charts/chart{n}.xml", "")); s.x.append(f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{s._id()}" name="Grafico" descr={quoteattr(e(descr))}/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr>{_xf(x, y, w, h).replace("a:xfrm", "p:xfrm")}<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" r:id="rId{len(s.rel)}"/></a:graphicData></a:graphic></p:graphicFrame>')

    # ── il movimento: parte da solo appena la diapositiva è arrivata, un pezzo dopo l'altro ──
    def _tempi(s):
        if not s.moti: return ""
        k = [2]
        def i(): k[0] += 1; return k[0]
        def passo(sp, come, dopo, primo):
            preset, cl = {"appare": (10, 0), "sale": (42, 0), "cresce": (53, 0), "destra": (22, 8), "basso": (22, 4)}[come]; bers = f'<p:tgtEl><p:spTgt spid="{sp}"/></p:tgtEl>'; dur = 700 if come in ("sale", "cresce") else 600
            anima = lambda attr, da, a, d=dur: f'<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="{i()}" dur="{d}" decel="100000" fill="hold"/>{bers}<p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr><p:tavLst><p:tav tm="0"><p:val><p:strVal val="{da}"/></p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="{a}"/></p:val></p:tav></p:tavLst></p:anim>'
            io = i(); c = f'<p:set><p:cBhvr><p:cTn id="{i()}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>{bers}<p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>'
            filtro = {"destra": "wipe(left)", "basso": "wipe(down)"}.get(come, "fade"); c += f'<p:animEffect transition="in" filter="{filtro}"><p:cBhvr><p:cTn id="{i()}" dur="{dur}"/>{bers}</p:cBhvr></p:animEffect>'
            if come == "sale": c += anima("ppt_x", "#ppt_x", "#ppt_x") + anima("ppt_y", "#ppt_y+.06", "#ppt_y")
            if come == "cresce": c += anima("ppt_w", "#ppt_w*0.8", "#ppt_w") + anima("ppt_h", "#ppt_h*0.8", "#ppt_h")
            return f'<p:par><p:cTn id="{io}" presetID="{preset}" presetClass="entr" presetSubtype="{cl}" fill="hold" nodeType="{"afterEffect" if primo else "withEffect"}"><p:stCondLst><p:cond delay="{dopo}"/></p:stCondLst><p:childTnLst>{c}</p:childTnLst></p:cTn></p:par>'
        a, b = i(), i(); v = "".join(passo(*m, not n) for n, m in enumerate(s.moti))
        return ('<p:timing><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
                f'<p:par><p:cTn id="{a}" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond></p:stCondLst><p:childTnLst><p:par><p:cTn id="{b}" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>{v}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par>'
                '</p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>')

    def xml(s, sfondo):
        cambio = '<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"><mc:Choice xmlns:p159="http://schemas.microsoft.com/office/powerpoint/2015/09/main" Requires="p159"><p:transition spd="slow" p14:dur="1100" xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main"><p159:morph option="byObject"/></p:transition></mc:Choice><mc:Fallback><p:transition spd="med"><p:fade/></p:transition></mc:Fallback></mc:AlternateContent>'
        return T + f'<p:sld {NS}><p:cSld><p:bg><p:bgPr>{_pieno(sfondo)}<a:effectLst/></p:bgPr></p:bg><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>{"".join(s.x)}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>{cambio}{s._tempi()}</p:sld>'
    def rels(s): return _rels([(REL + t, d, x) for t, d, x in s.rel])


def _link(r): return f'<a:hlinkClick r:id="{r}"><a:extLst><a:ext uri="{{A12FA001-AC4F-418D-AE19-62706E023703}}"><ahyp:hlinkClr xmlns:ahyp="http://schemas.microsoft.com/office/drawing/2018/hyperlinkcolor" val="tx"/></a:ext></a:extLst></a:hlinkClick>'
def _rels(v): return T + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(f'<Relationship Id="rId{i}" Type="{t}" Target={quoteattr(d)}{x}/>' for i, (t, d, x) in enumerate(v, 1)) + "</Relationships>"
TITOLO, CORPO = '<p:ph type="title"/>', '<p:ph type="body" idx="1"/>'


# ── le composizioni ──
class _Regia:
    """impagina una diapositiva dopo l'altra e ricorda che cosa ha appena usato"""
    def __init__(s, lingua, mette, tema): s.L = lingua; s.mette = mette; s.tema = tema; s.usate = []; s.sx = False
    def t(s, a, b): return a if s.L == "it" else b
    def pianeta(s, d, x, y, r, colore=None): d.forma(x - r, y - r, 2 * r, 2 * r, colore or S["due"], "ellipse", "!!pianeta")      # stesso nome su ogni diapositiva: con Morph viaggia da una all'altra
    def foto(s, d, x, y, w, h, f, tondo=None, forma="rect"): d.foto(x, y, w, h, f, s.mette(f), S["tondo"] if tondo is None else tondo, f.get("didascalia") or s.tema, forma)
    def testata(s, d, x, n, m, w, col=None):
        col = col or S["tenue"]; d.testo(m, 30, 40, 16, [f"{n:02d}"], 11, S["acc"] if col == S["tenue"] else BIANCO, S["B"], True, nome="Numero"); d.testo(m + 30, 30, w - 30, 16, [s.tema if len(s.tema) < 60 else s.tema[:58] + "…"], 11, col, nome="Argomento")
    def piede(s, d, x, m, w, col=None, y=500):
        fo = x.get("fonti") or ([x["fonte"]] if x.get("fonte") else []); q = (84, 42, 30)[min(2, max(0, len(fo) - 1))] if w > 420 else (60, 26, 18)[min(2, max(0, len(fo) - 1))]; f = x.get("foto"); dd = (f or {}).get("didascalia") or ""; k = max(40, int(w / 4.9))
        d.fonti(m, y, w, s.t("Fonti: ", "Sources: ") if len(fo) > 1 else s.t("Fonte: ", "Source: "), [(a if len(a) <= q else a[:q - 1] + "…", u) for a, u in fo], col or S["tenue"], s.t("Nella foto: ", "Pictured: ") + (dd if len(dd) < k else dd[:k].rsplit(" ", 1)[0] + "…") if dd else "")
    def punti(s, d, x, y, w, h, punti, massimo=21, col=None, forte=None, filo=None):
        """un punto per riga, fra un filo e l'altro"""
        n = max(1, len(punti)); c = min(massimo, *(misura(p, w - 34, h / n - 20, S["B"], massimo, 11, 1.12)[0] for p in punti)); col = col or S["inch"]
        alte = [_righe(p, c, (w - 34) * .97, S["B"]) * c * 1.32 + 24 for p in punti]; k = min(1.25, h / max(1, sum(alte))); a0 = y
        for i, (p, a) in enumerate(zip(punti, alte)):
            d.forma(x, a0, w, 1, filo or S["filo"], nome="Filo"); d.entra("destra", 250 + 130 * i); d.testo(x, a0 + 12, 26, 20, [str(i + 1)], 12, forte or S["acc"], S["B"], True, nome="Cifra"); d.entra("appare", 300 + 130 * i)
            d.testo(x + 34, a0 + 10, w - 34, a * k - 12, [p], c, col, riga=112, nome="Punto", forte=forte or S["acc"]); d.entra("sale", 300 + 130 * i); a0 += a * k

    def scegli(s, x, i):
        f = x.get("foto"); p = x["punti"]; ultima = s.usate[-1] if s.usate else ""; conta = s.usate.count
        if not i and f and p and len(p) > 1: return "frase"
        v = []
        if any(cifra(y) for y in p) and conta("cifra") < 2: v.append("cifra")
        if not f: v.append("elenco"); 
        else:
            grande = not _disegno(f) and f["largo"] / f["alto"] > 1.2 and f["largo"] >= 900
            if grande and len(p) <= 3 and max(map(len, p or [""])) < 150: v.append("piena")
            stretti = len(p) > 3 and max(map(len, p)) > 105                 # quattro frasi lunghe nei riquadri verrebbero minuscole
            v += ["affianco"] if stretti else ["mosaico", "affianco"] if conta("mosaico") <= conta("affianco") and len(p) > 1 and not (f["largo"] / f["alto"] < .8) else ["affianco"] + (["mosaico"] if len(p) > 1 else [])
        v = sorted(v, key=lambda z: conta(z) if z != "elenco" else 9)
        return next((z for z in v if z != ultima), v[0])

    def fai(s, x, i):
        d = _Dia(s.L); d.nota = x.get("note", ""); k = x.get("tipo") or s.scegli(x, i); s.usate.append(k); return d, getattr(s, "_" + k)(d, x, i + 1) or S["fondo"]

    def _lato(s, d, f, w=404):
        """la foto alta di fianco: per Orbita un pianeta con la sua orbita, per gli altri un taglio netto"""
        s.sx = not s.sx; a = 0 if s.sx else W - w
        if S is STILI["orbita"] and not _disegno(f):
            cx = 118 if s.sx else W - 118; r = 268; d.forma(cx - r - 34, 270 - r - 34, 2 * r + 68, 2 * r + 68, S["filo"], "ellipse", "!!orbita", contorno=1.25); s.foto(d, cx - r, 270 - r, 2 * r, 2 * r, f, 0, "ellipse"); d.entra("cresce", 0)
            s.pianeta(d, cx + (-1 if not s.sx else 1) * (r + 34) * .86, 270 - (r + 34) * .51, 11)
        elif S["tondo"]: s.foto(d, a + 24, 24, w - 48, H - 48, f); d.entra("appare", 0)
        else: s.foto(d, a, 0, w, H, f, 0); d.entra("destra", 0)
        return (440 if S is STILI["orbita"] else w + 44, W - (440 if S is STILI["orbita"] else w + 44) - 44) if s.sx else (44, W - (440 if S is STILI["orbita"] else w + 44) - 44)

    def _affianco(s, d, x, n):
        m, w = s._lato(d, x["foto"]); s.testata(d, x, n, m, w); a = d.titolo(m, 58, w, 118, x["titolo"], massimo=min(54 if len(x["punti"]) < 4 else 44, S["massimo"])); d.entra("sale", 120)
        y = 58 + min(118, a) + 22; s.punti(d, m, y, w, 484 - y, x["punti"]); s.piede(d, x, m, w)

    def _frase(s, d, x, n):
        """la prima: che cos'è, detto in grande"""
        m, w = s._lato(d, x["foto"], 380); s.testata(d, x, n, m, w); p = x["punti"]; d.testo(m, 58, w, 20, [x["titolo"]], 14, S["acc"], S["B"], True, TITOLO, nome="Titolo"); d.entra("appare", 100)
        c, r = misura(p[0], w, 206, S["T"] if not S["alto"] else S["B"], 38, 18, 1.02); a = r * c * 1.02 * 1.2; d.testo(m, 86, w, 212, [p[0]], c, S["inch"], S["T"] if not S["alto"] else S["B"], True, riga=102, nome="Frase", spazio=-40); d.entra("sale", 200)
        y = 86 + a + 26; s.punti(d, m, y, w, 484 - y, p[1:4], 17) if p[1:] else None; s.piede(d, x, m, w)

    def _cifra(s, d, x, n):
        """un numero grande come mezza diapositiva"""
        p = list(x["punti"]); k = next(i for i, y in enumerate(p) if cifra(y)); q = p.pop(k); num = cifra(q); f = x.get("foto"); w = 560 if f else 872
        if f:
            if S is STILI["orbita"] and not _disegno(f): d.forma(610, 96, 440, 440, "FFFFFF", "ellipse", "!!orbita", contorno=1.25, alfa=35); s.foto(d, 640, 126, 380, 380, f, 0, "ellipse"); d.entra("cresce", 0); s.pianeta(d, 660, 185, 11)
            else: s.foto(d, 640, 24 if S["tondo"] else 0, 296 if S["tondo"] else 320, H - 48 if S["tondo"] else H, f); d.entra("appare", 0)
        fondo = S["scuro"] if S is not STILI["manifesto"] else S["acc"]; s.testata(d, x, n, 44, w, S["suscuro"]); d.titolo(44, 56, w, 44, x["titolo"], S["suscuro"], 28, righe=1); vivo = S["due"] if S is not STILI["manifesto"] else BIANCO
        c, _ = misura(num, w, 210, S["T"], 210, 40, .9, 1); d.testo(40, 104, w + 20, c * 1.12, [num], c, vivo, S["T"], S["grasso"], riga=88, nome="Numero grande", spazio=-300 if c > 90 and not S["alto"] else 0); d.entra("cresce", 150)
        y = 104 + c * 1.12 + 6; c2, r2 = misura(q, w, 80, S["B"], 24, 13, 1.1); d.testo(44, y, w, 84, [q], c2, BIANCO, S["B"], True, riga=110, nome="Che cosa vuol dire"); d.entra("sale", 420); y += r2 * c2 * 1.32 + 22
        if p[:3]:
            z = p[:3 if not f else 2]; l = (w - 24 * (len(z) - 1)) / len(z); c3 = min(16, *(misura(t, l, 478 - y - 12, S["B"], 16, 11, 1.1)[0] for t in z))
            for i, t in enumerate(z): a = 44 + (l + 24) * i; d.forma(a, y, l, 1, S["suscuro"], nome="Filo", alfa=45); d.entra("destra", 600 + 120 * i); d.testo(a, y + 10, l, 482 - y - 10, [t], c3, S["suscuro"], riga=112, nome="Punto", forte=BIANCO); d.entra("sale", 650 + 120 * i)
        s.piede(d, x, 44, w, S["suscuro"]); return fondo

    def _piena(s, d, x, n):
        """la foto è la diapositiva"""
        s.foto(d, 0, 0, W, H, x["foto"], 0); d.forma(0, 0, W, H, S["scuro"], nome="Velo", velo=_velo(S["scuro"], ((0, 55), (22, 12), (45, 34), (72, 88), (100, 97)), 90)); s.testata(d, x, n, 44, 700, BIANCO); p = x["punti"][:3]; l = (872 - 28 * (len(p) - 1)) / max(1, len(p))
        c = min(18, *(misura(t, l, 104, S["B"], 18, 12, 1.12)[0] for t in p)); a = max(_righe(t, c, l * .97, S["B"]) for t in p) * c * 1.32; y = 486 - a - 12
        d.titolo(44, y - 150, 800, 134, x["titolo"], BIANCO, min(76, S["massimo"] + 10), "b", 2); d.entra("sale", 150)
        for i, t in enumerate(p): b = 44 + (l + 28) * i; d.forma(b, y, l, 2, S["due"] if S is not STILI["manifesto"] else S["acc"], nome="Filo"); d.entra("destra", 350 + 130 * i); d.testo(b, y + 12, l, a + 6, [t], c, BIANCO, riga=112, nome="Punto", forte=BIANCO); d.entra("sale", 400 + 130 * i)
        s.piede(d, x, 44, 872, S["suscuro"], 506); return S["scuro"]

    def _mosaico(s, d, x, n):
        """riquadri di misure diverse, incastrati"""
        g = 12; m = 28; r = S["tondo"]; p = x["punti"][:4]; k = len(p); f = x["foto"]; s.sx = not s.sx; wt = 372; wf = W - 2 * m - g - wt; xt, xf = (m, m + wt + g) if s.sx else (m + wf + g, m)
        d.forma(xt, m, wt, 226, S["acc"], nome="Riquadro titolo", tondo=r); d.entra("appare", 0); d.testo(xt + 22, m + 20, 60, 18, [f"{n:02d}"], 12, BIANCO, S["B"], True, nome="Numero"); d.titolo(xt + 22, m + 50, wt - 40, 156, x["titolo"], BIANCO, 50, "b"); d.entra("sale", 120)
        s.foto(d, xf, m, wf, 226, f, r / 1.2 if r else 0); d.entra("cresce", 100); y = m + 226 + g; h = 494 - y - 8; largh = [1.0] * k
        if k > 1: largh[0 if s.sx else -1] = 1.28
        u = (W - 2 * m - g * (k - 1)) / sum(largh); a = m; c = min(21, *(misura(t, u * z - 36, h - 66, S["B"], 21, 11, 1.12)[0] for t, z in zip(p, largh)))
        for i, (t, z) in enumerate(zip(p, largh)):
            scuro = i == (0 if s.sx else k - 1) and k > 1; q = u * z; d.forma(a, y, q, h, S["scuro"] if scuro else S["carta"], nome="Riquadro", tondo=r); d.entra("sale", 220 + 110 * i); num = cifra(t); cc, _ = misura(num, q - 36, 40, S["T"], 32, 14, 1, 1) if num else (0, 0)
            if num: d.testo(a + 18, y + 14, q - 36, 40, [num], cc, (S["due"] if S is not STILI["manifesto"] else BIANCO) if scuro else S["acc"], S["T"], S["grasso"], nome="Cifra", ancora="ctr"); d.entra("appare", 320 + 110 * i)
            else: d.forma(a + 18, y + 26, 22, 5, (S["due"] if S is not STILI["manifesto"] else S["acc"]) if scuro else S["acc"], nome="Segno"); d.entra("destra", 320 + 110 * i)
            d.testo(a + 18, y + 56, q - 36, h - 66, [t], c, BIANCO if scuro else S["inch"], riga=112, nome="Punto"); d.entra("appare", 320 + 110 * i); a += q + g
        s.piede(d, x, m, W - 2 * m, y=506)

    def _elenco(s, d, x, n):
        """senza foto: metà colore, metà parole"""
        d.forma(0, 0, 372, H, S["acc"], nome="!!campo"); 
        if S is STILI["orbita"] or S is STILI["notte"]: d.forma(-150, 250, 460, 460, BIANCO, "ellipse", "!!orbita", contorno=1.25, alfa=40); s.pianeta(d, 262, 334, 12)
        d.testo(34, 30, 300, 16, [f"{n:02d}"], 12, BIANCO, S["B"], True, nome="Numero"); d.titolo(34, 62, 306, 260, x["titolo"], BIANCO, 58, righe=5); d.entra("sale", 100); s.punti(d, 416, 62, 500, 414, x["punti"], 24); s.piede(d, x, 416, 500)

    def _linea(s, d, x, n):
        """le date salgono come una scala"""
        v = x["date"][:6]; k = len(v); g = 10; u = (W - 88 - g * (k - 1)) / k; s.testata(d, x, n, 44, 500, S["suscuro"]); d.titolo(44, 58, u * (k // 2 + 1) + g * (k // 2), 124, x["titolo"], BIANCO, min(60, S["massimo"])); d.entra("sale", 80)
        for i, (a, t) in enumerate(v):
            h = 214 + 206 * i / max(1, k - 1); y = 488 - h; b = 44 + (u + g) * i; ult = i == k - 1; col = S["acc"] if ult else _misto(S["scuro"], S["acc"] if S is not STILI["manifesto"] else "8A877E", .16 + .42 * i / k); d.forma(b, y, u, h, col, nome="Gradino", tondo=S["tondo"]); d.entra("basso", 150 + 150 * i)
            ca, _ = misura(a, u - 28, 46, S["T"], 40, 14, 1, 1); d.testo(b + 14, y + 14, u - 24, 48, [a], ca, BIANCO if ult or S["due"] == "0B0B0B" else S["due"], S["T"], S["grasso"], nome="Anno"); d.entra("appare", 350 + 150 * i)
            c, _ = misura(t, u - 28, h - 80, S["B"], 19, 10, 1.1); d.testo(b + 14, y + 64, u - 26, h - 74, [t], c, BIANCO, riga=110, nome="Fatto"); d.entra("appare", 420 + 150 * i)
        s.piede(d, x, 44, 860, S["suscuro"], 502); return S["scuro"]

    def _scheda(s, d, x, n):
        g = 12; r = S["tondo"]; v = x["dati"][:6]; k = len(v); d.forma(28, 28, 300, 232, S["acc"], nome="Riquadro titolo", tondo=r); d.entra("appare", 0)
        if not r: pass
        else: d.forma(210, 150, 170, 170, BIANCO, "ellipse", "!!orbita", contorno=1.25, alfa=0)
        d.testo(50, 48, 60, 18, [f"{n:02d}"], 12, BIANCO, S["B"], True, nome="Numero"); d.titolo(50, 84, 256, 156, x["titolo"], BIANCO, 56, "b"); d.entra("sale", 100)
        posti = {4: ((340, 28, 592, 232), (28, 272, 300, 212), (340, 272, 290, 212), (642, 272, 290, 212)), 5: ((340, 28, 592, 110), (340, 150, 592, 110), (28, 272, 300, 212), (340, 272, 290, 212), (642, 272, 290, 212))}.get(k, ((340, 28, 592, 110), (340, 150, 290, 110), (642, 150, 290, 110), (28, 272, 300, 212), (340, 272, 290, 212), (642, 272, 290, 212)))
        for i, ((a, t), (px, py, w, h)) in enumerate(zip(v, posti)):
            sc = i in (0, k - 1); d.forma(px, py, w, h, S["scuro"] if sc else S["carta"], nome="Riquadro", tondo=r * (2.0 if h < 120 and w < 400 else 1.6 if h < 120 else 1)); d.entra("sale", 120 + 90 * i); d.testo(px + 20, py + 16, w - 40, 18, [a], 12, S["suscuro"] if sc else S["tenue"], nome="Che cosa"); d.entra("appare", 220 + 90 * i)
            c, _ = misura(t, w - 40, h - 56, S["T"], 46 if h > 120 else 38, 14, .98); d.testo(px + 20, py + 38, w - 40, h - 50, [t], c, BIANCO if sc else S["inch"], S["T"], S["grasso"], ancora="b" if h > 120 else "ctr", riga=94, nome="Valore", spazio=-40 if c > 24 and not S["alto"] else 0); d.entra("appare", 260 + 90 * i)
        s.piede(d, x, 28, 900, y=506)

    def _grafico(s, d, x, n):
        g = x["grafico"]; v = g["serie"][0][1]; nn = g["nomi"]; it = s.L == "it"; f = lambda z: (f"{z:,.{0 if abs(z) >= 100 or z == int(z) else 1}f}").replace(",", " ").replace(".", "," if it else ".").replace(" ", "." if it else ",")
        d.forma(0, 0, 316, H, S["scuro"], nome="!!campo"); s.testata(d, x, n, 34, 260, S["suscuro"]); a = d.titolo(34, 58, 252, 150, x["titolo"], BIANCO, 40, righe=4); d.entra("sale", 80); b = [z for z in v if z is not None]; j = v.index(max(b))
        num = f(v[j]); c, _ = misura(num, 252, 70, S["T"], 64, 18, 1, 1); d.testo(34, 296, 260, 74, [num], c, S["due"] if S["due"] != "0B0B0B" else S["acc"], S["T"], S["grasso"], ancora="b", nome="Numero grande"); d.entra("cresce", 350)
        frase = s.t("Il valore più alto: ", "The highest value: ") + str(nn[j]); 
        if g["tipo"] == "linea" and b[0] and v[0] and v[-1]: q = (v[-1] - v[0]) / abs(v[0]) * 100; frase += s.t(f". Dal {nn[0]} al {nn[-1]}: ", f". From {nn[0]} to {nn[-1]}: ") + f"{q:+.0f}%"
        d.testo(34, 380, 252, 84, [frase], 15, S["suscuro"], riga=114, nome="Che cosa vuol dire", forte=BIANCO); d.entra("sale", 500); s.graf.append(g); d.grafico(344, 36, 588, 450, len(s.graf), x["titolo"]); d.entra("destra", 200); s.piede(d, x, 352, 570)

    def _ricorda(s, d, x, n):
        p = x["punti"][:3]; k = max(1, len(p)); g = 28; u = (872 - g * (k - 1)) / k; nera = S is STILI["manifesto"]
        if S is STILI["orbita"] or S is STILI["notte"]: d.forma(640, -330, 460, 460, BIANCO, "ellipse", "!!orbita", contorno=1.25, alfa=45); s.pianeta(d, 707, 63, 13)
        s.testata(d, x, n, 44, 500, BIANCO); d.titolo(44, 56, 640, 90, x["titolo"], BIANCO, min(64, S["massimo"]), righe=1); d.entra("sale", 80); c = min(21, *(misura(t, u, 172, S["B"], 21, 12, 1.12)[0] for t in p))
        for i, t in enumerate(p): b = 44 + (u + g) * i; d.testo(b, 152, u, 132, [str(i + 1)], 124, BIANCO, S["T"], S["grasso"], riga=88, nome="Cifra", alfa=100 if nera else 38); d.entra("cresce", 200 + 160 * i); d.forma(b, 290, u, 2, BIANCO, nome="Filo", alfa=70); d.entra("destra", 260 + 160 * i); d.testo(b, 306, u, 186, [t], c, BIANCO, riga=114, nome="Punto"); d.entra("sale", 320 + 160 * i)
        return S["acc"]

    def copertina(s, titolo, sotto, f):
        d = _Dia(s.L); st = next(k for k, v in STILI.items() if v is S)
        if f and _disegno(f): f = None
        if st == "orbita":
            if f: d.forma(414, -76, 692, 692, BIANCO, "ellipse", "!!orbita", contorno=1.25, alfa=45); d.forma(366, -124, 788, 788, BIANCO, "ellipse", "Orbita larga", contorno=.75, alfa=22); s.foto(d, 450, -40, 620, 620, f, 0, "ellipse"); d.entra("cresce", 0); s.pianeta(d, 474, 86, 17); d.forma(371, 312, 14, 14, S["acc"], "ellipse", "Luna")
            else: d.forma(520, -60, 660, 660, S["acc"], "ellipse", "!!orbita"); s.pianeta(d, 560, 120, 17)
            w = 372 if f else 460; a = d.titolo(48, 120, w, 250, titolo, BIANCO, 72, "b", 4); d.entra("sale", 200); d.testo(48, 390, 330, 100, [sotto], 15, S["suscuro"], posto=CORPO, riga=120, nome="Sottotitolo"); d.entra("sale", 420); return d, S["scuro"]
        if st == "rivista":
            if f: s.foto(d, 380, 0, 580, H, f, 0); d.entra("appare", 0)
            d.forma(0, 128, 600 if f else W, 276, S["fondo"], nome="Carta"); d.forma(48, 44, 280, 2, S["inch"], nome="Filo"); d.titolo(48, 146, 520 if f else 860, 240, titolo, S["acc"], 104, "ctr", 3); d.entra("sale", 200)
            d.testo(48, 420, 296, 90, [sotto], 13.5, S["inch"], S["B"], posto=CORPO, riga=122, nome="Sottotitolo"); d.entra("sale", 420); return d, S["fondo"]
        if st == "manifesto":
            if f: s.foto(d, 316, 188, 644, 352, f, 0); d.entra("destra", 100)
            t = titolo.upper(); c, r = misura(t, 890, 250, S["T"], 250, 60, .84, 2); d.testo(36, 26, 900, r * c + 10, [t], c, BIANCO, S["T"], True, TITOLO, riga=84, nome="Titolo"); d.entra("sale", 0); d.forma(36, 372, 60, 8, "0B0B0B", nome="Segno"); d.testo(36, 394, 256, 130, [sotto], 14, BIANCO, S["B"], True, CORPO, riga=116, nome="Sottotitolo"); d.entra("sale", 350); return d, S["acc"]
        if f: s.foto(d, 0, 0, W, H, f, 0); d.forma(0, 0, W, H, S["scuro"], nome="Velo", velo=_velo(S["scuro"], ((0, 94), (38, 78), (70, 22), (100, 6)), 0)); d.forma(0, 300, W, 240, S["scuro"], nome="Velo basso", velo=_velo(S["scuro"], ((0, 0), (100, 86)), 90))
        d.forma(690, -330, 620, 620, BIANCO, "ellipse", "!!orbita", contorno=1.25, alfa=45); s.pianeta(d, 740, 151, 12); d.titolo(48, 96, 640, 290, titolo, BIANCO, 96, "b", 3); d.entra("sale", 200); d.testo(48, 408, 440, 90, [sotto], 15.5, S["suscuro"], posto=CORPO, riga=120, nome="Sottotitolo"); d.entra("sale", 420); return d, S["scuro"]


def _vesti(x):
    """il grafico con i colori e i caratteri della presentazione"""
    for a, b in (("1F7CF0", S["acc"]), ("131A26", S["inch"]), ("5A6679", S["tenue"]), ("DFE8F3", S["filo"]), ("B9C6D8", S["filo"]), ('typeface="Manrope"', f'typeface="{S["B"]}"')): x = x.replace(a, b)
    return x


def scrivi(dove, titolo, sotto, dia, fonti, lingua="it", copertina=None, stile="orbita"):
    global S
    S = STILI.get(stile, STILI["orbita"]); t = lambda a, b: a if lingua == "it" else b; media = {}
    NOTTE, BLU, CIELO, ARANCIO, INCH, GRIGIO, VELO, TIT, TES = S["scuro"], S["acc"], S["suscuro"], S["due"], S["inch"], S["tenue"], S["carta"], S["T"], S["B"]

    def mette(f):
        if f["file"] not in media: media[f["file"]] = f"foto{len(media) + 1}." + ("png" if f.get("png") else "jpg")
        return media[f["file"]]
    r = _Regia(lingua, mette, titolo); graf = r.graf = []; fogli = [r.copertina(titolo, sotto, copertina)] + [r.fai(x, i) for i, x in enumerate(dia) if x.get("tipo") != "grafico" or X]
    # fonti: prima i testi, poi le foto con autore e licenza (molte lo chiedono)
    for i in range(0, max(1, len(fonti)), 18):
        d = _Dia(lingua); d.titolo(44, 40, 260, 120, t("Fonti", "Sources"), massimo=56, righe=1); v = fonti[i:i + 18]; m = -(-len(v) // 2) if len(v) > 9 else len(v)
        for k, z in enumerate((v[:m], v[m:])):
            if z: w = 300 if v[m:] else 600; d.testo(316 + 316 * k, 50, w, 450, z, 10 if v[m:] else 12, S["inch"], dopo=7, riga=108, nome="Fonti")
        fogli.append((d, S["fondo"]))

    n = len(fogli); P = "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties"
    gruppo = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
    ph = lambda i, tipo, nome, x: f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="{nome}"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr>{tipo}</p:nvPr></p:nvSpPr><p:spPr>{x}</p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="it-IT"/><a:t>{nome}</a:t></a:r></a:p></p:txBody></p:sp>'
    posti = ph(2, TITOLO, t("Titolo", "Title"), _xf(48, 44, 780, 84)) + ph(3, CORPO, t("Testo", "Text"), _xf(48, 170, 780, 304))
    liv = lambda c, z, b, f: f'<a:lvl1pPr marL="0" indent="0"><a:buNone/><a:defRPr sz="{z}" b="{b}">{_pieno(c)}<a:latin typeface="{f}"/></a:defRPr></a:lvl1pPr>'
    colori = "".join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in (("dk1", INCH), ("lt1", S["fondo"]), ("dk2", NOTTE), ("lt2", VELO), ("accent1", BLU), ("accent2", ARANCIO), ("accent3", CIELO), ("accent4", NOTTE), ("accent5", "14995A"), ("accent6", GRIGIO), ("hlink", BLU), ("folHlink", GRIGIO)))
    tre = lambda x: x * 3; linea = '<a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'; pieno = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    F = {
        "[Content_Types].xml": T + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="jpg" ContentType="image/jpeg"/><Default Extension="png" ContentType="image/png"/><Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/><Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/><Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/><Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
            + "".join(f'<Override PartName="/ppt/slides/slide{i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>' for i in range(n)) + "</Types>",
        "_rels/.rels": _rels([(REL + "officeDocument", "ppt/presentation.xml", ""), (P, "docProps/core.xml", "")]),
        "docProps/core.xml": T + f'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{e(titolo)}</dc:title><dc:creator>Astro</dc:creator></cp:coreProperties>',
        "ppt/presentation.xml": T + f'<p:presentation {NS}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:notesMasterIdLst><p:notesMasterId r:id="rId{n + 3}"/></p:notesMasterIdLst><p:sldIdLst>' + "".join(f'<p:sldId id="{256 + i}" r:id="rId{i + 2}"/>' for i in range(n)) + f'</p:sldIdLst><p:sldSz cx="{W * EMU}" cy="{H * EMU}"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>',
        "ppt/_rels/presentation.xml.rels": _rels([(REL + "slideMaster", "slideMasters/slideMaster1.xml", "")] + [(REL + "slide", f"slides/slide{i + 1}.xml", "") for i in range(n)] + [(REL + "theme", "theme/theme1.xml", ""), (REL + "notesMaster", "notesMasters/notesMaster1.xml", "")]),
        "ppt/slideMasters/slideMaster1.xml": T + f'<p:sldMaster {NS}><p:cSld><p:bg><p:bgPr>{_pieno(S["fondo"])}<a:effectLst/></p:bgPr></p:bg><p:spTree>{gruppo}{posti}</p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle>{liv(NOTTE, 3400, 1, TIT)}</p:titleStyle><p:bodyStyle>{liv(INCH, 2000, 0, TES)}</p:bodyStyle><p:otherStyle/></p:txStyles></p:sldMaster>',
        "ppt/slideMasters/_rels/slideMaster1.xml.rels": _rels([(REL + "slideLayout", "../slideLayouts/slideLayout1.xml", ""), (REL + "theme", "../theme/theme1.xml", "")]),
        "ppt/slideLayouts/slideLayout1.xml": T + f'<p:sldLayout {NS} type="obj" preserve="1"><p:cSld name="Orbita"><p:spTree>{gruppo}{posti}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>',
        "ppt/slideLayouts/_rels/slideLayout1.xml.rels": _rels([(REL + "slideMaster", "../slideMasters/slideMaster1.xml", "")]),
        "ppt/theme/theme1.xml": T + f'<a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Orbita"><a:themeElements><a:clrScheme name="Orbita">{colori}</a:clrScheme><a:fontScheme name="Orbita"><a:majorFont><a:latin typeface="{TIT}"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="{TES}"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme><a:fmtScheme name="Orbita"><a:fillStyleLst>{tre(pieno)}</a:fillStyleLst><a:lnStyleLst>{tre(linea)}</a:lnStyleLst><a:effectStyleLst>{tre("<a:effectStyle><a:effectLst/></a:effectStyle>")}</a:effectStyleLst><a:bgFillStyleLst>{tre(pieno)}</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>'}
    # le note di chi parla
    corpo_note = lambda i, x: f'<p:sp><p:nvSpPr><p:cNvPr id="2" name="Diapositiva"/><p:cNvSpPr><a:spLocks noGrp="1" noRot="1" noChangeAspect="1"/></p:cNvSpPr><p:nvPr><p:ph type="sldImg"{" idx=" + chr(34) + "2" + chr(34) if not i else ""}/></p:nvPr></p:nvSpPr><p:spPr>{_xf(46, 60, 448, 252)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:sp><p:sp><p:nvSpPr><p:cNvPr id="3" name="Note"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr><p:ph type="body" idx="{"3" if not i else "1"}"/></p:nvPr></p:nvSpPr><p:spPr>{_xf(54, 330, 432, 330)}</p:spPr><p:txBody><a:bodyPr/><a:lstStyle/>{x}</p:txBody></p:sp>'
    F["ppt/notesMasters/notesMaster1.xml"] = T + f'<p:notesMaster {NS}><p:cSld><p:bg><p:bgPr>{_pieno(BIANCO)}<a:effectLst/></p:bgPr></p:bg><p:spTree>{gruppo}{corpo_note(0, "<a:p><a:endParaRPr lang=" + chr(34) + "it-IT" + chr(34) + "/></a:p>")}</p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/></p:notesMaster>'
    F["ppt/notesMasters/_rels/notesMaster1.xml.rels"] = _rels([(REL + "theme", "../theme/theme2.xml", "")]); F["ppt/theme/theme2.xml"] = F["ppt/theme/theme1.xml"]; parti = '<Override PartName="/ppt/notesMasters/notesMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesMaster+xml"/><Override PartName="/ppt/theme/theme2.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/><Default Extension="xlsx" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"/>'
    for i, (d, s) in enumerate(fogli, 1):
        if d.nota:
            d.rel.append(("notesSlide", f"../notesSlides/notesSlide{i}.xml", "")); parti += f'<Override PartName="/ppt/notesSlides/notesSlide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>'
            F[f"ppt/notesSlides/notesSlide{i}.xml"] = T + f'<p:notes {NS}><p:cSld><p:spTree>{gruppo}{corpo_note(i, "".join(f"<a:p><a:r><a:rPr lang={chr(34)}{d.L}{chr(34)} sz={chr(34)}1200{chr(34)}/><a:t>{e(r)}</a:t></a:r></a:p>" for r in d.nota.split(chr(10))))}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>'
            F[f"ppt/notesSlides/_rels/notesSlide{i}.xml.rels"] = _rels([(REL + "notesMaster", "../notesMasters/notesMaster1.xml", ""), (REL + "slide", f"../slides/slide{i}.xml", "")])
        F[f"ppt/slides/slide{i}.xml"] = d.xml(s); F[f"ppt/slides/_rels/slide{i}.xml.rels"] = d.rels()
    libri = {}
    for i, g in enumerate(graf, 1):                                         # il grafico porta con sé la sua tabella: in PowerPoint "Modifica dati" funziona
        k = len(g["nomi"]) + 1; F[f"ppt/charts/chart{i}.xml"] = _vesti(X.grafico(g["tipo"], "", g["nomi"], g["serie"], ("", f"Dati!$A$2:$A${k}", [f"Dati!${X.lettera(j + 1)}$2:${X.lettera(j + 1)}${k}" for j in range(len(g["serie"]))], [f"Dati!${X.lettera(j + 1)}$1" for j in range(len(g["serie"]))]), '<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData>', g["num"], False))
        F[f"ppt/charts/_rels/chart{i}.xml.rels"] = _rels([(REL + "package", f"../embeddings/Foglio{i}.xlsx", "")]); parti += f'<Override PartName="/ppt/charts/chart{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/>'
        with tempfile.TemporaryDirectory() as tm:
            X.scrivi(tm + "/x", g["titolo"], [{"nome": "Dati", "larghe": [28, 18], "righe": [[""] + [a for a, _ in g["serie"]]] + [[n] + [v[j] for _, v in g["serie"]] for j, n in enumerate(g["nomi"])]}])
            with open(tm + "/x", "rb") as o: libri[f"ppt/embeddings/Foglio{i}.xlsx"] = o.read()
    F["[Content_Types].xml"] = F["[Content_Types].xml"].replace("</Types>", parti + "</Types>")
    with zipfile.ZipFile(dove + ".n", "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in (F | libri).items(): z.writestr(k, v)
        for f, m in media.items(): z.write(f, "ppt/media/" + m, zipfile.ZIP_STORED)
    os.replace(dove + ".n", dove); return dove
