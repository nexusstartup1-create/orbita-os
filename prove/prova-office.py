"""File di Office con le cose difficili: aperti e salvati dal motore di Scrivi, Fogli e Presenta, cosa resta e cosa no.
   docker run --rm -v "$PWD":/w:ro orbita-ufficio-magro python3 -B /w/prove/prova-office.py [scrivi|fogli|presenta]"""
import os, re, subprocess, sys, tempfile, zipfile, io
T = tempfile.mkdtemp(); male = []; note = []
def ok(c, x, e=""): print(("  ok    " if c else "  PERSO ") + x + (f"   {e}" if e and not c else "")); c or male.append(x)
def dentro(p, rx=None): z = zipfile.ZipFile(p); n = z.namelist(); return n if rx is None else "\n".join(z.read(x).decode("utf-8", "replace") for x in n if re.search(rx, x))
def gira(p, fmt):
    os.makedirs(T + "/o", exist_ok=True); est = p.rsplit(".", 1)[1]
    subprocess.run(["soffice", "--headless", f"-env:UserInstallation=file://{T}/p", "--convert-to", f"{est}:{fmt}", "--outdir", T + "/o", p], capture_output=True, timeout=100); return T + "/o/" + os.path.basename(p)
def rimpiazza(p, f):
    z = zipfile.ZipFile(p); d = {n: z.read(n) for n in z.namelist()}; z.close(); f(d)
    with zipfile.ZipFile(p, "w", zipfile.ZIP_DEFLATED) as z: [z.writestr(n, b) for n, b in d.items()]
def png():
    from PIL import Image; f = io.BytesIO(); Image.new("RGB", (300, 180), (30, 120, 240)).save(f, "PNG"); f.seek(0); return f

def scrivi():
    import docx; from docx.shared import Pt; from docx.oxml import parse_xml; W = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    d = docx.Document(); d.add_heading("Titolo", 1); p = d.add_paragraph("Testo con "); r = p.add_run("grassetto"); r.bold = True; r.font.name = "Calibri"; r.font.size = Pt(13);
    r._r.addprevious(parse_xml(f'<w:commentRangeStart {W} w:id="0"/>')); r._r.addnext(parse_xml(f'<w:r {W}><w:commentReference w:id="0"/></w:r>')); r._r.addnext(parse_xml(f'<w:commentRangeEnd {W} w:id="0"/>'))
    p._p.append(parse_xml(f'<w:ins {W} w:id="90" w:author="Anna" w:date="2026-01-01T00:00:00Z"><w:r><w:t>aggiunto</w:t></w:r></w:ins>')); p._p.append(parse_xml(f'<w:del {W} w:id="91" w:author="Anna" w:date="2026-01-01T00:00:00Z"><w:r><w:delText>tolto</w:delText></w:r></w:del>'))
    d.add_paragraph("Punto uno", style="List Number"); d.add_paragraph("Punto due", style="List Number"); t = d.add_table(3, 3, style="Light Grid Accent 1"); t.cell(0, 0).merge(t.cell(0, 2)).text = "Unita"; d.add_picture(png())
    q = d.add_paragraph()._p; q.append(parse_xml(f'<w:r {W}><w:fldChar w:fldCharType="begin"/></w:r>')); q.append(parse_xml(f'<w:r {W}><w:instrText xml:space="preserve"> TOC \\o "1-3" \\h </w:instrText></w:r>')); q.append(parse_xml(f'<w:r {W}><w:fldChar w:fldCharType="separate"/></w:r>')); q.append(parse_xml(f'<w:r {W}><w:t>Indice</w:t></w:r>')); q.append(parse_xml(f'<w:r {W}><w:fldChar w:fldCharType="end"/></w:r>'))
    d.element.body.insert(-1, parse_xml(f'<w:sdt {W}><w:sdtPr><w:alias w:val="Scelta"/><w:id w:val="77"/><w:dropDownList><w:listItem w:displayText="Sì" w:value="1"/><w:listItem w:displayText="No" w:value="2"/></w:dropDownList></w:sdtPr><w:sdtContent><w:p><w:r><w:t>Sì</w:t></w:r></w:p></w:sdtContent></w:sdt>'))
    d.element.body.insert(-1, parse_xml('<w:p xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main" xmlns:m="http://schemas.openxmlformats.org/officeDocument/2006/math"><m:oMath><m:f><m:num><m:r><m:t>a</m:t></m:r></m:num><m:den><m:r><m:t>b</m:t></m:r></m:den></m:f></m:oMath></w:p>'))
    s = d.sections[0]; s.header.paragraphs[0].text = "Intestazione"; s.footer.paragraphs[0].text = "Piede"; s = d.add_section(); s.orientation = 1; s.page_width, s.page_height = s.page_height, s.page_width
    f = T + "/a.docx"; d.save(f)
    def commenti(z):
        z["word/comments.xml"] = f'<w:comments {W}><w:comment w:id="0" w:author="Anna" w:initials="A"><w:p><w:r><w:t>Un commento</w:t></w:r></w:p></w:comment></w:comments>'.encode()
        z["[Content_Types].xml"] = z["[Content_Types].xml"].replace(b"</Types>", b'<Override PartName="/word/comments.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.comments+xml"/></Types>')
        z["word/_rels/document.xml.rels"] = z["word/_rels/document.xml.rels"].replace(b"</Relationships>", b'<Relationship Id="rId900" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/comments" Target="comments.xml"/></Relationships>')
    rimpiazza(f, commenti); o = gira(f, "MS Word 2007 XML"); x = dentro(o, "word/document.xml"); n = docx.Document(o)
    for c, m in ((re.search(r'<w:ins [^>]*Anna', x) and "<w:del " in x, "revisioni (chi ha aggiunto e tolto)"), ("Un commento" in dentro(o, "word/comments.xml"), "commenti"), ('w:val="Heading1"' in x, "stili dei titoli"), ("Calibri" in x, "carattere scelto"),
                 ("TOC" in x, "indice che si aggiorna"), ("gridSpan" in x, "celle unite"), (len(n.inline_shapes) == 1, "immagini"), ("<w:numPr>" in x or "ListNumber" in x, "elenchi numerati"), ("dropDownList" in x and "Scelta" in x, "campi da compilare"),
                 ("<m:f>" in x, "formule matematiche"), (any("Intestazione" in q.text for q in n.sections[0].header.paragraphs), "intestazioni"), (len(n.sections) == 2 and n.sections[1].orientation == 1, "sezioni con orientamento diverso")): ok(bool(c), m)

def fogli():
    import openpyxl as X; from openpyxl.chart import BarChart, Reference; from openpyxl.formatting.rule import ColorScaleRule, DataBarRule, FormulaRule; from openpyxl.styles import PatternFill, Font; from openpyxl.worksheet.datavalidation import DataValidation; from openpyxl.worksheet.table import Table, TableStyleInfo; from openpyxl.workbook.defined_name import DefinedName
    w = X.Workbook(); s = w.active; s.title = "Vendite"; s.append(["Città", "Pezzi", "Prezzo", "Totale"])
    for i, c in enumerate(("Roma", "Milano", "Torino", "Napoli")): s.append([c, 10 + i, 2.5, f"=B{i + 2}*C{i + 2}"])
    F = {"F1": '=_xlfn.XLOOKUP("Milano",A2:A5,B2:B5)', "F2": '=_xlfn.LET(_xlpm.x,B2,_xlpm.x*2)', "F3": '=SUMIFS(B2:B5,A2:A5,"R*")', "F4": '=_xlfn.TEXTJOIN(", ",TRUE,A2:A5)', "F5": '=INDEX(B2:B5,MATCH("Torino",A2:A5,0))', "F6": '=IFERROR(1/0,"no")', "F7": '=_xlfn.IFS(B2>5,"tanti",TRUE,"pochi")', "F8": "=SUM(PEZZI)"}
    for k, v in F.items(): s[k] = v
    s["C2"].number_format = '#,##0.00 "€"'; s["A7"] = "Nota"; s["A7"].comment = X.comments.Comment("Un appunto", "Anna"); s["A8"].hyperlink = "https://example.org"; s["A8"] = "Sito"
    s.conditional_formatting.add("B2:B5", ColorScaleRule(start_type="min", start_color="FFFFFF", end_type="max", end_color="1F7CF0")); s.conditional_formatting.add("C2:C5", DataBarRule(start_type="min", end_type="max", color="1F7CF0")); s.conditional_formatting.add("D2:D5", FormulaRule(formula=["D2>27"], font=Font(bold=True), fill=PatternFill("solid", bgColor="FFEEAA")))
    v = DataValidation(type="list", formula1='"Sì,No"'); s.add_data_validation(v); v.add("H2"); t = Table(displayName="Tab1", ref="A1:D5"); t.tableStyleInfo = TableStyleInfo(name="TableStyleMedium2", showRowStripes=True); s.add_table(t); s.freeze_panes = "B2"; s.merge_cells("A10:C10"); s["A10"] = "Unite"
    w.defined_names["PEZZI"] = DefinedName("PEZZI", attr_text="Vendite!$B$2:$B$5"); g = BarChart(); g.title = "Pezzi"; g.add_data(Reference(s, min_col=2, min_row=1, max_row=5), titles_from_data=True); s.add_chart(g, "J2"); z = w.create_sheet("Nascosto"); z.sheet_state = "hidden"; s.protection.sheet = False; s.print_area = "A1:D5"; s.column_dimensions["A"].width = 22
    f = T + "/b.xlsx"; w.save(f); o = gira(f, "Calc MS Excel 2007 XML"); a = X.load_workbook(o); s = a["Vendite"]; q = X.load_workbook(o, data_only=True)["Vendite"]
    att = {"F1": 11, "F2": 20, "F3": 10, "F4": "Roma, Milano, Torino, Napoli", "F5": 12, "F6": "no", "F7": "tanti", "F8": 46, "D2": 25}
    for k, v in att.items(): ok(q[k].value == v and str(s[k].value).startswith("="), "formula " + str(F.get(k, "=B2*C2"))[:34], (q[k].value, s[k].value))
    x = dentro(o, "worksheets/sheet1.xml")
    for c, m in (("colorScale" in x, "scala di colori"), ("dataBar" in x, "barre nelle celle"), ('type="expression"' in x, "regola con formula"), (s.data_validations.dataValidation and s.data_validations.dataValidation[0].type == "list", "elenco a discesa"), ("Tab1" in dentro(o, "xl/tables/"), "tabella con nome"), ("TableStyleMedium2" in dentro(o, "xl/tables/"), "stile della tabella"),
                 (s.freeze_panes == "B2", "riquadri bloccati"), ("PEZZI" in a.defined_names, "nomi delle zone"), (len(s._charts) == 1, "grafico"), (a["Nascosto"].sheet_state == "hidden", "fogli nascosti"), (s["A7"].comment and "Un appunto" in s["A7"].comment.text, "note"), (s["A8"].hyperlink, "collegamenti"), ("A10:C10" in [str(r) for r in s.merged_cells.ranges], "celle unite"), ("€" in s["C2"].number_format, "formato dei numeri"), (s.print_area, "area di stampa")): ok(bool(c), m)

def presenta():
    import pptx; from pptx.util import Inches as I; from pptx.chart.data import CategoryChartData; from pptx.enum.chart import XL_CHART_TYPE; from lxml import etree
    d = pptx.Presentation(); s = d.slides.add_slide(d.slide_layouts[1]); s.shapes.title.text = "Titolo"; s.placeholders[1].text = "Primo\nSecondo"; s.notes_slide.notes_text_frame.text = "Da dire"; s.shapes.add_picture(png(), I(6), I(1)); s2 = d.slides.add_slide(d.slide_layouts[5]); c = CategoryChartData(); c.categories = ["a", "b"]; c.add_series("S", (1, 2)); s2.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, I(1), I(2), I(5), I(3), c); t = s2.shapes.add_table(2, 2, I(6), I(2), I(3), I(1)).table; t.cell(0, 0).merge(t.cell(0, 1)); t.cell(0, 0).text = "Unita"
    P = 'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'; tr = etree.fromstring(f'<p:transition {P} spd="slow"><p:fade/></p:transition>'); s._element.append(tr); i = s.shapes.title.shape_id
    s._element.append(etree.fromstring(f'<p:timing {P}><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst><p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst><p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/></p:stCondLst><p:childTnLst><p:par><p:cTn id="4" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst><p:par><p:cTn id="5" presetID="1" presetClass="entr" presetSubtype="0" fill="hold" nodeType="clickEffect"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst><p:set><p:cBhvr><p:cTn id="6" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn><p:tgtEl><p:spTgt spid="{i}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst></p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn><p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst><p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq></p:childTnLst></p:cTn></p:par></p:tnLst></p:timing>'))
    s2._element.set("show", "0"); f = T + "/c.pptx"; d.save(f); o = gira(f, "Impress MS PowerPoint 2007 XML"); n = pptx.Presentation(o); a, b = list(n.slides); x = dentro(o, "slides/slide1.xml"); y = dentro(o, "slides/slide2.xml")
    for c, m in ((a.shapes.title is not None and a.shapes.title.text == "Titolo", "titolo nel suo riquadro"), (a.has_notes_slide and "Da dire" in a.notes_slide.notes_text_frame.text, "note di chi parla"), (any(z.shape_type == 13 for z in a.shapes), "immagini"), ("<p:transition" in x, "passaggi tra le diapositive"), ("presetClass=\"entr\"" in x, "animazioni"),
                 (any(z.has_chart for z in b.shapes), "grafico modificabile"), (any(z.has_table for z in b.shapes) and "gridSpan" in y, "tabella con celle unite"), (b._element.get("show") == "0", "diapositive nascoste"), (len(n.slide_layouts) >= 5, "impaginazioni", ), ((n.slide_width, n.slide_height) == (d.slide_width, d.slide_height), "misura delle diapositive")): ok(bool(c), m)

for n in sys.argv[1:] or ["scrivi", "fogli", "presenta"]: print(n); globals()[n]()
print("RISULTATO office", "tutto bene" if not male else "perso: " + ", ".join(male))
