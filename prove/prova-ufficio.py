"""Prove di Scrivi, Fogli e Presenta con la finestra vera e il motore vero.
   dentro un contenitore con LibreOffice, PySide6, python3-docx, python3-openpyxl, python-pptx, msoffcrypto e uno schermo (Xvfb):
   python3 prove/prova-ufficio.py CASO [CARTELLA_FOTO]     casi: word excel powerpoint proiezione password modelli mouse oggetti chiusura grande insieme veloce-scrivi veloce-fogli aspetto-scrivi aspetto-fogli aspetto-presenta grafica-presenta grafica-scrivi grafica-fogli"""
import io, json, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
caso = sys.argv[1]; FOTO = sys.argv[2] if len(sys.argv) > 2 else "/tmp"
b = __import__("banco-ufficio"); K = b.Qt.Key; C = b.Qt.KeyboardModifier.ControlModifier; MA = b.Qt.KeyboardModifier.ShiftModifier
P = b.QQmlProperty; T = "/tmp/prova"; os.makedirs(T, exist_ok=True); male = []


def ok(c, x, e=""): print(("ok    " if c else "MALE  ") + x + ("" if c else f"   → {e}")); c or male.append(x)
def apri(n, f="", nuovo=False):
    B = b.Banco(n); P.write(B.w, "inizio", False); B.pw = []; B.esiti = []; B.u.chiedePassword.connect(B.pw.append); B.u.aperto.connect(B.esiti.append); B.u.apri(f, nuovo or not f); return B
def salvato(B, t=12): B.calma(); return B.aspetta(lambda: B.u._salv == "fatto" and not B.u._tsal.isActive(), t)
def fine(B):
    ok(not B.err, "nessun errore nell'interfaccia", B.err[:3]); print("RISULTATO", caso, "MALE: " + ", ".join(male) if male else "tutto bene"); sys.stdout.flush(); os._exit(bool(male))
def immagine(col=(30, 120, 240), d=(300, 180)):
    from PIL import Image; f = io.BytesIO(); Image.new("RGB", d, col).save(f, "PNG"); f.seek(0); return f


if caso == "insieme":
    # tutte aperte nello stesso momento, la prima volta e la seconda: nessuna cade e nessuna scrive sul file di un'altra
    import subprocess
    # ognuna sul suo schermo: senza gestore delle finestre, su uno solo si ruberebbero la tastiera
    for i in range(4): subprocess.Popen(["Xvfb", f":{20 + i}", "-screen", "0", "1600x1000x24"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(1.5)
    for giro in (1, 2):
        pr = [(x, subprocess.Popen([sys.executable, __file__, x, "/tmp"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, env={**os.environ, "DISPLAY": f":{20 + i}"})) for i, x in enumerate(("veloce-scrivi", "veloce-scrivi", "veloce-fogli", "modelli"))]
        for x, q in pr: o = q.communicate(timeout=75)[0]; ok(q.returncode == 0, f"giro {giro}: {x}", o[-500:])
    d = os.path.expanduser("~/Documenti"); n = [x for x in os.listdir(d) if x.endswith(".docx")]; ok(len([x for x in n if x.startswith("Documento")]) == 4, "ognuna il suo file", n)
    print("RISULTATO", caso, "MALE: " + ", ".join(male) if male else "tutto bene"); sys.exit(bool(male))
if caso.startswith("veloce"):
    # battuti senza una pausa: Invio, frecce, Tab e lettere devono restare in ordine
    nome = caso[7:]; B = apri(nome); u = B.u
    if not u._pronto: u.apri("", True)
    ok(B.pronto(), "si apre"); B.pausa(1); n = 12
    if nome == "scrivi":
        for i in range(n): B.scrivi(f"Riga {i} fine\nxy"); B.tasto(K.Key_Backspace); B.tasto(K.Key_Backspace); B.scrivi("ab"); B.tasto(K.Key_Left); B.scrivi("-"); B.tasto(K.Key_Home); B.scrivi("("); B.tasto(K.Key_End); B.scrivi(")"); B.tasto(K.Key_Home, C); B.scrivi("^"); B.tasto(K.Key_End, C); B.scrivi("\n")
        ok(salvato(B), "salvato"); import docx; r = [q.text for q in docx.Document(u._perc).paragraphs]; att = ("^" * n + "\n".join(f"Riga {i} fine\n(a-b)" for i in range(n)) + "\n").split("\n")
    else:
        for i in range(n): B.scrivi(f"{i}1"); B.tasto(K.Key_Tab); B.scrivi(f"{i}2"); B.tasto(K.Key_Right); B.scrivi(f"{i}3"); B.tasto(K.Key_Left); B.tasto(K.Key_Left); B.scrivi(f"9{i}"); B.tasto(K.Key_Down)
        ok(salvato(B), "salvato"); import openpyxl; r = [[c.value for c in x] for x in openpyxl.load_workbook(u._perc).active.iter_rows()]; att = [[int(f"9{i}"), int(f"{i}2"), int(f"{i}3")] for i in range(n)]
    ok(r == att, "ogni lettera al suo posto", r); fine(B)
if caso == "word":
    import docx; from docx.shared import Cm
    d = docx.Document(); d.sections[0].header.paragraphs[0].text = "Intestazione aziendale"; d.sections[0].footer.paragraphs[0].text = "Piè di pagina"
    d.add_heading("Contratto di prova", 0); d.add_heading("Premesse", 1); p = d.add_paragraph("Testo con "); p.add_run("grassetto").bold = True; p.add_run(" e "); p.add_run("corsivo").italic = True
    for x in ("Primo punto", "Secondo punto"): d.add_paragraph(x, style="List Bullet")
    for x in ("Passo uno", "Passo due"): d.add_paragraph(x, style="List Number")
    t = d.add_table(3, 3, style="Light Grid Accent 1"); [setattr(t.cell(r, c), "text", f"r{r}c{c}") for r in range(3) for c in range(3)]; t.cell(2, 0).merge(t.cell(2, 1))
    d.add_picture(immagine(), Cm(6)); d.add_page_break(); d.add_heading("Clausole", 1); [d.add_paragraph(f"Clausola {i}: le parti accettano quanto scritto qui, perché è così.") for i in range(40)]
    f = T + "/Contratto.docx"; d.save(f); B = apri("scrivi", f); ok(B.pronto(), "si apre", B.esiti); B.pausa(1.2); u = B.u
    ok(u._tit == "Contratto", "titolo", u._tit); ok(len(u._pag) >= 2, "pagine", len(u._pag)); ok([x["testo"] for x in B.lista("titoli")] == ["Contratto di prova", "Premesse", "Clausole"], "struttura", B.lista("titoli"))
    ok(B.lista("parole")[0] > 400, "parole contate"); B.foto(FOTO + "/word.png")
    prima = os.path.getmtime(f); ok(u._salv != "scrivo" and not u._tsal.isActive(), "aprire non vuol dire modificare", u._salv)
    B.tasto(K.Key_End, C); B.scrivi(" Aggiunta finale."); B.tasto(K.Key_B, C); B.scrivi(" Forte"); ok(salvato(B), "si salva da solo", u._salv)
    e = docx.Document(f); tx = [p.text for p in e.paragraphs]
    ok(tx[-1].endswith("Aggiunta finale. Forte"), "il testo nuovo c'è", tx[-1]); ok(any(r.bold and "Forte" in r.text for r in e.paragraphs[-1].runs), "grassetto con Ctrl+B")
    ok(e.sections[0].header.paragraphs[0].text == "Intestazione aziendale" and e.sections[0].footer.paragraphs[0].text == "Piè di pagina", "intestazione e piè di pagina restano")
    ok(e.tables[0].cell(1, 1).text == "r1c1" and len(e.tables) == 1, "tabella intatta"); ok(len(e.inline_shapes) == 1, "immagine intatta", len(e.inline_shapes))
    ok([p.style.name for p in e.paragraphs if p.style.name.startswith(("Head", "Title"))] == ["Title", "Heading 1", "Heading 1"], "stili intatti", {p.style.name for p in e.paragraphs}); ok(sum("Clausola" in x for x in tx) == 40, "clausole tutte")
    ok(u.ceraPrima(), "la versione di prima è da parte")
    n = len(tx[-1]); [B.tasto(K.Key_Z, C) for _ in range(3)]; ok(salvato(B) and len(docx.Document(f).paragraphs[-1].text) < n, "annulla")
    u.esporta("pdf"); B.calma(); B.pausa(.3); ok(any(x.endswith(".pdf") for x in os.listdir(T)), "esporta PDF", os.listdir(T))
    pr = []; u.daStampare.connect(pr.append); B.tasto(K.Key_P, C); [B.pausa(.2) for _ in range(40) if not pr]; ok(pr and pr[0] and open(pr[0], "rb").read(5) == b"%PDF-", "Ctrl+P: il documento arriva alla stampa", pr); fine(B)

if caso == "excel":
    import openpyxl; from openpyxl.chart import BarChart, Reference; from openpyxl.formatting.rule import CellIsRule; from openpyxl.styles import PatternFill, Font; from openpyxl.worksheet.datavalidation import DataValidation
    w = openpyxl.Workbook(); a = w.active; a.title = "Vendite"; a.append(["Prodotto", "Pezzi", "Prezzo", "Totale"]); [a.append([f"Articolo {i}", i * 3, 12.5 + i, f"=B{i+1}*C{i+1}"]) for i in range(1, 21)]
    a["D22"] = "=SUM(D2:D21)"; a["A1"].font = Font(bold=True); a.freeze_panes = "A2"; a.conditional_formatting.add("B2:B21", CellIsRule(operator="greaterThan", formula=["30"], fill=PatternFill("solid", bgColor="FFC7CE")))
    v = DataValidation(type="list", formula1='"Sì,No"'); a.add_data_validation(v); v.add("F2"); g = BarChart(); g.add_data(Reference(a, min_col=2, min_row=1, max_row=21), titles_from_data=True); a.add_chart(g, "H2")
    s = w.create_sheet("Riepilogo"); s["A1"] = "Totale"; s["B1"] = "=Vendite!D22"; s.merge_cells("A3:C3"); s["A3"] = "unite"; f = T + "/Conti.xlsx"; w.save(f)
    B = apri("fogli", f); ok(B.pronto(), "si apre", B.esiti); u = B.u; B.pausa(.6); ok([x["nome"] for x in u._parti] == ["Vendite", "Riepilogo"], "fogli", u._parti); B.foto(FOTO + "/excel.png")
    u.vaiParte(1); B.calma(); ok(u._parte == 1, "cambia foglio"); u.vaiParte(0); B.calma(); B.tasto(K.Key_Home, C); B.calma(); B.tasto(K.Key_Right); B.calma(); ok(u._ind == "B2", "cella: Ctrl+Inizio va sotto le righe bloccate", u._ind)
    B.scrivi("100\n"); B.calma(); ok(salvato(B), "si salva da solo"); x = openpyxl.load_workbook(f); y = openpyxl.load_workbook(f, data_only=True); q = x["Vendite"]
    ok(q["B2"].value == 100 and q["D2"].value == "=B2*C2", "valore e formula", (q["B2"].value, q["D2"].value)); ok(abs(y["Vendite"]["D2"].value - 1350) < .01 and abs(y["Riepilogo"]["B1"].value - y["Vendite"]["D22"].value) < .01, "conti giusti", y["Vendite"]["D2"].value)
    ok(q.freeze_panes == "A2", "righe bloccate", q.freeze_panes); ok(len(q._charts) == 1, "grafico intatto", len(q._charts)); ok(len(q.conditional_formatting) == 1, "formati condizionali"); ok(len(q.data_validations.dataValidation) == 1, "elenchi a scelta"); ok([str(m) for m in x["Riepilogo"].merged_cells.ranges] == ["A3:C3"], "celle unite")
    B.tasto(K.Key_Z, C); B.pausa(.4); ok(salvato(B) and openpyxl.load_workbook(f)["Vendite"]["B2"].value == 3, "annulla", (openpyxl.load_workbook(f)["Vendite"]["B2"].value, u._salv, u._ind, u._form))
    B.pausa(.5); c = T + "/dati.csv"; open(c, "w", encoding="utf-8").write("nome;città;valore\nAda;Forlì;1,5\nBo;Nîmes;2\n"); B.esiti.clear(); u.apri(c); B.aspetta(lambda: u._pronto and u._tit == "dati", 15); B.calma(); B.tasto(K.Key_Home, C); B.calma(); B.tasto(K.Key_Down); B.tasto(K.Key_Right); B.calma(); ok(u._form == "Forlì", "CSV: accenti e colonne", (u._ind, u._form, B.esiti)); B.foto(FOTO + "/csv.png")
    B.scrivi("Pavia\n"); ok(salvato(B), "CSV: si salva"); t = open(c, encoding="utf-8").read(); ok("Pavia" in t and "Nîmes" in t, "CSV: resta CSV leggibile", t); print(repr(t)); fine(B)

if caso == "powerpoint":
    import pptx; from pptx.util import Inches; from pptx.chart.data import CategoryChartData; from pptx.enum.chart import XL_CHART_TYPE
    r = pptx.Presentation(); r.slide_width, r.slide_height = Inches(13.333), Inches(7.5); l = r.slides.add_slide(r.slide_layouts[0]); l.shapes.title.text = "Lancio"; l.placeholders[1].text = "Sottotitolo"; l.notes_slide.notes_text_frame.text = "Saluta tutti\nPoi parti"
    l = r.slides.add_slide(r.slide_layouts[1]); l.shapes.title.text = "Elenco"; l.placeholders[1].text = "Uno\nDue\nTre"; l.shapes.add_picture(immagine((250, 130, 40)), Inches(8), Inches(3)); l = r.slides.add_slide(r.slide_layouts[5]); l.shapes.title.text = "Dati"
    cd = CategoryChartData(); cd.categories = ["A", "B"]; cd.add_series("S", (3, 5)); l.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(1), Inches(2), Inches(6), Inches(4), cd); f = T + "/Lancio.pptx"; r.save(f)
    B = apri("presenta", f); ok(B.pronto(), "si apre", B.esiti); u = B.u; B.pausa(1); ok(len(u._parti) == 3, "diapositive", len(u._parti)); B.foto(FOTO + "/powerpoint.png"); u.uno("InsertPage"); ok(salvato(B), "si salva da solo"); u.spostaParte(u._parte, 0); ok(salvato(B), "si salva dopo lo spostamento"); B.pausa(.6)
    ok(salvato(B), "salvato"); x = pptx.Presentation(f); tt = [(s.shapes.title.text if s.shapes.title is not None else "") for s in x.slides]; ok(len(tt) == 4 and [t for t in tt if t] == ["Lancio", "Elenco", "Dati"], "ordine e titoli", tt)
    q = {s.shapes.title.text: s for s in x.slides if s.shapes.title is not None}; ok(q["Lancio"].has_notes_slide and "Poi parti" in q["Lancio"].notes_slide.notes_text_frame.text, "appunti intatti"); ok(any(s.shape_type == 13 for s in q["Elenco"].shapes), "immagine intatta"); ok(any(s.has_chart for s in q["Dati"].shapes), "grafico intatto")
    fo = []; u.fotogramma.connect(lambda n, s: fo.append(s)); u.proietta(1, 1280, 720); B.calma(); ok(fo, "proiezione")
    m = u.modelli()[0]["file"]; u.apri(m, True); B.aspetta(lambda: u._pronto, 15); B.calma(); u.macro("Forma", ["ellipse", 0xFF8A2A]); ok(salvato(B), "modello salvato"); col = {str(s.fill.fore_color.rgb) if s.fill.fore_color.type == 1 else "TEMA" for q in pptx.Presentation(u._perc).slides for s in q.shapes if s.shape_type in (1, 5) and s.fill.type == 1}; ok(col == {"1F7CF0", "FF8A2A", "1B3C94"}, "i colori delle forme restano i loro in PowerPoint", col); fine(B)

if caso == "proiezione":
    # la presentazione di Astro, a tutto schermo: ogni pezzo entra al suo momento, si va avanti e indietro
    B = apri("presenta", sys.argv[3]); ok(B.pronto(), "si apre", B.esiti); u = B.u; pr = B.w.findChild(b.QObject, "proiezione"); g = lambda o, n: P.read(o, n)
    def quadro(): return g(pr, "suo")
    def scatto(n): pr.grabWindow().save(f"{FOTO}/pro-{n}.png")
    b.QMetaObject.invokeMethod(pr, "parti", b.Q_ARG("QVariant", 0)); ok(B.aspetta(lambda: g(quadro(), "via"), 15), "parte"); B.pausa(.25); scatto("0a"); B.pausa(1.6); scatto("0b")
    vai = lambda d: b.QMetaObject.invokeMethod(pr, "vai", b.Q_ARG("QVariant", d))
    for i in range(1, len(u._parti)):
        vai(1); ok(g(pr, "ora") == i, f"diapositiva {i + 1}", g(pr, "ora")); B.aspetta(lambda: g(quadro(), "via"), 10)
        if i == 3:
            for k in range(6): scatto(f"3{k}"); B.pausa(.12)
        B.pausa(1.9); scatto(f"{i}z")
    vai(-1); B.aspetta(lambda: g(quadro(), "via"), 10); B.pausa(.8); scatto("indietro"); vai(1); vai(1); B.pausa(.3); ok(not g(pr, "visible"), "alla fine si chiude"); fine(B)

if caso == "password":
    import docx, msoffcrypto
    d = docx.Document(); d.add_paragraph("Segreto"); f = T + "/chiaro.docx"; d.save(f); g = T + "/Chiuso.docx"; o = msoffcrypto.OfficeFile(open(f, "rb"))
    with open(g, "wb") as h: o.encrypt("luna7", h)
    B = apri("scrivi", g); ok(B.aspetta(lambda: B.pw, 20), "chiede la password"); B.pausa(.5); B.foto(FOTO + "/password.png"); B.u.password("sbagliata"); ok(B.aspetta(lambda: len(B.pw) > 1, 20), "la richiede se è sbagliata", (B.pw, B.esiti)); B.u.password("luna7"); ok(B.pronto(), "si apre con quella giusta", B.esiti)
    B.tasto(K.Key_End, C); B.scrivi(" aggiunto"); ok(salvato(B), "si salva", B.u._salv); z = msoffcrypto.OfficeFile(open(g, "rb")); c = z.is_encrypted(); ok(c, "resta protetto anche dopo il salvataggio")
    if c: z.load_key(password="luna7"); m = io.BytesIO(); z.decrypt(m); ok(docx.Document(m).paragraphs[0].text == "Segreto aggiunto", "contenuto")
    r = T + "/rotto.docx"; open(r, "wb").write(b"PK\x03\x04 non sono un documento"); B.esiti.clear(); B.u.apri(r); ok(B.aspetta(lambda: B.esiti, 15) and B.esiti[-1], "un file rotto lo dice", B.esiti); B.pausa(.4); B.foto(FOTO + "/rotto.png"); ok(open(r, "rb").read().startswith(b"PK\x03\x04 non"), "e non lo tocca"); fine(B)

if caso == "modelli":
    B = b.Banco("scrivi"); B.pausa(1.5); B.foto(FOTO + "/inizio.png"); m = B.u.modelli(); ok(len(m) >= 4, "modelli", m[:1]); print(m[0])
    for i, x in enumerate(m):
        P.write(B.w, "inizio", False); h = x["file"] if "file" in x else x["percorso"]; h = h if h.startswith("/") else os.path.join(b.APP, "ufficio/modelli/it", h); q = open(h, "rb").read(); B.u.apri(h, True); B.aspetta(lambda: not B.u._apre and B.u._pronto, 15); B.calma(); B.pausa(.4)
        ok(B.u._perc == "" , x["nome"] + ": è un documento nuovo", B.u._perc); B.w.requestActivate(); B.pausa(.2); B.scrivi("Prova "); ok(salvato(B) and B.u._perc.endswith(".docx"), "si salva come Word", (B.u._salv, B.u._perc)); ok(open(h, "rb").read() == q, "il modello resta com'era"); B.foto(FOTO + f"/modello-{i}.png")
    ok(len(B.u.recenti()) >= 4, "recenti"); P.write(B.w, "inizio", True); B.pausa(1); B.foto(FOTO + "/inizio2.png"); fine(B)

if caso == "mouse":
    B = apri("scrivi"); B.pronto(); u = B.u; tw = lambda x, y: B.punto(x, y); B.scrivi("Alfa beta gamma delta\nSeconda riga di testo"); B.calma(); y = u._cur[1] + u._cur[3] // 2; x0 = u._pag[0][0] + 1134
    b.QTest.mouseDClick(B.w, b.Qt.MouseButton.LeftButton, b.Qt.KeyboardModifier.NoModifier, b.QPoint(*tw(u._cur[0] - 200, y))); B.calma(); ok(u._sel, "doppio clic sceglie la parola", u._sel); B.scrivi("TESTO"); B.calma()
    a = tw(x0 + 60, y - 400); B.trascina(tw(u._cur[0], y), (a[0], a[1])); B.calma(); ok(len(u._sel) >= 1, "trascinando si sceglie", u._sel); B.tasto(K.Key_B, C); B.calma(); ok(str(u._stato.get("Bold")) == "true", "grassetto sulla scelta", u._stato.get("Bold")); B.foto(FOTO + "/mouse.png"); ok(salvato(B), "salvato"); import docx; ok("TESTO" in docx.Document(u._perc).paragraphs[1].text, "la parola è cambiata", [p.text for p in docx.Document(u._perc).paragraphs]); fine(B)

if caso == "oggetti":
    from PySide6.QtGui import QImage
    B = apri("presenta"); B.pronto(); u = B.u; u.macro("Forma", ["ellipse", 0x1F7CF0]); B.calma(); ok(u._ogg, "la forma è scelta", u._ogg); r = list(u._ogg.values()) if u._ogg else []; print(u._ogg); B.foto(FOTO + "/oggetto.png"); o = dict(u._ogg)
    c = B.punto(o["x"] + o["w"] // 2, o["y"] + o["h"] // 2); B.trascina(c, (c[0] + 90, c[1] + 40)); B.calma(); ok(u._ogg and u._ogg["x"] > o["x"] + 300, "si sposta trascinando", (o, u._ogg)); o = dict(u._ogg)
    c = B.punto(o["x"] + o["w"], o["y"] + o["h"]); B.trascina(c, (c[0] + 60, c[1] + 60)); B.calma(); ok(u._ogg and u._ogg["w"] > o["w"] + 200, "si allarga dalla maniglia", (o, u._ogg)); B.foto(FOTO + "/oggetto2.png")
    B.tasto(K.Key_Delete); B.calma(); ok(not u._ogg, "Canc la toglie", u._ogg); B.tasto(K.Key_Z, C); B.calma(); ok(salvato(B), "salvato"); fine(B)

if caso == "chiusura":
    import docx
    B = apri("scrivi"); B.pronto(); u = B.u; B.scrivi("Prima versione"); ok(salvato(B), "salvato"); f = u._perc; d = docx.Document(f); d.add_paragraph("cambiato da un altro programma"); time.sleep(1.1); d.save(f); di = []; u.dici.connect(di.append); B.scrivi(" e poi"); salvato(B); print("file:", os.listdir(os.path.dirname(f)), di); ok(any("altro programma" in p.text for p in docx.Document(f).paragraphs) or len(os.listdir(os.path.dirname(f))) > 1, "non cancella quello che ha scritto un altro", os.listdir(os.path.dirname(f)))
    n = "Città & co"; u.rinomina(n); B.calma(); ok(os.path.basename(u._perc) == n + ".docx" and os.path.exists(u._perc), "rinomina", u._perc); salvato(B); B.tasto(K.Key_End, C); B.scrivi(" ultima"); g = u._perc; u.chiudi(); ok("ultima" in "".join(p.text for p in docx.Document(g).paragraphs), "chiudere un istante dopo aver scritto salva tutto", [p.text for p in docx.Document(g).paragraphs]); ok(not [x for x in os.listdir(os.path.dirname(g)) if x.startswith(".")], "niente file nascosti lasciati in giro", os.listdir(os.path.dirname(g))); fine(B)

if caso.startswith("grafica"):                                       # grafica-presenta, grafica-scrivi, grafica-fogli: gli strumenti di disegno, dal pannello al file salvato
    n = caso.split("-")[1]; f = f"{T}/foto.jpg"; open(f, "wb").write(immagine((40, 90, 160), (900, 500)).read())
    B = apri(n); B.pronto(); u = B.u; pan = P.read(B.w, "tuttoPannello"); P.write(pan, "scheda", 2); g = P.read(pan, "grafica"); B.pausa(.6); B.foto(FOTO + f"/{n}-1.png")
    fai = lambda nome, *a: (b.QMetaObject.invokeMethod(g, nome, *[b.Q_ARG("QVariant", x) for x in a]), B.calma(), B.pausa(.35))
    if n == "presenta":
        import zipfile
        for k in ("copertina", "foto", "tre", "citazione"): fai("pagina", k)
        ok(len(u._parti) == 4, "la prima vuota viene usata, poi se ne aggiungono", len(u._parti)); B.foto(FOTO + "/presenta-2.png")
        P.write(g, "chi", "tutto"); fai("anima", "sale"); fai("m", "Cambio", ["dissolvi", "0.8", "tutte"])
        u.macro("Forma", ["ellipse", 0x1F7CF0]); B.calma(); ok(u._ogg.get("w", 0) > 1000, "forma scelta", u._ogg); u.fotoDentro(f); B.calma(); B.pausa(.5); u.ritaglia("hexagon"); B.calma(); u.macro("Vesti", ["ombra", "3"]); u.macro("Vesti", ["gira", "8"]); B.calma(); B.pausa(.6); P.write(pan, "scheda", 0); B.pausa(.4); B.foto(FOTO + "/presenta-3.png")
        P.write(pan, "scheda", 2); u.macro("Forma", ["rectangle", 0xFF8A2A]); B.calma(); u.macro("Sfuma", [0x1F7CF0, 0x0C1F52, 45]); B.calma(); P.write(g, "chi", "scelto"); P.write(g, "quando", "clic"); fai("anima", "cresce")
        P.write(g, "stile", "rivista"); fai("vestiTutto"); B.pausa(1); B.foto(FOTO + "/presenta-4.png"); ok(salvato(B), "salvato", u._salv)
        z = zipfile.ZipFile(u._perc); x = [z.read(f"ppt/slides/slide{i}.xml").decode() for i in range(1, 5)]; w = next(i for i in x if "hexagon" in i)
        ok("blipFill" in w and "outerShdw" in w and 'rot="' in w, "foto nell'esagono, con ombra e girata"); ok("gradFill" in w, "sfumatura"); ok(w.count('presetClass="entr"') >= 4 and 'nodeType="clickEffect"' in w, "animazioni: da sole e al clic", w.count('presetClass="entr"'))
        ok(all("<p:transition" in i for i in x), "passaggi"); ok("A8281C" in "".join(x) and "Noto Serif Display" in "".join(x) and "0C1F52" not in x[0], "lo stile cambia colore per colore"); ok("1E1916" in x[0], "la copertina resta scura"); ok(u.stileDelFile() == "rivista", "riconosce lo stile", u.stileDelFile())
        import shutil; shutil.copy(u._perc, FOTO + "/grafica.pptx")
    elif n == "scrivi":
        import docx, shutil
        B.scrivi("Una riga di testo che comincia il documento e va avanti ancora un poco, così il capolettera ha qualcosa intorno a cui stare: due, tre, quattro righe bastano per vedere se tutto torna al suo posto, e se il testo gira bene intorno alla lettera grande."); B.calma(); fai("blocco", "capolettera"); B.foto(FOTO + "/scrivi-2.png")
        for k in ("citazione", "numero", "riquadro", "capitolo", "copertina"): fai("blocco", k)
        fai("vestiTutto"); B.pausa(1); B.foto(FOTO + "/scrivi-3.png"); u.vaiPagina(1) if hasattr(u, "vaiPagina") else None; ok(salvato(B), "salvato"); d = docx.Document(u._perc); t = [p.text for p in d.paragraphs]
        ok("Il titolo del documento" in t[0], "copertina in testa", t[:3]); ok("72%" in t and "01" in t and "In breve" in t, "i blocchi ci sono", t); ok(any(p.style.name == "Heading 1" for p in d.paragraphs), "il capitolo è un titolo vero"); shutil.copy(u._perc, FOTO + "/grafica.docx")
        import glob; f1 = [x for x in B.lista("titoli")]; ok(f1, "e sta nella struttura", f1)
    else:
        import openpyxl, shutil
        for r in ("Mese\tEntrate\tUscite", "Gennaio\t12500\t8200", "Febbraio\t9800\t9100", "Marzo\t15200\t8700", "Aprile\t11100\t11900"):
            for i, c in enumerate(r.split("\t")): B.scrivi(c); B.tasto(K.Key_Tab)
            B.tasto(K.Key_Down); [B.tasto(K.Key_Left) for _ in range(3)]
        cel = lambda c: (u.uno("GoToCell", {"ToPoint": ["string", c]}), B.calma())
        cel("A1:C1"); fai("cella", "testa"); cel("B3"); fai("segnale", "barre"); cel("C3"); fai("segnale", "alti"); cel("B3"); fai("totali"); B.foto(FOTO + "/fogli-2.png"); cel("B3"); fai("quadro"); B.pausa(1); B.foto(FOTO + "/fogli-3.png"); ok(salvato(B), "salvato")
        d = openpyxl.load_workbook(u._perc); v = openpyxl.load_workbook(u._perc, data_only=True); ok(d.sheetnames[0] == "Quadro" and len(d.sheetnames) == 2, "foglio nuovo davanti", d.sheetnames); s = d[d.sheetnames[1]]; q = v["Quadro"]
        ok(s["B6"].value == "=SUM(B2:B5)" and v[d.sheetnames[1]]["B6"].value == 48600, "totale", s["B6"].value); ok(q["A4"].value == 4 and q["C4"].value == 48600 and q["E4"].value == 15200 and "Marzo" in str(q["E3"].value), "numeri chiave", [q[c].value for c in ("A4", "C4", "E3", "E4", "G3")]); ok(len(d["Quadro"]._charts) == 1, "grafico"); ok(len(s.conditional_formatting) == 2, "barrette e i più alti", s.conditional_formatting)
        shutil.copy(u._perc, FOTO + "/grafica.xlsx")
    fine(B)

if caso.startswith("aspetto"):                                       # aspetto-fogli, aspetto-presenta… : pagina iniziale, documento vuoto, scuro, finestra piccola
    n = caso.split("-")[1]; B = b.Banco(n); B.pausa(1.2); B.foto(FOTO + f"/{n}-inizio.png"); P.write(B.w, "inizio", False); B.u.apri("", True); B.pronto(); B.foto(FOTO + f"/{n}-vuoto.png")
    B.w.resize(820, 560); B.pausa(1); B.foto(FOTO + f"/{n}-piccola.png"); B.w.resize(1320, 860); B.pausa(.6); m = B.u.modelli()[0]["file"]; B.u.apri(m, True); B.aspetta(lambda: B.u._pronto, 15); B.calma(); B.pausa(1); B.foto(FOTO + f"/{n}-modello.png"); fine(B)

if caso == "grande":
    import docx, openpyxl
    d = docx.Document(); [d.add_heading(f"Capitolo {i // 40}", 1) if i % 40 == 0 else d.add_paragraph("Una riga di testo abbastanza lunga da andare a capo almeno una volta nella pagina, come succede nei libri veri. " * 3) for i in range(2400)]; f = T + "/Libro.docx"; d.save(f)
    t = time.time(); B = apri("scrivi", f); B.aspetta(lambda: B.u._pronto, 40); a = time.time() - t; ok(a < 8, "si apre in fretta", a); B.calma(); u = B.u; B.pausa(1.5); print("apertura", round(a, 2), "pagine", len(u._pag), "capitoli", len(B.lista("titoli")))
    t = time.time(); B.scrivi("x" * 40); B.calma(); e = time.time() - t; ok(e < 3, "scrivere resta svelto", e); B.tasto(K.Key_End, C); t = time.time(); B.calma(); print("fine", round(time.time() - t, 2)); B.pausa(1); t = time.time(); u.struttura(); B.calma(); print("struttura", round(time.time() - t - .5, 2)); ok(salvato(B, 40), "si salva"); print("salvataggio", round(u._durata, 2)); B.foto(FOTO + "/grande.png"); fine(B)
print("caso sconosciuto"); sys.exit(2)
