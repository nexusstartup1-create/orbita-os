"""Scrive un file .pptx vero, con titoli e testi che si modificano, nello stile di Orbita.   scrivi(percorso, titolo, sotto, diapositive, fonti, lingua)
Una diapositiva è {titolo, punti: [testo], foto: {file, largo, alto, png, didascalia} | None, fonti: [(testo, indirizzo)], note}, oppure con "tipo":
  linea (date: [(anno, testo)]) · scheda (dati: [(che cosa, valore)]) · grafico (grafico: {tipo, titolo, nomi, serie, num}) · ricorda (punti)."""
import os, re, tempfile, zipfile
from xml.sax.saxutils import escape, quoteattr

EMU = 12700; W, H = 960, 540                                              # in punti: 13,33 × 7,5 pollici
X = None                                                                  # foglio.py, per i grafici: lo mette lavori.py
NOTTE, BLU, CIELO, ARANCIO, INCH, GRIGIO, VELO, BIANCO = "12348C", "1F7CF0", "7AB8FF", "FF8A2A", "131A26", "5A6679", "EDF4FD", "FFFFFF"
TIT, TES = "Space Grotesk", "Manrope"
NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
T = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'; REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/"
e = lambda t: escape("".join(c for c in str(t) if c >= " " or c == "\t"))


def _xf(x, y, w, h): return f'<a:xfrm><a:off x="{round(x * EMU)}" y="{round(y * EMU)}"/><a:ext cx="{round(w * EMU)}" cy="{round(h * EMU)}"/></a:xfrm>'
def _pieno(c): return f'<a:solidFill><a:srgbClr val="{c}"/></a:solidFill>'


INTERA = re.compile(r"\b(?:att[oi]|monet[ae]|mapp[ae]|cart(?:a|e|ina) |schema|grafico|diagramma|document[oi]|manoscritt|lettera|coins?|map|chart|diagram|manuscript|letter|certificate)\b", re.I)      # queste, tagliate, non si leggono più


class _Dia:
    def __init__(s, L): s.n = 1; s.x = []; s.rel = [("slideLayout", "../slideLayouts/slideLayout1.xml", "")]; s.L = "it-IT" if L == "it" else "en-US"; s.nota = ""
    def _id(s): s.n += 1; return s.n
    def _collega(s, u):
        s.rel.append(("hyperlink", u, ' TargetMode="External"')); return f"rId{len(s.rel)}"

    def forma(s, x, y, w, h, colore, tipo="rect", nome="Forma", tondo=None):
        av = f'<a:avLst><a:gd name="adj" fmla="val {tondo}"/></a:avLst>' if tondo is not None else "<a:avLst/>"
        s.x.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{s._id()}" name="{nome}"/><p:cNvSpPr/><p:nvPr/></p:nvSpPr><p:spPr>{_xf(x, y, w, h)}<a:prstGeom prst="{tipo}">{av}</a:prstGeom>{_pieno(colore)}<a:ln><a:noFill/></a:ln></p:spPr></p:sp>')

    def testo(s, x, y, w, h, righe, corpo, colore=INCH, font=TES, grasso=False, posto="", ancora="t", punti=False, dopo=0, riga=100, nome="Testo"):
        """righe: testo oppure (testo, indirizzo)"""
        p = ""
        for r in righe:
            t, u = r if isinstance(r, tuple) else (r, ""); c = f'<a:hlinkClick r:id="{s._collega(u)}"/>' if u else ""
            pp = f'<a:pPr marL="{16 * EMU}" indent="{-16 * EMU}">' if punti else '<a:pPr marL="0" indent="0">'
            pp += f'<a:lnSpc><a:spcPct val="{riga * 1000}"/></a:lnSpc><a:spcBef><a:spcPts val="0"/></a:spcBef><a:spcAft><a:spcPts val="{dopo * 100}"/></a:spcAft>' + (f'<a:buClr><a:srgbClr val="{ARANCIO}"/></a:buClr><a:buFont typeface="Arial"/><a:buChar char="•"/>' if punti else "<a:buNone/>") + "</a:pPr>"
            p += f'<a:p>{pp}<a:r><a:rPr lang="{s.L}" sz="{round(corpo * 100)}" b="{int(grasso)}" dirty="0">{_pieno(colore)}<a:latin typeface="{font}"/><a:ea typeface="{font}"/><a:cs typeface="{font}"/>{c}</a:rPr><a:t>{e(t)}</a:t></a:r></a:p>'
        s.x.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{s._id()}" name="{nome}"/><p:cNvSpPr{"" if posto else " txBox=" + chr(34) + "1" + chr(34)}/><p:nvPr>{posto}</p:nvPr></p:nvSpPr><p:spPr>{_xf(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr>'
                   f'<p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0" anchor="{ancora}"><a:normAutofit/></a:bodyPr><a:lstStyle/>{p}</p:txBody></p:sp>')

    def foto(s, x, y, w, h, f, media, tondo=0, descr=""):
        """riempie il riquadro senza deformarla: taglia ai lati, o sotto (nei ritratti la testa sta in alto)"""
        a, b = f["largo"] / f["alto"], w / h; l = t = d = g = 0
        if f.get("png") or a > (1.1 if INTERA.search(f.get("didascalia") or "") else 2.2):                                              # disegni e schemi: interi, su un fondo chiaro
            s.forma(x, y, w, h, VELO, nome="Fondo"); k = min((w - 40) / f["largo"], (h - 40) / f["alto"]); x, y, w, h = x + (w - f["largo"] * k) / 2, y + (h - f["alto"] * k) / 2, f["largo"] * k, f["alto"] * k; b = a
        if a > b: l = d = round((1 - b / a) / 2 * 100000)
        else: k = 1 - a / b; t = round(k * .18 * 100000); g = round(k * .82 * 100000)
        s.rel.append(("image", "../media/" + media, "")); n = len(s.rel); forma = f'<a:prstGeom prst="roundRect"><a:avLst><a:gd name="adj" fmla="val {tondo}"/></a:avLst></a:prstGeom>' if tondo else '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>'
        s.x.append(f'<p:pic><p:nvPicPr><p:cNvPr id="{s._id()}" name="Foto" descr={quoteattr(e(descr))}/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr><p:blipFill><a:blip r:embed="rId{n}"/><a:srcRect l="{l}" t="{t}" r="{d}" b="{g}"/><a:stretch><a:fillRect/></a:stretch></p:blipFill><p:spPr>{_xf(x, y, w, h)}{forma}</p:spPr></p:pic>')

    def fonti(s, x, y, w, h, prima, v):
        """una riga con più collegamenti"""
        c = lambda t, u="": f'<a:r><a:rPr lang="{s.L}" sz="1050" dirty="0">{_pieno(GRIGIO)}<a:latin typeface="{TES}"/>' + (f'<a:hlinkClick r:id="{s._collega(u)}"/>' if u else "") + f"</a:rPr><a:t>{e(t)}</a:t></a:r>"
        p = c(prima) + c("  ·  ").join(c(a, u) for a, u in v); s.x.append(f'<p:sp><p:nvSpPr><p:cNvPr id="{s._id()}" name="Fonte"/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr><p:spPr>{_xf(x, y, w, h)}<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/></p:spPr><p:txBody><a:bodyPr wrap="square" lIns="0" tIns="0" rIns="0" bIns="0"><a:normAutofit/></a:bodyPr><a:lstStyle/><a:p>{p}</a:p></p:txBody></p:sp>')

    def grafico(s, x, y, w, h, n, descr):
        s.rel.append(("chart", f"../charts/chart{n}.xml", "")); s.x.append(f'<p:graphicFrame><p:nvGraphicFramePr><p:cNvPr id="{s._id()}" name="Grafico" descr={quoteattr(e(descr))}/><p:cNvGraphicFramePr/><p:nvPr/></p:nvGraphicFramePr>{_xf(x, y, w, h).replace("a:xfrm", "p:xfrm")}<a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" r:id="rId{len(s.rel)}"/></a:graphicData></a:graphic></p:graphicFrame>')

    def xml(s, sfondo): return T + f'<p:sld {NS}><p:cSld><p:bg><p:bgPr>{_pieno(sfondo)}<a:effectLst/></p:bgPr></p:bg><p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>{"".join(s.x)}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>'
    def rels(s): return _rels([(REL + t, d, x) for t, d, x in s.rel])


def _rels(v): return T + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(f'<Relationship Id="rId{i}" Type="{t}" Target={quoteattr(d)}{x}/>' for i, (t, d, x) in enumerate(v, 1)) + "</Relationships>"
TITOLO, CORPO = '<p:ph type="title"/>', '<p:ph type="body" idx="1"/>'


def _corpo(punti, w, h, massimo=22):
    """il carattere più grande con cui i punti ci stanno"""
    for c in range(massimo, 11, -1):
        righe = sum(-(-len(p) * c * .56 // (w - 16)) for p in punti)
        if righe * c * 1.3 + len(punti) * 12 <= h: return c
    return 12


def scrivi(dove, titolo, sotto, dia, fonti, lingua="it", copertina=None):
    t = lambda a, b: a if lingua == "it" else b; fogli = []; media = {}; graf = []

    def mette(f):
        if f["file"] not in media: media[f["file"]] = f"foto{len(media) + 1}." + ("png" if f.get("png") else "jpg")
        return media[f["file"]]
    # copertina
    d = _Dia(lingua); w = 452 if copertina else 780
    if copertina: d.foto(W - 432, 0, 432, H, copertina, mette(copertina), descr=titolo)
    d.forma(48, 150, 46, 6, ARANCIO, nome="Segno"); c = 54 if len(titolo) < 20 else 46 if len(titolo) < 34 else 36 if len(titolo) < 60 else 28
    d.testo(48, 172, w - 20, 210, [titolo], c, BIANCO, TIT, True, TITOLO, riga=92, nome="Titolo"); righe = max(1, -(-len(titolo) * c * .6 // (w - 20)), max(titolo.count(" ") + 1, 1) if len(titolo) * c * .6 > w - 20 and titolo.count(" ") < 2 else 1); d.testo(48, min(396, 172 + righe * c * 1.12 + 22), w - 40, 96, [sotto], 17, "C9DCFB", posto=CORPO, riga=118, nome="Sottotitolo"); fogli.append((d, NOTTE))
    # contenuto: la foto una volta a destra e una a sinistra; senza foto il testo prende tutto
    def testata(d, x, m, w):
        c = 34 if len(x["titolo"]) < 26 else 28 if len(x["titolo"]) < 48 else 23; d.testo(m, 44, w, 84, [x["titolo"]], c, NOTTE, TIT, True, TITOLO, "b", riga=92, nome="Titolo"); d.forma(m, 142, 38, 5, ARANCIO, nome="Segno")
    def piede(d, x, m, w, i, col=GRIGIO):
        fo = x.get("fonti") or ([x["fonte"]] if x.get("fonte") else [])
        if fo: d.fonti(m, 498, w - 44, 18, t("Fonti: ", "Sources: ") if len(fo) > 1 else t("Fonte: ", "Source: "), [(a if len(a) < (84, 46, 32)[min(2, len(fo) - 1)] else a[:(82, 44, 30)[min(2, len(fo) - 1)]] + "…", u) for a, u in fo])
        d.testo(m + w - 34, 499, 34, 18, [str(i + 2)], 11, col, grasso=True, nome="Numero")
    n_foto = 0
    for i, x in enumerate(dia):
        d = _Dia(lingua); d.nota = x.get("note", ""); f = x.get("foto"); tipo = x.get("tipo", ""); fondo = BIANCO
        if tipo == "linea":
            testata(d, x, 48, 864); v = x["date"]; n = len(v); p = 864 / n; d.forma(48, 250, 864, 3, CIELO, nome="Linea")
            for k, (a, y) in enumerate(v):
                a0 = 48 + p * k; d.forma(a0, 243, 17, 17, ARANCIO if k in (0, n - 1) else BLU, "ellipse", "Punto"); d.testo(a0, 192, p - 12, 40, [a], 24 if len(a) < 6 else 17, NOTTE, TIT, True, ancora="b", nome="Anno"); d.testo(a0, 276, p - 16, 200, [y], 15 if n < 6 else 14, INCH, riga=112, nome="Fatto")
            piede(d, x, 48, 864, i)
        elif tipo == "scheda":
            testata(d, x, 48, 864); v = x["dati"]; 
            for k, (a, y) in enumerate(v):
                a0, b0 = 48 + 438 * (k % 2), 172 + 104 * (k // 2); d.forma(a0, b0, 426, 92, VELO, "roundRect", "Riquadro", 9000); d.testo(a0 + 20, b0 + 14, 386, 18, [a], 12.5, GRIGIO, nome="Che cosa"); d.testo(a0 + 20, b0 + 35, 386, 48, [y], 22 if len(y) < 28 else 16.5 if len(y) < 46 else 14, NOTTE, TIT, True, riga=96, nome="Valore")
            piede(d, x, 48, 864, i)
        elif tipo == "grafico" and X:
            testata(d, x, 48, 864); graf.append(x["grafico"]); d.grafico(48, 160, 864, 326, len(graf), x["titolo"]); piede(d, x, 48, 864, i)
        elif tipo == "ricorda":
            fondo = NOTTE; d.testo(48, 44, 864, 84, [x["titolo"]], 36, BIANCO, TIT, True, TITOLO, "b", nome="Titolo"); d.forma(48, 142, 46, 6, ARANCIO, nome="Segno"); h = 306 / max(1, len(x["punti"]))
            for k, y in enumerate(x["punti"]): d.testo(48, 176 + h * k, 60, h - 14, [str(k + 1)], 40, CIELO, TIT, True, nome="Cifra"); d.testo(112, 182 + h * k, 780, h - 14, [y], 21 if len(y) < 130 else 18, BIANCO, riga=112, nome="Punto")
            d.testo(878, 499, 34, 18, [str(i + 2)], 11, CIELO, grasso=True, nome="Numero")
        else:
            sx = bool(f) and n_foto % 2 == 1; n_foto += bool(f); m = 404 if sx else 48; w = 508 if f else 780; dd = f and f.get("didascalia")
            if f:
                a0 = 0 if sx else W - 356; d.foto(a0, 0, 356, H - (46 if dd else 0), f, mette(f), descr=dd or x["titolo"])
                if dd: d.forma(a0, H - 46, 356, 46, NOTTE, nome="Fascia"); d.testo(a0 + 16, H - 41, 326, 36, [dd if len(dd) < 104 else dd[:101].rsplit(" ", 1)[0] + "…"], 10.5, BIANCO, ancora="ctr", riga=104, nome="Didascalia")
            else: d.forma(W - 60, 0, 60, H, CIELO if i % 2 else BLU, nome="Fascia")
            testata(d, x, m, w); d.testo(m, 170, w, 304, x["punti"], _corpo(x["punti"], w, 300), INCH, posto=CORPO, punti=len(x["punti"]) > 1, dopo=11, riga=112, nome="Testo"); piede(d, x, m, w, i)
        fogli.append((d, fondo))
    # fonti: prima i testi, poi le foto con autore e licenza (molte lo chiedono)
    for i in range(0, max(1, len(fonti)), 14):
        d = _Dia(lingua); d.testo(48, 40, 780, 54, [t("Fonti", "Sources") if i == 0 else t("Fonti, seguito", "Sources, continued")], 34, NOTTE, TIT, True, TITOLO, "b", nome="Titolo"); d.forma(48, 106, 38, 5, ARANCIO, nome="Segno")
        d.testo(48, 130, 864, 370, fonti[i:i + 14], 12.5, INCH, posto=CORPO, dopo=6, riga=108, nome="Fonti"); fogli.append((d, VELO))

    n = len(fogli); P = "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties"
    gruppo = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr/>'
    ph = lambda i, tipo, nome, x: f'<p:sp><p:nvSpPr><p:cNvPr id="{i}" name="{nome}"/><p:cNvSpPr><a:spLocks noGrp="1"/></p:cNvSpPr><p:nvPr>{tipo}</p:nvPr></p:nvSpPr><p:spPr>{x}</p:spPr><p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:r><a:rPr lang="it-IT"/><a:t>{nome}</a:t></a:r></a:p></p:txBody></p:sp>'
    posti = ph(2, TITOLO, t("Titolo", "Title"), _xf(48, 44, 780, 84)) + ph(3, CORPO, t("Testo", "Text"), _xf(48, 170, 780, 304))
    liv = lambda c, z, b, f: f'<a:lvl1pPr marL="0" indent="0"><a:buNone/><a:defRPr sz="{z}" b="{b}">{_pieno(c)}<a:latin typeface="{f}"/></a:defRPr></a:lvl1pPr>'
    colori = "".join(f'<a:{k}><a:srgbClr val="{v}"/></a:{k}>' for k, v in (("dk1", INCH), ("lt1", BIANCO), ("dk2", NOTTE), ("lt2", VELO), ("accent1", BLU), ("accent2", ARANCIO), ("accent3", CIELO), ("accent4", NOTTE), ("accent5", "14995A"), ("accent6", GRIGIO), ("hlink", BLU), ("folHlink", GRIGIO)))
    tre = lambda x: x * 3; linea = '<a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>'; pieno = '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>'
    F = {
        "[Content_Types].xml": T + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="jpg" ContentType="image/jpeg"/><Default Extension="png" ContentType="image/png"/><Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/><Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/><Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/><Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
            + "".join(f'<Override PartName="/ppt/slides/slide{i + 1}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>' for i in range(n)) + "</Types>",
        "_rels/.rels": _rels([(REL + "officeDocument", "ppt/presentation.xml", ""), (P, "docProps/core.xml", "")]),
        "docProps/core.xml": T + f'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{e(titolo)}</dc:title><dc:creator>Astro</dc:creator></cp:coreProperties>',
        "ppt/presentation.xml": T + f'<p:presentation {NS}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst><p:notesMasterIdLst><p:notesMasterId r:id="rId{n + 3}"/></p:notesMasterIdLst><p:sldIdLst>' + "".join(f'<p:sldId id="{256 + i}" r:id="rId{i + 2}"/>' for i in range(n)) + f'</p:sldIdLst><p:sldSz cx="{W * EMU}" cy="{H * EMU}"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>',
        "ppt/_rels/presentation.xml.rels": _rels([(REL + "slideMaster", "slideMasters/slideMaster1.xml", "")] + [(REL + "slide", f"slides/slide{i + 1}.xml", "") for i in range(n)] + [(REL + "theme", "theme/theme1.xml", ""), (REL + "notesMaster", "notesMasters/notesMaster1.xml", "")]),
        "ppt/slideMasters/slideMaster1.xml": T + f'<p:sldMaster {NS}><p:cSld><p:bg><p:bgPr>{_pieno(BIANCO)}<a:effectLst/></p:bgPr></p:bg><p:spTree>{gruppo}{posti}</p:spTree></p:cSld><p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/><p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst><p:txStyles><p:titleStyle>{liv(NOTTE, 3400, 1, TIT)}</p:titleStyle><p:bodyStyle>{liv(INCH, 2000, 0, TES)}</p:bodyStyle><p:otherStyle/></p:txStyles></p:sldMaster>',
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
        k = len(g["nomi"]) + 1; F[f"ppt/charts/chart{i}.xml"] = X.grafico(g["tipo"], "", g["nomi"], g["serie"], ("", f"Dati!$A$2:$A${k}", [f"Dati!${X.lettera(j + 1)}$2:${X.lettera(j + 1)}${k}" for j in range(len(g["serie"]))], [f"Dati!${X.lettera(j + 1)}$1" for j in range(len(g["serie"]))]), '<c:externalData r:id="rId1"><c:autoUpdate val="0"/></c:externalData>', g["num"])
        F[f"ppt/charts/_rels/chart{i}.xml.rels"] = _rels([(REL + "package", f"../embeddings/Foglio{i}.xlsx", "")]); parti += f'<Override PartName="/ppt/charts/chart{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/>'
        with tempfile.TemporaryDirectory() as tm:
            X.scrivi(tm + "/x", g["titolo"], [{"nome": "Dati", "larghe": [28, 18], "righe": [[""] + [a for a, _ in g["serie"]]] + [[n] + [v[j] for _, v in g["serie"]] for j, n in enumerate(g["nomi"])]}])
            with open(tm + "/x", "rb") as o: libri[f"ppt/embeddings/Foglio{i}.xlsx"] = o.read()
    F["[Content_Types].xml"] = F["[Content_Types].xml"].replace("</Types>", parti + "</Types>")
    with zipfile.ZipFile(dove + ".n", "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in (F | libri).items(): z.writestr(k, v)
        for f, m in media.items(): z.write(f, "ppt/media/" + m, zipfile.ZIP_STORED)
    os.replace(dove + ".n", dove); return dove
