"""Scrive un .xlsx vero: numeri che sono numeri, formule che ricalcolano, colonne larghe il giusto, filtri, grafici.   scrivi(percorso, titolo, fogli)
Un foglio è {nome, larghe: [caratteri], righe: [[cella]], ferma: "A5", filtro: "A4:D20", unite: ["A1:D1"], alte: {riga: punti}, grafico: {...} | None, scelte: [(zona, "Sì,No")]}
Una cella è None, un testo, un numero, oppure (valore, stile) o ("=FORMULA", stile, risultato).   Gli stili sono i nomi di STILI."""
import os, re, zipfile
from xml.sax.saxutils import escape, quoteattr

T = '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'; REL = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"; X = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
NOTTE, BLU, ARANCIO, INCH, GRIGIO, VELO, LINEA = "12348C", "1F7CF0", "FF8A2A", "131A26", "5A6679", "EDF4FD", "DFE8F3"; COLORI = [BLU, ARANCIO, NOTTE, "7AB8FF", "14995A", GRIGIO]
e = lambda t: escape("".join(c for c in str(t) if c >= " " or c in "\t\n"))
FORM = {"int": 3, "dec": 4, "perc": 164, "euro": 165, "data": 14, "ora": 20, "testo": 0, "euro0": 166, "km": 167}
# nome: (carattere, sfondo, bordo, formato, allineamento)
_CAR = [(11, INCH, 0, "Manrope"), (24, NOTTE, 1, "Space Grotesk"), (11, GRIGIO, 0, "Manrope"), (11, "FFFFFF", 1, "Manrope"), (11, NOTTE, 1, "Manrope"), (10, BLU, 0, "Manrope"), (11, "0B5FD0", 0, "Manrope"), (9, GRIGIO, 1, "Manrope"), (20, NOTTE, 1, "Space Grotesk"), (14, NOTTE, 1, "Space Grotesk"), (11, "0E7A45", 0, "Manrope"), (20, "FFFFFF", 1, "Space Grotesk"), (9, "BFD0F5", 1, "Manrope")]
STILI = {"": (0, 0, 0, 0, ""), "titolo": (1, 0, 0, 0, ""), "sotto": (2, 0, 0, 0, "n"), "testa": (3, 2, 0, 0, "cw"), "testa_s": (3, 2, 0, 0, "w"), "testa_d": (3, 2, 0, 0, "dw"), "sezione": (9, 0, 0, 0, ""), "kpi": (7, 3, 3, 0, "k"), "kpi_scuro": (12, 2, 3, 0, "k"), "fonte": (5, 0, 0, 0, ""), "testo": (0, 0, 1, 0, "w"), "etichetta": (4, 3, 1, 0, "s"), "nota": (2, 0, 0, 0, "w"),
         **{k: (0, 0, 1, v, "d") for k, v in FORM.items() if k != "testo"}, **{"tot_" + k: (4, 3, 2, v, "d") for k, v in FORM.items()}, **{"entra_" + k: (6, 4, 1, v, "s" if k in ("testo", "data") else "d") for k, v in FORM.items()}, **{"kpi_" + k: (8, 3, 4, v, "k") for k, v in FORM.items()}, "kpi_intero": (8, 3, 4, 1, "k"), **{"forte_" + k: (11, 2, 4, v, "k") for k, v in FORM.items()}, **{"altro_" + k: (10, 0, 1, v, "" if k == "testo" else "d") for k, v in FORM.items()}, "ordine": (0, 0, 1, 1, "s"), "detto": (0, 0, 1, 0, "d"), "intero": (0, 0, 1, 1, "d"), "tot_intero": (4, 3, 2, 1, "d"), "entra_intero": (6, 4, 1, 1, "d")}
_N = {k: i for i, k in enumerate(STILI)}


class Testo(str):
    """scritto da altri: resta testo anche se comincia con «=»"""


def lettera(c):
    """0 → A, 27 → AB"""
    t = ""; c += 1
    while c: c, r = divmod(c - 1, 26); t = chr(65 + r) + t
    return t


def _stili():
    car = "".join(f'<font>{"<b/>" if b else ""}<sz val="{z}"/><color rgb="FF{c}"/><name val="{f}"/></font>' for z, c, b, f in _CAR)
    sf = '<fill><patternFill patternType="none"/></fill><fill><patternFill patternType="gray125"/></fill>' + "".join(f'<fill><patternFill patternType="solid"><fgColor rgb="FF{c}"/></patternFill></fill>' for c in (NOTTE, VELO, "F8FBFF"))
    lato = lambda k, s, c: f'<{k} style="{s}"><color rgb="FF{c}"/></{k}>'
    bo = "<border><left/><right/><top/><bottom/><diagonal/></border><border><left/><right/><top/>" + lato("bottom", "thin", LINEA) + "<diagonal/></border><border><left/><right/>" + lato("top", "medium", BLU) + "<bottom/><diagonal/></border>" \
        + "<border><left/>" + lato("right", "thick", "FFFFFF") + lato("top", "medium", BLU) + "<bottom/><diagonal/></border><border><left/>" + lato("right", "thick", "FFFFFF") + "<top/><bottom/><diagonal/></border>"
    al = {"": "", "n": '<alignment horizontal="left" vertical="center" wrapText="1"/>', "w": '<alignment horizontal="left" vertical="center" wrapText="1" indent="1"/>', "cw": '<alignment horizontal="center" vertical="center" wrapText="1"/>', "d": '<alignment horizontal="right" vertical="center" indent="1"/>', "dw": '<alignment horizontal="right" vertical="center" wrapText="1" indent="1"/>', "s": '<alignment horizontal="left" vertical="center" indent="1"/>', "k": '<alignment horizontal="left" vertical="center" indent="1" shrinkToFit="1"/>'}
    xf = "".join(f'<xf numFmtId="{n}" fontId="{c}" fillId="{s}" borderId="{b}" xfId="0" applyNumberFormat="1" applyFont="1" applyFill="1" applyBorder="1" applyAlignment="1">{al[a] or "<alignment vertical=" + chr(34) + "center" + chr(34) + "/>"}</xf>' for c, s, b, n, a in STILI.values())
    fm = '<numFmts count="4"><numFmt numFmtId="164" formatCode="0.0%"/><numFmt numFmtId="165" formatCode="#,##0.00\\ [$€-410]"/><numFmt numFmtId="166" formatCode="#,##0\\ [$€-410]"/><numFmt numFmtId="167" formatCode="0.0"/></numFmts>'
    return T + f'<styleSheet xmlns="{X}">{fm}<fonts count="{len(_CAR)}">{car}</fonts><fills count="5">{sf}</fills><borders count="5">{bo}</borders><cellStyleXfs count="1"><xf numFmtId="0" fontId="0" fillId="0" borderId="0"/></cellStyleXfs><cellXfs count="{len(STILI)}">{xf}</cellXfs><cellStyles count="1"><cellStyle name="Normal" xfId="0" builtinId="0"/></cellStyles><dxfs count="3"><dxf><font><color rgb="FFC0392B"/></font></dxf><dxf><font><b/><color rgb="FFB3261E"/></font><fill><patternFill><bgColor rgb="FFFDE8E6"/></patternFill></fill></dxf><dxf><font><b/><color rgb="FF0E7A45"/></font><fill><patternFill><bgColor rgb="FFE4F5EC"/></patternFill></fill></dxf></dxfs></styleSheet>'


def _cella(c, r, x):
    if x is None: return ""
    v, st, ris = (x + ("", None))[:3] if isinstance(x, tuple) else (x, "", None); q = f'<c r="{lettera(c)}{r}" s="{_N.get(st or "", 0)}"'
    if v is None or v == "": return q + "/>"
    if isinstance(v, str) and v.startswith("=") and not isinstance(v, Testo):
        t = "" if ris is None else f"<v>{e(ris)}</v>"; return q + (' t="str"' if isinstance(ris, str) else "") + f"><f>{e(v[1:])}</f>{t}</c>"
    if isinstance(v, (int, float)) and not isinstance(v, bool): return q + f"><v>{v!r}</v></c>"
    return q + f' t="inlineStr"><is><t xml:space="preserve">{e(v)}</t></is></c>'          # testo e basta: un "=" preso da internet non diventa mai una formula


def grafico(tipo, titolo, nomi, serie, rif=None, libro="", num="#,##0", chiaro=True):
    """tipo: colonne | impilate | barre | linea | torta.  serie: [(nome, [numeri])].  rif: (foglio, cella dei nomi, [celle dei numeri], [celle dei titoli]) per restare legato ai dati"""
    tx = lambda z, c, b=0: f'<c:txPr><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="{z}" b="{b}"><a:solidFill><a:srgbClr val="{c}"/></a:solidFill><a:latin typeface="Manrope"/></a:defRPr></a:pPr><a:endParaRPr lang="it-IT"/></a:p></c:txPr>'
    pt = lambda v: f'<c:ptCount val="{len(v)}"/>' + "".join(f'<c:pt idx="{i}"><c:v>{e(x)}</c:v></c:pt>' for i, x in enumerate(v) if x is not None)
    f = lambda z: f"<c:f>{e(z)}</c:f>"; pieno = lambda c: f'<a:solidFill><a:srgbClr val="{c}"/></a:solidFill>'; S = ""
    for i, (n, v) in enumerate(serie):
        c = COLORI[i % 6]; sp = f'<c:spPr><a:ln w="34925" cap="rnd">{pieno(c)}<a:round/></a:ln></c:spPr><c:marker>{"<c:symbol val=" + chr(34) + "none" + chr(34) + "/>" if len(v) > 30 else "<c:symbol val=" + chr(34) + "circle" + chr(34) + "/><c:size val=" + chr(34) + "6" + chr(34) + "/><c:spPr>" + pieno(c) + "</c:spPr>"}</c:marker>' if tipo == "linea" else f"<c:spPr>{pieno(c)}</c:spPr>" + ('<c:invertIfNegative val="0"/>' if tipo != "torta" else "")
        if tipo == "torta": sp = "".join(f'<c:dPt><c:idx val="{k}"/><c:bubble3D val="0"/><c:spPr>{pieno(COLORI[k % 6])}</c:spPr></c:dPt>' for k in range(len(v)))
        et = f'<c:dLbls><c:numFmt formatCode="{e(num if tipo != "torta" else "0%")}" sourceLinked="0"/><c:spPr><a:noFill/><a:ln><a:noFill/></a:ln></c:spPr>{tx(1000, INCH)}<c:showLegendKey val="0"/><c:showVal val="{int(tipo != "torta")}"/><c:showCatName val="0"/><c:showSerName val="0"/><c:showPercent val="{int(tipo == "torta")}"/><c:showBubbleSize val="0"/></c:dLbls>' if len(serie) == 1 and len(v) <= 12 else ""
        S += f'<c:ser><c:idx val="{i}"/><c:order val="{i}"/><c:tx><c:strRef>{f(rif[3][i]) if rif else f("Dati!B1")}<c:strCache>{pt([n])}</c:strCache></c:strRef></c:tx>{sp}{et}<c:cat><c:strRef>{f(rif[1]) if rif else f("Dati!A2")}<c:strCache>{pt(nomi)}</c:strCache></c:strRef></c:cat><c:val><c:numRef>{f(rif[2][i]) if rif else f("Dati!B2")}<c:numCache><c:formatCode>General</c:formatCode>{pt(v)}</c:numCache></c:numRef></c:val>' + ('<c:smooth val="0"/>' if tipo == "linea" else "") + "</c:ser>"
    if tipo == "torta": G = f'<c:pieChart><c:varyColors val="1"/>{S}<c:firstSliceAng val="0"/></c:pieChart>'; assi = ""
    else:
        capo = '<c:lineChart><c:grouping val="standard"/><c:varyColors val="0"/>' if tipo == "linea" else f'<c:barChart><c:barDir val="{"bar" if tipo == "barre" else "col"}"/><c:grouping val="{"stacked" if tipo == "impilate" else "clustered"}"/><c:varyColors val="0"/>'
        G = capo + S + ('<c:marker val="1"/>' if tipo == "linea" else ('<c:gapWidth val="45"/>' + ('<c:overlap val="100"/>' if tipo == "impilate" else ""))) + f'<c:axId val="111"/><c:axId val="112"/></c:{"line" if tipo == "linea" else "bar"}Chart>'
        assi = f'<c:catAx><c:axId val="111"/><c:scaling><c:orientation val="{"maxMin" if tipo == "barre" else "minMax"}"/></c:scaling><c:delete val="0"/><c:axPos val="{"l" if tipo == "barre" else "b"}"/><c:numFmt formatCode="General" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="low"/><c:spPr><a:ln w="9525">{pieno("B9C6D8")}</a:ln></c:spPr>{tx(1050, INCH)}<c:crossAx val="112"/><c:crosses val="autoZero"/>{"<c:tickLblSkip val=" + chr(34) + str(len(nomi) // 10) + chr(34) + "/>" if len(nomi) > 30 else ""}</c:catAx>'
        assi += f'<c:valAx><c:axId val="112"/><c:scaling><c:orientation val="minMax"/>{"" if tipo == "linea" or any(y is not None and y < 0 for x in serie for y in x[1]) else "<c:min val=" + chr(34) + "0" + chr(34) + "/>"}</c:scaling><c:delete val="0"/><c:axPos val="{"b" if tipo == "barre" else "l"}"/><c:majorGridlines><c:spPr><a:ln w="6350">{pieno("DFE8F3")}</a:ln></c:spPr></c:majorGridlines><c:numFmt formatCode="{e(num)}" sourceLinked="0"/><c:majorTickMark val="none"/><c:minorTickMark val="none"/><c:tickLblPos val="nextTo"/><c:spPr><a:ln><a:noFill/></a:ln></c:spPr>{tx(1000, GRIGIO)}<c:crossAx val="111"/><c:crosses val="{"max" if tipo == "barre" else "autoZero"}"/></c:valAx>'
    tit = f'<c:title><c:tx><c:rich><a:bodyPr/><a:lstStyle/><a:p><a:pPr><a:defRPr sz="1400" b="1"/></a:pPr><a:r><a:rPr lang="it-IT" sz="1400" b="1">{pieno(NOTTE)}<a:latin typeface="Space Grotesk"/></a:rPr><a:t>{e(titolo)}</a:t></a:r></a:p></c:rich></c:tx><c:layout><c:manualLayout><c:xMode val="edge"/><c:yMode val="edge"/><c:x val="0.015"/><c:y val="0.025"/></c:manualLayout></c:layout><c:overlay val="0"/></c:title>' if titolo else ""
    leg = f'<c:legend><c:legendPos val="{"r" if tipo == "torta" else "b"}"/><c:overlay val="0"/>{tx(1050, INCH)}</c:legend>' if len(serie) > 1 or tipo == "torta" else ""
    return T + f'<c:chartSpace xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="{REL}"><c:roundedCorners val="0"/><c:chart>{tit}<c:autoTitleDeleted val="{int(not titolo)}"/><c:plotArea><c:layout/>{G}{assi}</c:plotArea>{leg}<c:plotVisOnly val="1"/><c:dispBlanksAs val="gap"/></c:chart><c:spPr>{pieno("FFFFFF") if chiaro else "<a:noFill/>"}<a:ln><a:noFill/></a:ln></c:spPr>{libro}</c:chartSpace>'


def _pulito(n, gia):
    n = re.sub(r"[\\/*?:\[\]']", " ", n).strip()[:28] or "Foglio"; b = n; i = 2
    while n.lower() in gia: n = f"{b} {i}"; i += 1
    gia.add(n.lower()); return n


def scrivi(dove, titolo, fogli):
    F = {}; tipi = ""; gia = set(); nomi = [_pulito(f["nome"], gia) for f in fogli]; rel = lambda v: T + '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + "".join(f'<Relationship Id="rId{i}" Type="{t}" Target={quoteattr(d)}{x}/>' for i, (t, d, x) in enumerate(v, 1)) + "</Relationships>"; ng = nd = 0; nomi_def = ""
    for i, f in enumerate(fogli, 1):
        R = []; r = f["righe"]; col = "".join(f'<col min="{k}" max="{k}" width="{w}" customWidth="1"/>' for k, w in enumerate(f.get("larghe") or [], 1)); alte = f.get("alte") or {}; link = ""
        dati = "".join(f'<row r="{n}"' + (f' ht="{alte[n]}" customHeight="1"' if n in alte else "") + ">" + "".join(_cella(c, n, x) for c, x in enumerate(v)) + "</row>" for n, v in enumerate(r, 1))
        fermo = f.get("ferma"); m = re.match(r"([A-Z]+)(\d+)", fermo) if fermo else None
        vista = f'<sheetViews><sheetView showGridLines="0" workbookViewId="0"{" tabSelected=" + chr(34) + "1" + chr(34) if i == 1 else ""}>' + (f'<pane ySplit="{int(m[2]) - 1}" topLeftCell="A{m[2]}" activePane="bottomLeft" state="frozen"/>' if m else "") + "</sheetView></sheetViews>"
        for n, v in enumerate(r, 1):
            for c, x in enumerate(v):
                t = x[0] if isinstance(x, tuple) else x
                if isinstance(x, tuple) and x[1] == "fonte" and re.match(r"https?://\S+$", str(t)): R.append((REL + "/hyperlink", t, ' TargetMode="External"')); link += f'<hyperlink ref="{lettera(c)}{n}" r:id="rId{len(R)}"/>'
        g = f.get("grafico"); dis = ""
        if g:
            nd += 1; R.append((REL + "/drawing", f"../drawings/drawing{nd}.xml", "")); dis = f'<drawing r:id="rId{len(R)}"/>'; anc = ""; rd = []
            for g in g if isinstance(g, list) else [g]:
                ng += 1; (c0, r0), (c1, r1) = g["da"], g["a"]; q = "'" + nomi[g.get("foglio", i - 1)] + "'!"; z = lambda p: q + re.sub(r"([A-Z]+)(\d+)", r"$\1$\2", p); rd.append((REL + "/chart", f"../charts/chart{ng}.xml", "")); lu = f'<xdr:rowOff>0</xdr:rowOff>'
                F[f"xl/charts/chart{ng}.xml"] = grafico(g["tipo"], g["titolo"], g["nomi"], g["serie"], ("", z(g["rif"][0]), [z(x) for x in g["rif"][1]], [z(x) for x in g["rif"][2]]), num=g.get("num", "#,##0"))
                anc += f'<xdr:twoCellAnchor><xdr:from><xdr:col>{c0}</xdr:col><xdr:colOff>{g.get("rientro", 0)}</xdr:colOff><xdr:row>{r0}</xdr:row>{lu}</xdr:from><xdr:to><xdr:col>{c1}</xdr:col><xdr:colOff>0</xdr:colOff><xdr:row>{r1}</xdr:row>{lu}</xdr:to><xdr:graphicFrame macro=""><xdr:nvGraphicFramePr><xdr:cNvPr id="{len(rd) + 1}" name="Grafico {len(rd)}" descr={quoteattr(e(g["titolo"]))}/><xdr:cNvGraphicFramePr/></xdr:nvGraphicFramePr><xdr:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/></xdr:xfrm><a:graphic><a:graphicData uri="http://schemas.openxmlformats.org/drawingml/2006/chart"><c:chart xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" xmlns:r="{REL}" r:id="rId{len(rd)}"/></a:graphicData></a:graphic></xdr:graphicFrame><xdr:clientData/></xdr:twoCellAnchor>'
                tipi += f'<Override PartName="/xl/charts/chart{ng}.xml" ContentType="application/vnd.openxmlformats-officedocument.drawingml.chart+xml"/>'
            F[f"xl/drawings/drawing{nd}.xml"] = T + f'<xdr:wsDr xmlns:xdr="http://schemas.openxmlformats.org/drawingml/2006/spreadsheetDrawing" xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main">{anc}</xdr:wsDr>'
            F[f"xl/drawings/_rels/drawing{nd}.xml.rels"] = rel(rd); tipi += f'<Override PartName="/xl/drawings/drawing{nd}.xml" ContentType="application/vnd.openxmlformats-officedocument.drawing+xml"/>'
        un = f.get("unite") or []; sc = f.get("scelte") or []; ro = f.get("rosse") or []
        cond = ext = ""; pr = len(ro)
        for zo, parola, bene in f.get("parole") or []: pr += 1; c0 = zo.split(":")[0]; cond += f'<conditionalFormatting sqref="{zo}"><cfRule type="cellIs" dxfId="{2 if bene else 1}" priority="{pr}" operator="equal"><formula>"{e(parola)}"</formula></cfRule></conditionalFormatting>'
        for k, (zo, massimo) in enumerate(f.get("barre") or []):              # piene, non sfumate: la seconda metà la leggono i programmi nuovi
            pr += 1; u = "{%08X-0B17-4A00-8000-0000000A5710}" % (i * 256 + k + 1); lim = ('<cfvo type="num" val="0"/>', f'<cfvo type="num" val="{massimo}"/>' if massimo else '<cfvo type="max"/>')
            cond += f'<conditionalFormatting sqref="{zo}"><cfRule type="dataBar" priority="{pr}"><dataBar>{lim[0]}{lim[1]}<color rgb="FFA9CDFB"/></dataBar><extLst><ext xmlns:x14="http://schemas.microsoft.com/office/spreadsheetml/2009/9/main" uri="{{B025F937-C7B1-47D3-B67F-A62EFF666E3E}}"><x14:id>{u}</x14:id></ext></extLst></cfRule></conditionalFormatting>'
            ext += f'<x14:conditionalFormatting xmlns:xm="http://schemas.microsoft.com/office/excel/2006/main"><x14:cfRule type="dataBar" id="{u}"><x14:dataBar minLength="0" maxLength="100" gradient="0"><x14:cfvo type="num"><xm:f>0</xm:f></x14:cfvo>' + (f'<x14:cfvo type="num"><xm:f>{massimo}</xm:f></x14:cfvo>' if massimo else '<x14:cfvo type="max"/>') + f'<x14:negativeFillColor rgb="FFFFB4AB"/><x14:axisColor rgb="FF{GRIGIO}"/></x14:dataBar></x14:cfRule><xm:sqref>{zo}</xm:sqref></x14:conditionalFormatting>'
        if ext: ext = f'<extLst><ext xmlns:x14="http://schemas.microsoft.com/office/spreadsheetml/2009/9/main" uri="{{78C0D931-6437-407d-A8EE-F0AAD7539E65}}"><x14:conditionalFormattings>{ext}</x14:conditionalFormattings></ext></extLst>'
        F[f"xl/worksheets/sheet{i}.xml"] = T + f'<worksheet xmlns="{X}" xmlns:r="{REL}"><sheetPr><tabColor rgb="FF{f.get("linguetta", BLU)}"/><pageSetUpPr fitToPage="1"/></sheetPr>{vista}<sheetFormatPr defaultRowHeight="21" customHeight="1"/>{"<cols>" + col + "</cols>" if col else ""}<sheetData>{dati}</sheetData>' \
            + (f'<autoFilter ref="{f["filtro"]}"/>' if f.get("filtro") else "") + (f'<mergeCells count="{len(un)}">' + "".join(f'<mergeCell ref="{x}"/>' for x in un) + "</mergeCells>" if un else "") + "".join(f'<conditionalFormatting sqref="{x}"><cfRule type="cellIs" dxfId="0" priority="{k}" operator="lessThan"><formula>0</formula></cfRule></conditionalFormatting>' for k, x in enumerate(ro, 1)) + cond \
            + (f'<dataValidations count="{len(sc)}">' + "".join(f'<dataValidation type="list" allowBlank="1" showErrorMessage="1" sqref="{z}"><formula1>"{e(v)}"</formula1></dataValidation>' for z, v in sc) + "</dataValidations>" if sc else "") + (f"<hyperlinks>{link}</hyperlinks>" if link else "") + '<pageMargins left="0.5" right="0.5" top="0.6" bottom="0.6" header="0.3" footer="0.3"/><pageSetup paperSize="9" orientation="landscape" fitToHeight="' + ("1" if f.get("una") else "0") + '"/>' + dis + ext + "</worksheet>"
        if R: F[f"xl/worksheets/_rels/sheet{i}.xml.rels"] = rel(R)
        if f.get("stampa"): nomi_def += f'<definedName name="_xlnm.Print_Area" localSheetId="{i - 1}">{e(chr(39) + nomi[i - 1] + chr(39))}!{re.sub(r"([A-Z]+)([0-9]+)", r"$\1$\2", f["stampa"])}</definedName>'
        if m and int(m[2]) > 1: nomi_def += f'<definedName name="_xlnm.Print_Titles" localSheetId="{i - 1}">{e(chr(39) + nomi[i - 1] + chr(39))}!${int(m[2]) - 1}:${int(m[2]) - 1}</definedName>'      # la riga dei titoli su ogni pagina stampata
        if f.get("filtro"): nomi_def += f'<definedName name="_xlnm._FilterDatabase" localSheetId="{i - 1}" hidden="1">{e(chr(39) + nomi[i - 1] + chr(39))}!{re.sub(r"([A-Z]+)([0-9]+)", r"$\1$\2", f["filtro"])}</definedName>'
    n = len(fogli); ct = "application/vnd.openxmlformats-officedocument.spreadsheetml."
    F["[Content_Types].xml"] = T + f'<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"><Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Override PartName="/xl/workbook.xml" ContentType="{ct}sheet.main+xml"/><Override PartName="/xl/styles.xml" ContentType="{ct}styles+xml"/><Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>' + "".join(f'<Override PartName="/xl/worksheets/sheet{i + 1}.xml" ContentType="{ct}worksheet+xml"/>' for i in range(n)) + tipi + "</Types>"
    F["_rels/.rels"] = rel([(REL + "/officeDocument", "xl/workbook.xml", ""), ("http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties", "docProps/core.xml", "")])
    F["docProps/core.xml"] = T + f'<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{e(titolo)}</dc:title><dc:creator>Astro</dc:creator></cp:coreProperties>'
    F["xl/workbook.xml"] = T + f'<workbook xmlns="{X}" xmlns:r="{REL}"><sheets>' + "".join(f'<sheet name={quoteattr(e(x)) if "&" not in x else quoteattr(x)} sheetId="{i}" r:id="rId{i}"/>' for i, x in enumerate(nomi, 1)) + "</sheets>" + (f"<definedNames>{nomi_def}</definedNames>" if nomi_def else "") + '<calcPr calcId="191029" fullCalcOnLoad="1"/></workbook>'
    F["xl/_rels/workbook.xml.rels"] = rel([(REL + "/worksheet", f"worksheets/sheet{i + 1}.xml", "") for i in range(n)] + [(REL + "/styles", "styles.xml", "")]); F["xl/styles.xml"] = _stili()
    with zipfile.ZipFile(dove + ".n", "w", zipfile.ZIP_DEFLATED) as z:
        for k in ["[Content_Types].xml"] + [k for k in F if k != "[Content_Types].xml"]: z.writestr(k, F[k])
    os.replace(dove + ".n", dove); return dove
