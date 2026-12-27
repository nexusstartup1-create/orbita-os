"""Scrive un .docx vero: titoli che fanno l'indice, note a piè di pagina, foto con la didascalia, tabelle, numeri di pagina.   scrivi(percorso, titolo, sotto, pezzi, lingua, copertina, sopra)
Una relazione è impaginata come una rivista: a sinistra una colonna stretta per didascalie e numeri, a destra il testo.  I suoi pezzi:
("indice",) · ("sintesi", titolo, [testi]) · ("capitolo", titolo, foto | None, didascalia, [(testo, [note])]) · ("schede", titolo, [(che cosa, valore)]) · ("date", titolo, [(anno, testo)])
e quelli di tutti i documenti, in fila: ("h1"|"h2", testo) · ("p", testo, [note]) · ("lista", [testi]) · ("foto", {file, largo, alto, png}, didascalia) · ("tabella", titolo, [righe]) · ("fonti", [(testo, indirizzo)]) · ("salto",) · ("indice",)
Una nota è (testo, indirizzo).  Nei testi [DA COMPLETARE …] viene evidenziato."""
import os, re, shutil, subprocess, tempfile, zipfile
from xml.sax.saxutils import escape, quoteattr

T = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'; REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"; W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
X = D = None                                                                  # diapositive.py: gli stili e la misura dei caratteri, li mette lavori.py
NOTTE, BLU, ARANCIO, INCH, GRIGIO, VELO, LINEA = "12348C", "1F7CF0", "FF8A2A", "131A26", "5A6679", "EDF4FD", "DFE8F3"; EMU = 12700
e = lambda t: escape("".join(c for c in str(t) if c >= " " or c == "\t"))
_VUOTO = re.compile(r"(\[(?:DA COMPLETARE|TO FILL IN)[^\]]*\])")


def _r(t, pr=""): return "".join(f'<w:r>{"<w:rPr>" + pr + ("<w:highlight w:val=" + chr(34) + "yellow" + chr(34) + "/>" if _VUOTO.match(x) else "") + "</w:rPr>" if pr or _VUOTO.match(x) else ""}<w:t xml:space="preserve">{e(x)}</w:t></w:r>' for x in _VUOTO.split(t) if x)
def _p(t, st="", pr="", dentro=""): return f'<w:p><w:pPr>{"<w:pStyle w:val=" + chr(34) + st + chr(34) + "/>" if st else ""}{pr}</w:pPr>{_r(t) if t else ""}{dentro}</w:p>'


PW, PH, COL, TX = 595.3, 841.9, 48, 212                                    # il foglio, la colonna stretta e dove comincia il testo, in punti
LARGO = PW - 2 * COL; TW = PW - COL - TX; tw = lambda p: round(p * 20)


def _tinte(stile):
    """i colori di uno stile sulla carta: le pagine restano bianche, anche per chi sullo schermo è scuro"""
    v = dict(D.STILI.get(stile) or D.STILI["orbita"])
    if stile == "notte": v.update(inch="0E1626", tenue="5A6679", carta="EDF1F8", filo="D3DCEA", scuro="0A0F1C")
    return v


class _Pagina:
    """sagome, foto e testi messi in un punto preciso del foglio, dietro al testo che scorre"""
    def __init__(s, st): s.st = st; s.x = []; s.cornici = []; s.n = 900
    def _ancora(s, x, y, w, h, dentro, nome, uri, dice=""):
        s.n += 1; return (f'<wp:anchor distT="0" distB="0" distL="0" distR="0" simplePos="0" relativeHeight="{s.n}" behindDoc="1" locked="0" layoutInCell="1" allowOverlap="1"><wp:simplePos x="0" y="0"/><wp:positionH relativeFrom="page"><wp:posOffset>{round(x * EMU)}</wp:posOffset></wp:positionH><wp:positionV relativeFrom="page"><wp:posOffset>{round(y * EMU)}</wp:posOffset></wp:positionV>'
                          f'<wp:extent cx="{round(w * EMU)}" cy="{round(h * EMU)}"/><wp:effectExtent l="0" t="0" r="0" b="0"/><wp:wrapNone/><wp:docPr id="{s.n}" name="{nome}" descr={quoteattr(e(dice)[:200])}/><wp:cNvGraphicFramePr/><a:graphic><a:graphicData uri="http://schemas.microsoft.com/office/word/2010/{uri}">{dentro}</a:graphicData></a:graphic></wp:anchor>')
    def sagoma(s, x, y, w, h, colore, geo="rect", alfa=100, contorno=None, velo=None, testo="", tondo=0, centro=False, nome="Sagoma", dice=""):
        if testo:                                                           # il testo va in una cornice: le caselle di testo attaccate alle sagome in LibreOffice mescolano davanti e dietro
            z = int(re.search(r'w:line="(\d+)"', testo)[1]) / 20; su = (h - z) / 2 if centro else 0
            s.cornici.append(testo.replace("<w:pPr>", f'<w:pPr><w:framePr w:w="{tw(w)}" w:h="{tw(z * 1.1 if centro else h)}" w:hRule="{"exact" if centro else "atLeast"}" w:wrap="around" w:vAnchor="page" w:hAnchor="page" w:x="{tw(x)}" w:y="{tw(y + su)}"/>'))
            if not (colore or velo): return
        av = f'<a:avLst><a:gd name="adj" fmla="val {round(tondo * 1e5)}"/></a:avLst>' if tondo else "<a:avLst/>"; geo = "roundRect" if tondo else geo
        pieno = velo or ("<a:noFill/>" if contorno or not colore else D._pieno(colore, alfa)); ln = f'<a:ln w="{round(contorno * EMU)}">{D._pieno(colore, alfa)}</a:ln>' if contorno else "<a:ln><a:noFill/></a:ln>"
        q = f'<wps:wsp><wps:cNvSpPr/><wps:spPr>{D._xf(0, 0, w, h)}<a:prstGeom prst="{geo}">{av}</a:prstGeom>{pieno}{ln}</wps:spPr>' + "<wps:bodyPr/></wps:wsp>"
        s.x.append(f'<w:r><mc:AlternateContent><mc:Choice Requires="wps"><w:drawing>{s._ancora(x, y, w, h, q, nome, "wordprocessingShape", dice)}</w:drawing></mc:Choice><mc:Fallback/></mc:AlternateContent></w:r>')
    def foto(s, x, y, w, h, f, rid, geo="rect"):
        a, b = f["largo"] / f["alto"], w / h; l = t = g = 0
        if a > b: l = round((1 - b / a) / 2 * 1e5)
        else: k = 1 - a / b; t, g = round(k * .2 * 1e5), round(k * .8 * 1e5)
        # una sagoma riempita con la foto, non una foto né un rettangolo semplice: quelli LibreOffice li mette sempre sopra a tutto
        pieno = f'<a:blipFill rotWithShape="1"><a:blip r:embed="{rid}"/><a:srcRect l="{l}" t="{t}" r="{l}" b="{g}"/><a:stretch><a:fillRect/></a:stretch></a:blipFill>'; s.sagoma(x, y, w, h, None, "flowChartProcess" if geo == "rect" else geo, velo=pieno, nome="Foto", dice=f.get("dice") or "")
    def riga(s, t, corpo, colore, font=None, grasso=False, riga=1.2, dopo=0, spazio=0, lato="left"):
        """un paragrafo per dentro una sagoma, o da mettere in fila"""
        font = font or s.st["B"]; return f'<w:p><w:pPr><w:spacing w:before="0" w:after="{tw(dopo)}" w:line="{tw(corpo * riga)}" w:lineRule="exact"/><w:jc w:val="{lato}"/></w:pPr>{_r(t, _car(font, corpo, colore, grasso, spazio))}</w:p>'
    def vuoto(s, alto, salto=True):
        """una riga vuota alta quanto serve, con attaccato tutto quello che c'è da mettere sul foglio"""
        v = f'<w:p><w:pPr>{"<w:pageBreakBefore/>" if salto else ""}<w:spacing w:before="0" w:after="0" w:line="{tw(alto)}" w:lineRule="exact"/></w:pPr>{"".join(s.x)}</w:p>' + "".join(s.cornici); s.x = []; s.cornici = []; return v


def _car(font, corpo, colore, grasso=False, spazio=0): return f'<w:rFonts w:ascii="{font}" w:hAnsi="{font}" w:cs="{font}"/>{"<w:b/>" if grasso else ""}<w:color w:val="{colore}"/>{f"<w:spacing w:val={chr(34)}{round(spazio * 20)}{chr(34)}/>" if spazio else ""}<w:sz w:val="{round(corpo * 2)}"/><w:szCs w:val="{round(corpo * 2)}"/>'
def _grande(st, t, w, h, massimo, righe=4):
    """→ (testo, corpo, quante righe) di un titolo che riempie il suo spazio"""
    t = t.upper() if st["alto"] else t; c, n = D.misura(t, w, h, st["T"], massimo, 18, st["riga"] / 100 * .92, righe); return t, c, n


def _copertina(P, st, nome, titolo, sotto, sopra, f, rid):
    """la prima pagina, tutta colore e foto"""
    if f and D._disegno(f): f = None
    k = st["riga"] / 100 * 1.06; T_, B_ = st["T"], "FFFFFF"; tit = lambda t, c, col: f'<w:p><w:pPr><w:pStyle w:val="Title"/><w:spacing w:before="0" w:after="0" w:line="{tw(c * k)}" w:lineRule="exact"/><w:ind w:left="-{tw(TX - COL)}"/></w:pPr>{_r(t, _car(T_, c, col, True, -c * .015 if not st["alto"] else 0))}</w:p>'
    giu = lambda t, col, w=330, z=12.5: f'<w:p><w:pPr><w:pStyle w:val="Subtitle"/><w:spacing w:before="{tw(14)}" w:after="0" w:line="{tw(z * 1.45)}" w:lineRule="exact"/><w:ind w:left="-{tw(TX - COL)}" w:right="{tw(LARGO - w)}"/></w:pPr>{_r(t, _car(st["B"], z, col))}</w:p>' if t else ""
    occhiello = lambda x, y, col, w=300: P.sagoma(x, y, w, 18, None, testo=P.riga(sopra, 11, col, grasso=True))
    M = 64                                                                  # dove comincia a scorrere il testo
    if nome == "rivista":
        P.sagoma(0, 0, PW, PH, st["fondo"]); t, c, n = _grande(st, titolo, LARGO, 250, 118, 3); a = n * c * k; P.sagoma(COL, 34, LARGO, 1.5, st["inch"]); occhiello(COL, 44, st["inch"]); y = 74 + a + 20
        if f: P.foto(0, y, PW, PH - y, f, rid); P.sagoma(COL, PH - 168, 300, 168, st["fondo"]); P.sagoma(COL + 20, PH - 146, 262, 130, None, testo=P.riga(sotto, 12, st["inch"], riga=1.5)); return P.vuoto(12, False) + tit(t, c, st["acc"])
        return P.vuoto(12, False) + tit(t, c, st["acc"]) + giu(sotto, st["inch"])
    if nome == "manifesto":
        P.sagoma(0, 0, PW, PH, st["acc"]); t, c, n = _grande(st, titolo, LARGO + 10, 360, 230, 3); a = n * c * k; occhiello(COL, 34, B_)
        if f: P.foto(0, 400, PW, PH - 400, f, rid); P.sagoma(0, PH - 128, 372, 128, st["scuro"]); P.sagoma(COL, PH - 104, 300, 90, None, testo=P.riga(sotto, 12, B_, grasso=True, riga=1.4)); return P.vuoto(max(4, 306 - a / 2 - 130), False) + tit(t, c, B_)
        return P.vuoto(40, False) + tit(t, c, B_) + giu(sotto, B_)
    P.sagoma(0, 0, PW, PH, st["scuro"]); t, c, n = _grande(st, titolo, LARGO, 230, 116, 4); a = n * c * k
    if nome == "notte" and f: P.foto(0, 0, PW, PH, f, rid); P.sagoma(0, 0, PW, PH, st["scuro"], velo=D._velo(st["scuro"], ((0, 42), (30, 5), (55, 45), (78, 94), (100, 100)), 90))
    elif f: P.sagoma(60, -130, 720, 720, B_, "ellipse", 40, 1.25); P.sagoma(10, -180, 820, 820, B_, "ellipse", 20, .75); P.foto(100, -90, 640, 640, f, rid, "ellipse"); P.sagoma(126, 420, 34, 34, st["due"], "ellipse"); P.sagoma(34, 88, 14, 14, st["acc"], "ellipse")
    else: P.sagoma(120, -120, 700, 700, st["acc"], "ellipse"); P.sagoma(150, 420, 34, 34, st["due"], "ellipse")
    P.sagoma(COL, PH - a - 212, 44, 5, st["due"]); occhiello(COL, PH - a - 198, B_); return P.vuoto(PH - 64 - M - a - 84, False) + tit(t, c, B_) + giu(sotto, st["suscuro"])


def _stili(L, st_=None):
    v = st_ or dict(T="Space Grotesk", B="Manrope", inch=INCH, tenue=GRIGIO, acc=BLU, scuro=NOTTE, filo=LINEA)
    if st_ and st_["scuro"] == "0B0B0B": v = {**v, "scuro": "0B0B0B"}
    lato = f'<w:ind w:left="-{tw(TX - COL)}"/>' if st_ else ""; corpo = 21 if st_ else 22
    c = lambda f, z, col, b=0: f'<w:rPr><w:rFonts w:ascii="{f}" w:hAnsi="{f}" w:cs="{f}"/>{"<w:b/>" if b else ""}<w:color w:val="{col}"/><w:sz w:val="{z}"/><w:szCs w:val="{z}"/></w:rPr>'
    def st(i, n, ppr, rpr, base="Normal", dopo="Normal"): return f'<w:style w:type="paragraph" w:styleId="{i}"><w:name w:val="{n}"/>{"<w:basedOn w:val=" + chr(34) + base + chr(34) + "/>" if base else ""}<w:next w:val="{dopo}"/><w:qFormat/><w:pPr>{ppr}</w:pPr>{rpr}</w:style>'
    sp = lambda a, b, r=0: f'<w:spacing w:before="{a}" w:after="{b}"' + (f' w:line="{r}" w:lineRule="auto"' if r else "") + "/>"
    return T + f'<w:styles xmlns:w="{W}"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="{v["B"]}" w:hAnsi="{v["B"]}" w:cs="{v["B"]}"/><w:color w:val="{v["inch"]}"/><w:sz w:val="{corpo}"/><w:lang w:val="{L}"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>{sp(0, 160, 312)}</w:pPr></w:pPrDefault></w:docDefaults>' \
        + '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>' + st("Title", "Title", sp(0, 160, 228), c(v["T"], 72, v["scuro"], 1)) + st("Subtitle", "Subtitle", sp(0, 240, 288), c(v["B"], 28, v["tenue"])) \
        + st("Heading1", "heading 1", "<w:keepNext/>" + sp(440, 160, 252) + '<w:outlineLvl w:val="0"/>', c(v["T"], 38, v["scuro"], 1)) + st("Heading2", "heading 2", "<w:keepNext/>" + sp(280, 100, 252) + '<w:outlineLvl w:val="1"/>', c(v["T"], 30 if st_ else 27, v["acc"], 1)) \
        + st("Caption", "caption", sp(60, 260, 260), c(v["B"], 18, v["tenue"])) + st("FootnoteText", "footnote text", sp(0, 40, 240), c(v["B"], 17, v["tenue"])) + st("TOC1", "toc 1", (f'<w:pBdr><w:bottom w:val="single" w:sz="4" w:space="10" w:color="{v["filo"]}"/><w:between w:val="single" w:sz="4" w:space="10" w:color="{v["filo"]}"/></w:pBdr><w:tabs><w:tab w:val="right" w:pos="{tw(TW)}"/></w:tabs>' if st_ else '<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9240"/></w:tabs>') + sp(140 if st_ else 60, 60, 264) + lato, c(v["T"] if st_ else v["B"], 34 if st_ else 22, v["inch"])) + st("Lista", "List Bullet", '<w:numPr><w:numId w:val="1"/></w:numPr>' + sp(0, 80, 300), "") \
        + f'<w:style w:type="character" w:styleId="FootnoteReference"><w:name w:val="footnote reference"/><w:rPr><w:color w:val="{v["acc"]}"/><w:vertAlign w:val="superscript"/></w:rPr></w:style><w:style w:type="character" w:styleId="Hyperlink"><w:name w:val="Hyperlink"/><w:rPr><w:color w:val="{v["acc"]}"/></w:rPr></w:style></w:styles>'


def _pagine(f):
    """a che pagina comincia ogni capitolo: lo dice LibreOffice, che è chi aprirà il documento.  [] se non si può sapere"""
    if not shutil.which("soffice"): return []
    with tempfile.TemporaryDirectory(prefix="astro-") as t:
        try:
            subprocess.run(["soffice", "-env:UserInstallation=file://" + t + "/p", "--headless", "--convert-to", "pdf", "--outdir", t, f], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=60)
            with open(os.path.join(t, os.path.splitext(os.path.basename(f))[0] + ".pdf"), "rb") as o: b = o.read()
        except (OSError, subprocess.SubprocessError): return []
    figli = re.search(rb"/Kids\s*\[([^\]]+)\]", b); n = {x: i for i, x in enumerate(re.findall(rb"(\d+) 0 R", figli[1] if figli else b""), 1)}
    return [n.get(x, 0) for x in re.findall(rb"/Title\s*<[0-9A-Fa-f]+>\s*/Dest\s*\[(\d+) 0 R", b)]


def scrivi(dove, titolo, sotto, pezzi, lingua="it", copertina=None, sopra="", pagine=None, stile="orbita"):
    capi = ("h1", "sintesi", "capitolo", "date"); st = _tinte(stile) if D and any(p[0] == "capitolo" for p in pezzi) else None; P = _Pagina(st) if st else None; ncap = 0; graf = []; larga = f'<w:ind w:left="-{tw(TX - COL)}"/>' if st else ""
    it = lingua == "it"; rel = [(REL + "/styles", "styles.xml", ""), (REL + "/numbering", "numbering.xml", ""), (REL + "/footnotes", "footnotes.xml", ""), (REL + "/settings", "settings.xml", ""), (REL + "/footer", "footer1.xml", "")]; note = []; frel = []; media = {}; ids = [0]; B = []; tit = [p[1] for p in pezzi if p[0] in capi]; ih = 0; nf = nt = 0
    def collega(v, u): v.append((REL + "/hyperlink", u, ' TargetMode="External"')); return f"rId{len(v)}"
    def foto(f, largo, alto, taglia=False):
        """in punti; intera, o tagliata per riempire"""
        if f["file"] not in media: media[f["file"]] = f"foto{len(media) + 1}." + ("png" if f.get("png") else "jpg"); rel.append((REL + "/image", "media/" + media[f["file"]], ""))
        r = next(i for i, x in enumerate(rel, 1) if x[1] == "media/" + media[f["file"]]); a = f["largo"] / f["alto"]; src = ""
        if taglia:
            b = largo / alto; l = round((1 - b / a) / 2 * 1e5) if a > b else 0; k = 1 - a / b if a < b else 0; src = f'<a:srcRect l="{l}" r="{l}" t="{round(k * .2 * 1e5)}" b="{round(k * .8 * 1e5)}"/>'
        else: k = min(largo / f["largo"], alto / f["alto"]); largo, alto = f["largo"] * k, f["alto"] * k
        ids[0] += 1; x = f'cx="{round(largo * EMU)}" cy="{round(alto * EMU)}"'
        return f'<w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent {x}/><wp:docPr id="{ids[0]}" name="Foto {ids[0]}" descr={quoteattr(e(f.get("dice") or titolo)[:200])}/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/picture"><pic:pic><pic:nvPicPr><pic:cNvPr id="{ids[0]}" name="Foto"/><pic:cNvPicPr/></pic:nvPicPr><pic:blipFill><a:blip r:embed="rId{r}"/>{src}<a:stretch><a:fillRect/></a:stretch></pic:blipFill><pic:spPr><a:xfrm><a:off x="0" y="0"/><a:ext {x}/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></pic:spPr></pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r>'
    def rid(f):
        if f["file"] not in media: media[f["file"]] = f"foto{len(media) + 1}." + ("png" if f.get("png") else "jpg"); rel.append((REL + "/image", "media/" + media[f["file"]], ""))
        return "rId" + str(next(i for i, x in enumerate(rel, 1) if x[1] == "media/" + media[f["file"]]))
    def richiami(v):
        o = ""
        for t, u in v: note.append((t, u)); o += f'<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteReference w:id="{len(note) + 1}"/></w:r>'      # una nota per ogni richiamo: due richiami alla stessa nota LibreOffice li sfasa
        return o
    def intesta(t, c, col, destra=0, dopo=14, w=0):
        """il titolo di un capitolo: è lui che fa l'indice"""
        nonlocal ih; ih += 1; g = t.upper() if st["alto"] else t; g = D.spezza(g, c, (w or LARGO) * .97, st["T"]); return f'<w:p><w:pPr><w:pStyle w:val="Heading1"/><w:spacing w:before="0" w:after="{tw(dopo)}" w:line="{tw(c * st["riga"] / 100 * 1.1)}" w:lineRule="exact"/><w:ind w:left="-{tw(TX - COL)}" w:right="{tw(destra)}"/></w:pPr><w:bookmarkStart w:id="{ih}" w:name="_Toc{1000 + ih}"/>{"<w:r><w:br/></w:r>".join(_r(x, _car(st["T"], c, col, True)) for x in g)}<w:bookmarkEnd w:id="{ih}"/></w:p>'
    def link(v, t, u): return f'<w:hyperlink r:id="{collega(v, u)}"><w:r><w:rPr><w:rStyle w:val="Hyperlink"/>{"<w:sz w:val=" + chr(34) + "16" + chr(34) + "/>" if st else ""}</w:rPr><w:t xml:space="preserve">{e(t)}</w:t></w:r></w:hyperlink>'
    if st: B.append(_copertina(P, st, stile, titolo, sotto, sopra or ("Relazione" if it else "Report"), copertina, rid(copertina) if copertina else ""))
    elif titolo and any(p[0] == "h1" for p in pezzi):                      # una relazione: copertina
        B.append(_p(sopra or ("Relazione" if it else "Report"), pr=f'<w:spacing w:before="{600 if copertina else 3600}" w:after="80"/>').replace("<w:r>", f'<w:r><w:rPr><w:b/><w:color w:val="{ARANCIO}"/><w:sz w:val="24"/></w:rPr>', 1)); B.append(_p(titolo, "Title")); sotto and B.append(_p(sotto, "Subtitle"))
        if copertina: B.append(f'<w:p><w:pPr><w:spacing w:before="240" w:after="0"/></w:pPr>{foto(copertina, 462, 350, copertina["largo"] / copertina["alto"] < 1.9 and not copertina.get("png"))}</w:p>'); copertina.get("dice") and B.append(_p(copertina["dice"], "Caption"))
        B.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
    elif titolo: B.append(_p(titolo, "Title").replace('<w:pStyle w:val="Title"/>', '<w:pStyle w:val="Title"/><w:spacing w:after="200"/>'))
    for p in pezzi:
        k = p[0]
        if k == "sintesi":                                                 # una pagina tutta di colore, con le cose da sapere scritte in grande
            P.sagoma(0, 0, PW, PH, st["acc"]); v = p[2]; B_ = "FFFFFF"
            if stile in ("orbita", "notte"): P.sagoma(330, -210, 460, 460, B_, "ellipse", 45, 1.25); P.sagoma(432, 206, 26, 26, st["due"], "ellipse")
            t, c, n = _grande(st, p[1], 380, 120, 76, 2); B.append(P.vuoto(70)); B.append(intesta(p[1], c, B_, 60, 50, 380)); z = min(17, *(D.misura(x, LARGO - 100, 118, st["B"], 17, 11, 1.3)[0] for x in v))
            for i, x in enumerate(v, 1): B.append(f'<w:p><w:pPr><w:pBdr><w:top w:val="single" w:sz="6" w:space="14" w:color="{D._misto(st["acc"], B_, .55)}"/></w:pBdr><w:tabs><w:tab w:val="left" w:pos="{tw(90 - (TX - COL))}"/></w:tabs><w:spacing w:before="0" w:after="{tw(30)}" w:line="{tw(z * 1.42)}" w:lineRule="exact"/><w:ind w:left="{tw(90 - (TX - COL))}" w:hanging="{tw(90)}"/></w:pPr>{_r(str(i), _car(st["T"], z * 1.35, B_, True))}<w:r><w:tab/></w:r>{_r(x, _car(st["B"], z, B_))}</w:p>')
        elif k == "capitolo":
            _, nome, f, dida, testi = p; ncap += 1; num = f"{ncap:02d}"; tondo = stile in ("orbita", "notte"); ritratto = f and not D._disegno(f) and f["largo"] / f["alto"] < 1.05; bollo = 78; sul = "FFFFFF"
            def numero(x, y): P.sagoma(x, y, bollo, bollo, st["due"] if stile == "orbita" else st["acc"], "ellipse" if tondo else "rect", testo=P.riga(num, 30, sul, st["T"], True, lato="center"), centro=True)
            if ritratto:                                                   # ritratto: a destra, col titolo di fianco
                hf = 380; P.foto(330, 0, PW - 330, hf, f, rid(f)); numero(330 - bollo / 2, hf - bollo - 26); t, c, n = _grande(st, nome, 262, 210, 46, 3); at = n * c * st["riga"] / 100 * 1.1; B.append(P.vuoto(max(20, hf - 64 - at - 40))); B.append(intesta(nome, c, st["scuro"], LARGO - 300, 66, 262)); y = hf + 26
            else:
                hf = 292 if f else 176; t, c, n = _grande(st, nome, LARGO, 104, 50, 2); corto = sum(len(x) for x, _ in testi) < 620
                alto = sum(D._righe(x, (17 if corto else 14) if i == 0 else 12.5 if corto else 10.5, TW * .96, st["B"]) * ((24.2 if corto else 20) if i == 0 else 20.3 if corto else 17) + 12 for i, (x, _) in enumerate(testi)) + n * c * st["riga"] / 100 * 1.1 + 81 + 62 + 24 * sum(len(v) for _, v in testi) + 30
                if f: hf = max(150, min(hf, PH - alto))                  # molto testo: la foto si abbassa, e il capitolo resta in una pagina sola
                if f and D._disegno(f): P.sagoma(0, 0, PW, hf, st["carta"]); q = min((PW - 120) / f["largo"], (hf - 56) / f["alto"]); P.foto((PW - f["largo"] * q) / 2, 24, f["largo"] * q, f["alto"] * q, f, rid(f))
                elif f: P.foto(0, 0, PW, hf, f, rid(f))
                else: P.sagoma(0, 0, PW, hf, st["scuro"])
                numero(COL, hf - bollo / 2); t, c, n = _grande(st, nome, LARGO, 104, 50, 2); at = n * c * st["riga"] / 100 * 1.1; B.append(P.vuoto(hf - 64 + bollo / 2 + 20)); B.append(intesta(nome, c, st["scuro"], 0, 22)); y = hf + bollo / 2 + 20 + at + 22
            if dida: P.sagoma(COL, y + 3, 138, 1, st["filo"]); P.sagoma(COL, y + 12, 138, D._righe(dida, 8.5, 130, st["B"]) * 12.4, None, testo=P.riga(dida, 8.5, st["tenue"], riga=1.45)); y += 12 + D._righe(dida, 8.5, 134, st["B"]) * 12.4 + 26
            fr = [y for x, _ in testi[1:] + testi[:1] for y in re.split(r"(?<=[a-zà-ÿ\d)»][.!?])\s+(?=[A-ZÀ-Ý«])", x)]; g = next((y for y in fr if D.cifra(y) and len(y) < 210), "")
            if g:                                                          # il numero che resta in mente, enorme nella colonna stretta
                q = D.cifra(g); z, _ = D.misura(q, 142, 60, st["T"], 54, 15, 1, 1); P.sagoma(COL, y, 142, z * 1.15, None, testo=P.riga(q, z, st["acc"], st["T"], True, riga=1.1)); P.sagoma(COL, y + z * 1.2 + 6, 138, D._righe(g, 9, 130, st["B"]) * 13.5, None, testo=P.riga(g, 9, st["inch"], riga=1.5))
            fuori = P.x; P.x = []; B += P.cornici; P.cornici = []
            corto = sum(len(x) for x, _ in testi) < 620                    # poche parole: scritte più grandi, la pagina resta piena
            for i, (x, v) in enumerate(testi):
                z = (17 if corto else 14) if i == 0 else 12.5 if corto else 10.5; B.append(f'<w:p><w:pPr><w:spacing w:before="0" w:after="{tw(14 if i == 0 else 9)}" w:line="{tw(z * (1.42 if i == 0 else 1.62))}" w:lineRule="exact"/></w:pPr>{"".join(fuori) if i == 0 else ""}{_r(x, _car(st["B"], z, st["scuro"], True) if i == 0 else "")}{richiami(v)}</w:p>')
        elif k == "schede":                                                # i dati in riquadri, tre per riga
            B.append(_p(p[1], "", f'<w:keepNext/><w:spacing w:before="{tw(34)}" w:after="{tw(10)}"/>{larga}').replace("<w:r>", "<w:r><w:rPr>" + _car(st["T"], 16, st["acc"], True) + "</w:rPr>", 1)); v = p[2][:6 if len(tit) < (10 if st["alto"] else 8) else 3]; n = 3 if len(v) > 4 or len(v) == 3 else 2; w = tw(LARGO) // n; x = f'<w:tbl><w:tblPr><w:tblW w:w="{w * n}" w:type="dxa"/><w:tblInd w:w="-{tw(TX - COL)}" w:type="dxa"/><w:tblBorders>' + "".join(f'<w:{z} w:val="single" w:sz="48" w:space="0" w:color="FFFFFF"/>' for z in ("insideH", "insideV")) + '</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="180" w:type="dxa"/><w:left w:w="200" w:type="dxa"/><w:bottom w:w="180" w:type="dxa"/><w:right w:w="160" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>' + f'<w:gridCol w:w="{w}"/>' * n + "</w:tblGrid>"
            for i in range(0, len(v), n):
                x += "<w:tr><w:trPr><w:cantSplit/></w:trPr>"
                for j in range(n):
                    a, t = v[i + j] if i + j < len(v) else ("", ""); sc = i + j == 0; z = D.misura(t, w / 20 - 20, 52, st["T"], 19, 10, 1.05)[0] if t else 10
                    x += f'<w:tc><w:tcPr><w:tcW w:w="{w}" w:type="dxa"/>' + (f'<w:shd w:val="clear" w:color="auto" w:fill="{st["scuro"] if sc else st["carta"]}"/>' if t else "") + f'</w:tcPr>{P.riga(a, 8.5, st["suscuro"] if sc else st["tenue"], dopo=5)}{P.riga(t, z, "FFFFFF" if sc else st["scuro"], st["T"], True, riga=1.12)}</w:tc>'
                x += "</w:tr>"
            B.append(x + "</w:tbl>" + _p("", pr='<w:spacing w:before="0" w:after="0" w:line="20" w:lineRule="exact"/>'))
        elif k == "date":                                                  # gli anni in grande, un filo fra l'uno e l'altro
            t, c, n = _grande(st, p[1], LARGO, 110, 58, 2); P.sagoma(0, 0, PW, 14, st["acc"]); B.append(P.vuoto(14)); B.append(intesta(p[1], c, st["scuro"], 0, 26)); u = tw(TX - COL); x = f'<w:tbl><w:tblPr><w:tblW w:w="{tw(LARGO)}" w:type="dxa"/><w:tblInd w:w="-{u}" w:type="dxa"/><w:tblBorders>' + "".join(f'<w:{z} w:val="single" w:sz="4" w:space="0" w:color="{st["filo"]}"/>' for z in ("top", "bottom", "insideH")) + f'</w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="190" w:type="dxa"/><w:left w:w="0" w:type="dxa"/><w:bottom w:w="190" w:type="dxa"/><w:right w:w="120" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid><w:gridCol w:w="{u}"/><w:gridCol w:w="{tw(TW)}"/></w:tblGrid>'
            for a, t in p[2]: z = D.misura(a, TX - COL - 14, 44, st["T"], 34, 12, 1, 1)[0]; x += f'<w:tr><w:trPr><w:cantSplit/></w:trPr><w:tc><w:tcPr><w:tcW w:w="{u}" w:type="dxa"/></w:tcPr>{P.riga(a, z, st["acc"], st["T"], True, riga=1.08)}</w:tc><w:tc><w:tcPr><w:tcW w:w="{tw(TW)}" w:type="dxa"/><w:vAlign w:val="center"/></w:tcPr>{P.riga(t, 12, st["inch"], riga=1.45)}</w:tc></w:tr>'
            B.append(x + "</w:tbl>" + _p("", pr='<w:spacing w:after="60"/>'))
        elif k == "h1" and st: t, c, n = _grande(st, p[1], LARGO, 110, 58, 2); P.sagoma(0, 0, PW, 14, st["acc"]); B.append(P.vuoto(14)); B.append(intesta(p[1], c, st["scuro"], 0, 22))
        elif k == "h1":
            ih += 1; B.append(f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:bookmarkStart w:id="{ih}" w:name="_Toc{1000 + ih}"/>{_r(p[1])}<w:bookmarkEnd w:id="{ih}"/></w:p>')
        elif k == "h2": B.append(_p(p[1], "Heading2"))
        elif k == "p":
            f = ""
            for t, u in (p[2] if len(p) > 2 else []):
                note.append((t, u))                                        # una nota per ogni richiamo: due richiami alla stessa nota LibreOffice li sfasa
                f += f'<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteReference w:id="{len(note) + 1}"/></w:r>'
            B.append(_p(p[1], pr=larga if len(p) > 3 else "", dentro=f))
        elif k == "lista": B += [_p(x, "Lista") for x in p[1]]
        elif k == "foto": nf += 1; B.append(f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="0"/><w:jc w:val="center"/></w:pPr>{foto(p[1], 420, 290)}</w:p>'); B.append(_p(("Figura" if it else "Figure") + f" {nf}. {p[2]}", "Caption", '<w:jc w:val="center"/>'))
        elif k == "tabella":
            nt += 1; r = p[2]; n = max(map(len, r)); largo = tw(LARGO) if st else 9240; w = [round(largo * .36), round(largo * .64)] if n == 2 else [largo // n] * n
            if st and n > 2: lu = [min(26, max(5, *(len(str(y[j])) if j < len(y) else 0 for y in r))) for j in range(n)]; w = [round(largo * x / sum(lu)) for x in lu]
            destra = [all(re.fullmatch(r"[-+−\d.,\s%€$]*", str(y[j]) if j < len(y) else "") for y in r[1:]) and j > 0 for j in range(n)]
            B.append(_p(("Tabella" if it else "Table") + f" {nt}. {p[1]}", "Caption", '<w:keepNext/><w:spacing w:before="240" w:after="100"/>' + larga)); n_, b_, v_, l_ = (st["scuro"], st["inch"], st["carta"], st["filo"]) if st else (NOTTE, BLU, VELO, LINEA)
            testa = len(p) > 3 and p[3]; x = f'<w:tbl><w:tblPr><w:tblW w:w="{largo}" w:type="dxa"/>{f"<w:tblInd w:w={chr(34)}-{tw(TX - COL)}{chr(34)} w:type={chr(34)}dxa{chr(34)}/>" if st else ""}<w:tblBorders><w:top w:val="single" w:sz="8" w:color="{b_}"/><w:bottom w:val="single" w:sz="8" w:color="{b_}"/><w:insideH w:val="single" w:sz="4" w:color="{l_}"/></w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="70" w:type="dxa"/><w:left w:w="110" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/><w:right w:w="110" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{z}"/>' for z in w) + "</w:tblGrid>"
            for i, y in enumerate(r):
                capo = testa and i == 0; x += "<w:tr><w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if capo else "") + "</w:trPr>"
                for j in range(n):
                    t = str(y[j]) if j < len(y) else ""; forte = capo or not testa and j == 0; num = testa and destra[j]
                    x += f'<w:tc><w:tcPr><w:tcW w:w="{w[j]}" w:type="dxa"/>{"<w:shd w:val=" + chr(34) + "clear" + chr(34) + " w:fill=" + chr(34) + (n_ if capo else "FFFFFF" if st else v_) + chr(34) + "/>" if forte else ""}<w:vAlign w:val="center"/></w:tcPr><w:p><w:pPr><w:spacing w:after="0" w:line="264" w:lineRule="auto"/>{"<w:jc w:val=" + chr(34) + "right" + chr(34) + "/>" if num else ""}</w:pPr>{_r(t, ("<w:b/>" if forte else "") + ("<w:color w:val=" + chr(34) + ("FFFFFF" if capo else n_) + chr(34) + "/>" if forte else "") + "<w:sz w:val=" + chr(34) + "20" + chr(34) + "/>")}</w:p></w:tc>'
                x += "</w:tr>"
            B.append(x + "</w:tbl>" + _p("", pr='<w:spacing w:after="160"/>'))
        elif k == "grafico" and X:
            g = p[1]; graf.append(g); rel.append((REL + "/chart", f"charts/chart{len(graf)}.xml", "")); n = len(rel); ids[0] += 1; a = 250; w_ = LARGO if st else 462
            B.append(f'<w:p><w:pPr><w:spacing w:before="120" w:after="{tw(18)}"/>{larga}</w:pPr><w:r><w:drawing><wp:inline distT="0" distB="0" distL="0" distR="0"><wp:extent cx="{round(w_ * EMU)}" cy="{a * EMU}"/><wp:docPr id="{ids[0]}" name="Grafico" descr={quoteattr(e(g["titolo"]))}/><wp:cNvGraphicFramePr/><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" r:id="rId{n}"/></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>')
        elif k == "fonti": z = '<w:sz w:val="17"/>' if st else ""; B += [f'<w:p><w:pPr><w:spacing w:after="{70 if st else 90}" w:line="{250 if st else 276}" w:lineRule="auto"/><w:ind w:left="{420 - (tw(TX - COL) if st else 0)}" w:hanging="420"/></w:pPr>{_r(f"[{i}]  ", z)}{_r(t, z)}{_r("  ") + link(rel, u if len(u) < 90 else u[:87] + "…", u) if u else ""}</w:p>' for i, (t, u) in enumerate(p[1], 1)]
        elif k == "salto": st or B.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        elif k == "indice":
            c = lambda t: f'<w:r><w:fldChar w:fldCharType="{t}"/></w:r>'; q = lambda t: f'<w:r><w:instrText xml:space="preserve">{t}</w:instrText></w:r>'
            if st: P.sagoma(0, 0, PW, 14, st["acc"]); B.append(P.vuoto(14)); t, z, _ = _grande(st, "Indice" if it else "Contents", LARGO, 90, 76, 1); B.append(f'<w:p><w:pPr><w:spacing w:before="0" w:after="{tw(34)}" w:line="{tw(z * 1.05)}" w:lineRule="exact"/>{larga}</w:pPr>{_r(t, _car(st["T"], z, st["scuro"], True))}</w:p>')
            else: B.append(_p("Indice" if it else "Contents", pr='<w:spacing w:after="160"/>').replace("<w:r>", f'<w:r><w:rPr><w:rFonts w:ascii="Space Grotesk" w:hAnsi="Space Grotesk"/><w:b/><w:color w:val="{NOTTE}"/><w:sz w:val="38"/></w:rPr>', 1))
            for i, x in enumerate(tit, 1): B.append(f'<w:p><w:pPr><w:pStyle w:val="TOC1"/></w:pPr>{c("begin") + q(" TOC \\o &quot;1-1&quot; \\h \\z \\u ") + c("separate") if i == 1 else ""}<w:hyperlink w:anchor="_Toc{1000 + i}">{_r(x)}<w:r><w:tab/></w:r>{c("begin")}{q(f" PAGEREF _Toc{1000 + i} \\h ")}{c("separate")}<w:r><w:t>{pagine[i - 1] if pagine else i + 2}</w:t></w:r>{c("end")}</w:hyperlink>{c("end") if i == len(tit) else ""}</w:p>')
            st or B.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
    ns = f'xmlns:w="{W}" xmlns:r="{REL}" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture" xmlns:wps="http://schemas.microsoft.com/office/word/2010/wordprocessingShape" xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006"'
    R = lambda v: T + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(f'<Relationship Id="rId{i}" Type="{t}" Target={quoteattr(d)}{x}/>' for i, (t, d, x) in enumerate(v, 1)) + "</Relationships>"
    N = "".join(f'<w:footnote w:id="{i}"><w:p><w:pPr><w:pStyle w:val="FootnoteText"/></w:pPr><w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteRef/></w:r>{_r(" " + t + " ")}{link(frel, u if len(u) < 80 else u[:77] + "…", u) if u else ""}</w:p></w:footnote>' for i, (t, u) in enumerate(note, 2))
    ct = "application/vnd.openxmlformats-officedocument.wordprocessingml."
    F = {"[Content_Types].xml": T + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="jpg" ContentType="image/jpeg"/><Default Extension="png" ContentType="image/png"/>' + "".join(f'<Override PartName="/word/{f}.xml" ContentType="{ct}{t}+xml"/>' for f, t in (("document", "document.main"), ("styles", "styles"), ("numbering", "numbering"), ("footnotes", "footnotes"), ("settings", "settings"), ("footer1", "footer"))) + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
         "_rels/.rels": R([(REL + "/officeDocument", "word/document.xml", ""), ("http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml", "")]),
         "docProps/core.xml": T + f'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{e(titolo)}</dc:title><dc:creator>Astro</dc:creator></cp:coreProperties>',
         "word/document.xml": T + f'<w:document {ns}><w:body>{"".join(B)}<w:sectPr><w:footerReference w:type="default" r:id="rId5"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar {chr(32).join(f"w:{a}={chr(34)}{b}{chr(34)}" for a, b in ((("top", tw(64)), ("right", tw(COL)), ("bottom", tw(62)), ("left", tw(TX))) if st else (("top", 1417), ("right", 1333), ("bottom", 1304), ("left", 1333))))} w:header="{0 if st else 708}" w:footer="{520 if st else 600}" w:gutter="0"/>{"<w:titlePg/>" if tit else ""}</w:sectPr></w:body></w:document>',
         "word/_rels/document.xml.rels": R(rel), "word/styles.xml": _stili("it-IT" if it else "en-US", st),
         "word/numbering.xml": T + f'<w:numbering xmlns:w="{W}"><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="425" w:hanging="283"/></w:pPr><w:rPr><w:color w:val="{ARANCIO}"/></w:rPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>',
         "word/footnotes.xml": T + f'<w:footnotes {ns}><w:footnote w:type="separator" w:id="0"><w:p><w:r><w:separator/></w:r></w:p></w:footnote><w:footnote w:type="continuationSeparator" w:id="1"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>{N}</w:footnotes>', "word/_rels/footnotes.xml.rels": R(frel),
         "word/settings.xml": T + f'<w:settings xmlns:w="{W}"><w:footnotePr><w:footnote w:id="0"/><w:footnote w:id="1"/></w:footnotePr><w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>',
         "word/footer1.xml": T + f'<w:ftr xmlns:w="{W}"><w:p><w:pPr><w:tabs><w:tab w:val="right" w:pos="{tw(TW) if st else 9240}"/></w:tabs><w:spacing w:after="0"/>{larga}</w:pPr>{_r(titolo[:70] if tit else "", f"<w:color w:val={chr(34)}{GRIGIO}{chr(34)}/><w:sz w:val={chr(34)}17{chr(34)}/>")}<w:r><w:tab/></w:r><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'}
    libri = {}
    for i, g in enumerate(graf, 1):                                        # il grafico coi suoi dati dentro: in Word si apre e si cambia
        k = len(g["nomi"]) + 1; L_ = X.lettera; q = X.grafico(g["tipo"], "", g["nomi"], g["serie"], ("", f"Dati!$A$2:$A${k}", [f"Dati!${L_(j + 1)}$2:${L_(j + 1)}${k}" for j in range(len(g["serie"]))], [f"Dati!${L_(j + 1)}$1" for j in range(len(g["serie"]))]), '<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData>', g["num"], False); D.S = st or D.STILI["orbita"]
        F[f"word/charts/chart{i}.xml"] = D._vesti(q); F[f"word/charts/_rels/chart{i}.xml.rels"] = R([("http://schemas.openxmlformats.org/officeDocument/2006/relationships/package", f"../embeddings/Foglio{i}.xlsx", "")])
        with tempfile.TemporaryDirectory(prefix="astro-") as t_:
            X.scrivi(t_ + "/x", titolo, [{"nome": "Dati", "righe": [[""] + [a for a, _ in g["serie"]]] + [[a] + [s_[1][z] for s_ in g["serie"]] for z, a in enumerate(g["nomi"])]}])
            with open(t_ + "/x", "rb") as o: libri[f"word/embeddings/Foglio{i}.xlsx"] = o.read()
        F["[Content_Types].xml"] = F["[Content_Types].xml"].replace("</Types>", ('<Default Extension="xlsx" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"/>' if i == 1 else "") + f'<Override PartName="/word/charts/chart{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/></Types>')
    with zipfile.ZipFile(dove + ".n", "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in F.items(): z.writestr(k, v)
        for k, v in libri.items(): z.writestr(k, v)
        for f, m in media.items(): z.write(f, "word/media/" + m, zipfile.ZIP_STORED)
    os.replace(dove + ".n", dove)
    if tit and pagine is None:
        v = _pagine(dove)
        if len(v) == len(tit) and all(v): return scrivi(dove, titolo, sotto, pezzi, lingua, copertina, sopra, v, stile)
    return dove
