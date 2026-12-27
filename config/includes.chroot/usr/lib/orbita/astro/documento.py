"""Scrive un .docx vero: titoli che fanno l'indice, note a piè di pagina, foto con la didascalia, tabelle, numeri di pagina.   scrivi(percorso, titolo, sotto, pezzi, lingua, copertina, sopra)
I pezzi, in fila: ("h1"|"h2", testo) · ("p", testo, [note]) · ("lista", [testi]) · ("foto", {file, largo, alto, png}, didascalia) · ("tabella", titolo, [righe]) · ("fonti", [(testo, indirizzo)]) · ("salto",) · ("indice",)
Una nota è (testo, indirizzo).  Nei testi [DA COMPLETARE …] viene evidenziato."""
import os, re, shutil, subprocess, tempfile, zipfile
from xml.sax.saxutils import escape, quoteattr

T = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'; REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"; W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
NOTTE, BLU, ARANCIO, INCH, GRIGIO, VELO, LINEA = "12348C", "1F7CF0", "FF8A2A", "131A26", "5A6679", "EDF4FD", "DFE8F3"; EMU = 12700
e = lambda t: escape("".join(c for c in str(t) if c >= " " or c == "\t"))
_VUOTO = re.compile(r"(\[(?:DA COMPLETARE|TO FILL IN)[^\]]*\])")


def _r(t, pr=""): return "".join(f'<w:r>{"<w:rPr>" + pr + ("<w:highlight w:val=" + chr(34) + "yellow" + chr(34) + "/>" if _VUOTO.match(x) else "") + "</w:rPr>" if pr or _VUOTO.match(x) else ""}<w:t xml:space="preserve">{e(x)}</w:t></w:r>' for x in _VUOTO.split(t) if x)
def _p(t, st="", pr="", dentro=""): return f'<w:p><w:pPr>{"<w:pStyle w:val=" + chr(34) + st + chr(34) + "/>" if st else ""}{pr}</w:pPr>{_r(t) if t else ""}{dentro}</w:p>'


def _stili(L):
    c = lambda f, z, col, b=0: f'<w:rPr><w:rFonts w:ascii="{f}" w:hAnsi="{f}" w:cs="{f}"/>{"<w:b/>" if b else ""}<w:color w:val="{col}"/><w:sz w:val="{z}"/><w:szCs w:val="{z}"/></w:rPr>'
    def st(i, n, ppr, rpr, base="Normal", dopo="Normal"): return f'<w:style w:type="paragraph" w:styleId="{i}"><w:name w:val="{n}"/>{"<w:basedOn w:val=" + chr(34) + base + chr(34) + "/>" if base else ""}<w:next w:val="{dopo}"/><w:qFormat/><w:pPr>{ppr}</w:pPr>{rpr}</w:style>'
    sp = lambda a, b, r=0: f'<w:spacing w:before="{a}" w:after="{b}"' + (f' w:line="{r}" w:lineRule="auto"' if r else "") + "/>"
    return T + f'<w:styles xmlns:w="{W}"><w:docDefaults><w:rPrDefault><w:rPr><w:rFonts w:ascii="Manrope" w:hAnsi="Manrope" w:cs="Manrope"/><w:color w:val="{INCH}"/><w:sz w:val="22"/><w:lang w:val="{L}"/></w:rPr></w:rPrDefault><w:pPrDefault><w:pPr>{sp(0, 160, 312)}</w:pPr></w:pPrDefault></w:docDefaults>' \
        + '<w:style w:type="paragraph" w:default="1" w:styleId="Normal"><w:name w:val="Normal"/><w:qFormat/></w:style>' + st("Title", "Title", sp(0, 160, 228), c("Space Grotesk", 72, NOTTE, 1)) + st("Subtitle", "Subtitle", sp(0, 240, 288), c("Manrope", 28, GRIGIO)) \
        + st("Heading1", "heading 1", "<w:keepNext/>" + sp(440, 160, 252) + '<w:outlineLvl w:val="0"/>', c("Space Grotesk", 38, NOTTE, 1)) + st("Heading2", "heading 2", "<w:keepNext/>" + sp(280, 100, 252) + '<w:outlineLvl w:val="1"/>', c("Space Grotesk", 27, BLU, 1)) \
        + st("Caption", "caption", sp(60, 260, 260), c("Manrope", 18, GRIGIO)) + st("FootnoteText", "footnote text", sp(0, 40, 240), c("Manrope", 17, GRIGIO)) + st("TOC1", "toc 1", f'<w:tabs><w:tab w:val="right" w:leader="dot" w:pos="9240"/></w:tabs>' + sp(60, 60), c("Manrope", 22, INCH)) + st("Lista", "List Bullet", '<w:numPr><w:numId w:val="1"/></w:numPr>' + sp(0, 80, 300), "") \
        + f'<w:style w:type="character" w:styleId="FootnoteReference"><w:name w:val="footnote reference"/><w:rPr><w:color w:val="{BLU}"/><w:vertAlign w:val="superscript"/></w:rPr></w:style><w:style w:type="character" w:styleId="Hyperlink"><w:name w:val="Hyperlink"/><w:rPr><w:color w:val="{BLU}"/></w:rPr></w:style></w:styles>'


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


def scrivi(dove, titolo, sotto, pezzi, lingua="it", copertina=None, sopra="", pagine=None):
    it = lingua == "it"; rel = [(REL + "/styles", "styles.xml", ""), (REL + "/numbering", "numbering.xml", ""), (REL + "/footnotes", "footnotes.xml", ""), (REL + "/settings", "settings.xml", ""), (REL + "/footer", "footer1.xml", "")]; note = []; frel = []; media = {}; ids = [0]; B = []; tit = [p[1] for p in pezzi if p[0] == "h1"]; ih = 0; nf = nt = 0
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
    def link(v, t, u): return f'<w:hyperlink r:id="{collega(v, u)}"><w:r><w:rPr><w:rStyle w:val="Hyperlink"/></w:rPr><w:t xml:space="preserve">{e(t)}</w:t></w:r></w:hyperlink>'
    if titolo and any(p[0] == "h1" for p in pezzi):                      # una relazione: copertina
        B.append(_p(sopra or ("Relazione" if it else "Report"), pr=f'<w:spacing w:before="{600 if copertina else 3600}" w:after="80"/>').replace("<w:r>", f'<w:r><w:rPr><w:b/><w:color w:val="{ARANCIO}"/><w:sz w:val="24"/></w:rPr>', 1)); B.append(_p(titolo, "Title")); sotto and B.append(_p(sotto, "Subtitle"))
        if copertina: B.append(f'<w:p><w:pPr><w:spacing w:before="240" w:after="0"/></w:pPr>{foto(copertina, 462, 350, copertina["largo"] / copertina["alto"] < 1.9 and not copertina.get("png"))}</w:p>'); copertina.get("dice") and B.append(_p(copertina["dice"], "Caption"))
        B.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
    elif titolo: B.append(_p(titolo, "Title").replace('<w:pStyle w:val="Title"/>', '<w:pStyle w:val="Title"/><w:spacing w:after="200"/>'))
    for p in pezzi:
        k = p[0]
        if k == "h1": ih += 1; B.append(f'<w:p><w:pPr><w:pStyle w:val="Heading1"/></w:pPr><w:bookmarkStart w:id="{ih}" w:name="_Toc{1000 + ih}"/>{_r(p[1])}<w:bookmarkEnd w:id="{ih}"/></w:p>')
        elif k == "h2": B.append(_p(p[1], "Heading2"))
        elif k == "p":
            f = ""
            for t, u in (p[2] if len(p) > 2 else []):
                note.append((t, u))                                        # una nota per ogni richiamo: due richiami alla stessa nota LibreOffice li sfasa
                f += f'<w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteReference w:id="{len(note) + 1}"/></w:r>'
            B.append(_p(p[1], dentro=f))
        elif k == "lista": B += [_p(x, "Lista") for x in p[1]]
        elif k == "foto": nf += 1; B.append(f'<w:p><w:pPr><w:keepNext/><w:spacing w:before="200" w:after="0"/><w:jc w:val="center"/></w:pPr>{foto(p[1], 420, 290)}</w:p>'); B.append(_p(("Figura" if it else "Figure") + f" {nf}. {p[2]}", "Caption", '<w:jc w:val="center"/>'))
        elif k == "tabella":
            nt += 1; r = p[2]; n = max(map(len, r)); largo = 9240; w = [round(largo * .36), round(largo * .64)] if n == 2 else [largo // n] * n
            B.append(_p(("Tabella" if it else "Table") + f" {nt}. {p[1]}", "Caption", '<w:keepNext/><w:spacing w:before="240" w:after="100"/>'))
            testa = len(p) > 3 and p[3]; x = f'<w:tbl><w:tblPr><w:tblW w:w="{largo}" w:type="dxa"/><w:tblBorders><w:top w:val="single" w:sz="8" w:color="{BLU}"/><w:bottom w:val="single" w:sz="8" w:color="{BLU}"/><w:insideH w:val="single" w:sz="4" w:color="{LINEA}"/></w:tblBorders><w:tblLayout w:type="fixed"/><w:tblCellMar><w:top w:w="70" w:type="dxa"/><w:left w:w="110" w:type="dxa"/><w:bottom w:w="70" w:type="dxa"/><w:right w:w="110" w:type="dxa"/></w:tblCellMar></w:tblPr><w:tblGrid>' + "".join(f'<w:gridCol w:w="{z}"/>' for z in w) + "</w:tblGrid>"
            for i, y in enumerate(r):
                capo = testa and i == 0; x += "<w:tr><w:trPr><w:cantSplit/>" + ("<w:tblHeader/>" if capo else "") + "</w:trPr>"
                for j in range(n):
                    t = str(y[j]) if j < len(y) else ""; forte = capo or not testa and j == 0; num = testa and not capo and re.fullmatch(r"[-\d.,\s%€$]+", t or "x")
                    x += f'<w:tc><w:tcPr><w:tcW w:w="{w[j]}" w:type="dxa"/>{"<w:shd w:val=" + chr(34) + "clear" + chr(34) + " w:fill=" + chr(34) + (NOTTE if capo else VELO) + chr(34) + "/>" if forte else ""}<w:vAlign w:val="center"/></w:tcPr><w:p><w:pPr><w:spacing w:after="0" w:line="264" w:lineRule="auto"/>{"<w:jc w:val=" + chr(34) + "right" + chr(34) + "/>" if num else ""}</w:pPr>{_r(t, ("<w:b/>" if forte else "") + ("<w:color w:val=" + chr(34) + ("FFFFFF" if capo else NOTTE) + chr(34) + "/>" if forte else "") + "<w:sz w:val=" + chr(34) + "20" + chr(34) + "/>")}</w:p></w:tc>'
                x += "</w:tr>"
            B.append(x + "</w:tbl>" + _p("", pr='<w:spacing w:after="160"/>'))
        elif k == "fonti": B += [f'<w:p><w:pPr><w:spacing w:after="90" w:line="276" w:lineRule="auto"/><w:ind w:left="420" w:hanging="420"/></w:pPr>{_r(f"[{i}]  ")}{_r(t)}{_r("  ") + link(rel, u if len(u) < 90 else u[:87] + "…", u) if u else ""}</w:p>' for i, (t, u) in enumerate(p[1], 1)]
        elif k == "salto": B.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
        elif k == "indice":
            c = lambda t: f'<w:r><w:fldChar w:fldCharType="{t}"/></w:r>'; q = lambda t: f'<w:r><w:instrText xml:space="preserve">{t}</w:instrText></w:r>'
            B.append(_p("Indice" if it else "Contents", pr='<w:spacing w:after="160"/>').replace("<w:r>", f'<w:r><w:rPr><w:rFonts w:ascii="Space Grotesk" w:hAnsi="Space Grotesk"/><w:b/><w:color w:val="{NOTTE}"/><w:sz w:val="38"/></w:rPr>', 1))
            for i, x in enumerate(tit, 1): B.append(f'<w:p><w:pPr><w:pStyle w:val="TOC1"/></w:pPr>{c("begin") + q(" TOC \\o &quot;1-1&quot; \\h \\z \\u ") + c("separate") if i == 1 else ""}<w:hyperlink w:anchor="_Toc{1000 + i}">{_r(x)}<w:r><w:tab/></w:r>{c("begin")}{q(f" PAGEREF _Toc{1000 + i} \\h ")}{c("separate")}<w:r><w:t>{pagine[i - 1] if pagine else i + 2}</w:t></w:r>{c("end")}</w:hyperlink>{c("end") if i == len(tit) else ""}</w:p>')
            B.append('<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
    ns = f'xmlns:w="{W}" xmlns:r="{REL}" xmlns:wp="http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:pic="http://schemas.openxmlformats.org/drawingml/2006/picture"'
    R = lambda v: T + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(f'<Relationship Id="rId{i}" Type="{t}" Target={quoteattr(d)}{x}/>' for i, (t, d, x) in enumerate(v, 1)) + "</Relationships>"
    N = "".join(f'<w:footnote w:id="{i}"><w:p><w:pPr><w:pStyle w:val="FootnoteText"/></w:pPr><w:r><w:rPr><w:rStyle w:val="FootnoteReference"/></w:rPr><w:footnoteRef/></w:r>{_r(" " + t + " ")}{link(frel, u if len(u) < 80 else u[:77] + "…", u) if u else ""}</w:p></w:footnote>' for i, (t, u) in enumerate(note, 2))
    ct = "application/vnd.openxmlformats-officedocument.wordprocessingml."
    F = {"[Content_Types].xml": T + '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="jpg" ContentType="image/jpeg"/><Default Extension="png" ContentType="image/png"/>' + "".join(f'<Override PartName="/word/{f}.xml" ContentType="{ct}{t}+xml"/>' for f, t in (("document", "document.main"), ("styles", "styles"), ("numbering", "numbering"), ("footnotes", "footnotes"), ("settings", "settings"), ("footer1", "footer"))) + '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/></Types>',
         "_rels/.rels": R([(REL + "/officeDocument", "word/document.xml", ""), ("http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml", "")]),
         "docProps/core.xml": T + f'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{e(titolo)}</dc:title><dc:creator>Astro</dc:creator></cp:coreProperties>',
         "word/document.xml": T + f'<w:document {ns}><w:body>{"".join(B)}<w:sectPr><w:footerReference w:type="default" r:id="rId5"/><w:pgSz w:w="11906" w:h="16838"/><w:pgMar w:top="1417" w:right="1333" w:bottom="1304" w:left="1333" w:header="708" w:footer="600" w:gutter="0"/>{"<w:titlePg/>" if tit else ""}</w:sectPr></w:body></w:document>',
         "word/_rels/document.xml.rels": R(rel), "word/styles.xml": _stili("it-IT" if it else "en-US"),
         "word/numbering.xml": T + f'<w:numbering xmlns:w="{W}"><w:abstractNum w:abstractNumId="0"><w:multiLevelType w:val="hybridMultilevel"/><w:lvl w:ilvl="0"><w:start w:val="1"/><w:numFmt w:val="bullet"/><w:lvlText w:val="•"/><w:lvlJc w:val="left"/><w:pPr><w:ind w:left="425" w:hanging="283"/></w:pPr><w:rPr><w:color w:val="{ARANCIO}"/></w:rPr></w:lvl></w:abstractNum><w:num w:numId="1"><w:abstractNumId w:val="0"/></w:num></w:numbering>',
         "word/footnotes.xml": T + f'<w:footnotes {ns}><w:footnote w:type="separator" w:id="0"><w:p><w:r><w:separator/></w:r></w:p></w:footnote><w:footnote w:type="continuationSeparator" w:id="1"><w:p><w:r><w:continuationSeparator/></w:r></w:p></w:footnote>{N}</w:footnotes>', "word/_rels/footnotes.xml.rels": R(frel),
         "word/settings.xml": T + f'<w:settings xmlns:w="{W}"><w:footnotePr><w:footnote w:id="0"/><w:footnote w:id="1"/></w:footnotePr><w:compat><w:compatSetting w:name="compatibilityMode" w:uri="http://schemas.microsoft.com/office/word" w:val="15"/></w:compat></w:settings>',
         "word/footer1.xml": T + f'<w:ftr xmlns:w="{W}"><w:p><w:pPr><w:tabs><w:tab w:val="right" w:pos="9240"/></w:tabs><w:spacing w:after="0"/></w:pPr>{_r(titolo[:70] if tit else "", f"<w:color w:val={chr(34)}{GRIGIO}{chr(34)}/><w:sz w:val={chr(34)}17{chr(34)}/>")}<w:r><w:tab/></w:r><w:r><w:fldChar w:fldCharType="begin"/></w:r><w:r><w:instrText xml:space="preserve"> PAGE </w:instrText></w:r><w:r><w:fldChar w:fldCharType="separate"/></w:r><w:r><w:t>1</w:t></w:r><w:r><w:fldChar w:fldCharType="end"/></w:r></w:p></w:ftr>'}
    with zipfile.ZipFile(dove + ".n", "w", zipfile.ZIP_DEFLATED) as z:
        for k, v in F.items(): z.writestr(k, v)
        for f, m in media.items(): z.write(f, "word/media/" + m, zipfile.ZIP_STORED)
    os.replace(dove + ".n", dove)
    if tit and pagine is None:
        v = _pagine(dove)
        if len(v) == len(tit) and all(v): return scrivi(dove, titolo, sotto, pezzi, lingua, copertina, sopra, v)
    return dove
