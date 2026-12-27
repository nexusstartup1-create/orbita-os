"""I modelli di Scrivi, Fogli e Presenta: li costruisce il motore stesso.  Gira in un contenitore con LibreOffice e i caratteri di Orbita.
   python3 strumenti/modelli.py USCITA   → USCITA/<lingua>/{elenco.json, *.odt|ods|odp, *.jpg}"""
import ctypes as C, datetime, importlib.util, json, os, shutil, subprocess, sys, tempfile, threading
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); APP = os.path.join(R, "config/includes.chroot/usr/lib/orbita/app")
BLU, NOTTE, CIELO, ARANCIO, VERDE, INCH, GRIGIO, VELO, LINEA, BIANCO = 0x1F7CF0, 0x12348C, 0x7AB8FF, 0xFF8A2A, 0x14995A, 0x131A26, 0x4B5668, 0xEDF4FD, 0xDFE8F3, 0xFFFFFF
D, M = "Space Grotesk", "Manrope"


def scrivi(L):
    t = lambda i, e: i if L == "it" else e
    asp = lambda c=BLU, corpo=10.5, tit=28: ("macro", "Aspetto", D, M, c, corpo, 130, tit)
    piccolo = [("lungo", "CharColor", GRIGIO)]
    yield ("lettera", t("Lettera", "Letter"), "odt", [asp(NOTTE, 11), ("macro", "Pagina", 21000, 29700, 2500, 2500),
        ("p", "Title", t("Nome Cognome", "Your Name")), ("set", "CharHeight", "n", 22), ("p", "Text body", t("Via della Luna 12, Milano|nome@esempio.it", "12 Moon Street, London|name@example.com")), *piccolo, ("lungo", "ParaBottomMargin", 1400),
        ("p", "Text body", t("Spettabile|Nome dell'azienda|Via, città", "To|Company name|Street, city")), ("lungo", "ParaBottomMargin", 900),
        ("p", "Text body", t("Luogo, data", "Place, date")), *piccolo, ("p", "Heading 2", t("Oggetto: di cosa si tratta", "Subject: what this is about")),
        ("p", "Text body", t("Gentile Nome,", "Dear Name,")), ("p", "Text body", t("scrivi qui il motivo della lettera in una o due frasi, così chi legge capisce subito cosa ti serve.", "say why you are writing in a sentence or two, so the reader knows at once what you need.")),
        ("p", "Text body", t("Aggiungi poi i particolari: date, numeri, quello che è già successo. Un paragrafo per ogni argomento rende tutto più facile da leggere.", "Then add the details: dates, figures, what has happened so far. One paragraph for each topic makes everything easier to read.")),
        ("p", "Text body", t("Resto a disposizione e ti ringrazio per l'attenzione.", "Thank you for your time. I look forward to hearing from you.")), ("lungo", "ParaBottomMargin", 1200), ("p", "Text body", t("Cordiali saluti,", "Kind regards,")), ("lungo", "ParaBottomMargin", 1100), ("p", "Text body", t("Nome Cognome", "Your Name")), ("set", "CharWeight", "n", 150)])
    voce = lambda a, b, c: ("tab", 2, 1, f"{a}|{b}~{c}", "24", "nuda")
    yield ("curriculum", t("Curriculum", "Résumé"), "odt", [asp(BLU, 10, 32), ("macro", "Pagina", 21000, 29700, 1900, 2100),
        ("p", "Title", t("Nome Cognome", "Your Name")), ("p", "Subtitle", t("Il lavoro che fai", "What you do")), ("set", "CharHeight", "n", 15), ("p", "Text body", t("nome@esempio.it   ·   Milano   ·   esempio.it", "name@example.com   ·   London   ·   example.com")), *piccolo, ("lungo", "ParaBottomMargin", 500),
        ("p", "Text body", t("Due o tre righe su di te: cosa sai fare meglio e cosa cerchi adesso.", "Two or three lines about you: what you do best and what you are looking for.")),
        ("p", "Heading 2", t("Esperienza", "Experience")), voce(t("2023 – oggi", "2023 – now"), t("Ruolo, Azienda", "Role, Company"), t("Che cosa hai fatto e che risultato ha portato, meglio se con un numero.", "What you did and what came of it, with a number if you can.")), ("cella", "A1", "CharColor", GRIGIO),
        voce("2020 – 2023", t("Ruolo, Azienda", "Role, Company"), t("Un progetto di cui vai fiero e la tua parte nel farlo.", "A project you are proud of and your part in it.")), ("cella", "A1", "CharColor", GRIGIO),
        ("p", "Heading 2", t("Studi", "Education")), voce("2017 – 2020", t("Titolo di studio", "Degree"), t("Scuola o università, città", "School or university, city")), ("cella", "A1", "CharColor", GRIGIO),
        ("p", "Heading 2", t("Cosa so fare", "Skills")), ("p", "Text body", t("Prima cosa   ·   Seconda cosa   ·   Terza cosa   ·   Quarta cosa", "First skill   ·   Second skill   ·   Third skill   ·   Fourth skill")),
        ("p", "Heading 2", t("Lingue", "Languages")), ("tab", 3, 2, t("Lingua|Parlato|Scritto|Inglese|Buono|Ottimo", "Language|Spoken|Written|Italian|Good|Very good"), "34,33", "bella")])
    yield ("relazione", t("Relazione", "Report"), "odt", [asp(NOTTE, 11, 40), ("macro", "Pagina", 21000, 29700, 2300, 2300),
        ("p", "Text body", t("Relazione", "Report")), ("lungo", "ParaTopMargin", 7200), ("lungo", "CharColor", ARANCIO), ("set", "CharWeight", "n", 150), ("set", "CharHeight", "n", 13), ("p", "Title", t("Il titolo della tua relazione", "The title of your report")),
        ("p", "Subtitle", t("Una frase che dice di cosa parla", "One sentence that says what it covers")), ("set", "CharHeight", "n", 17), ("p", "Text body", t("Nome Cognome|Luogo, data", "Your Name|Place, date")), ("lungo", "ParaTopMargin", 6500), *piccolo,
        ("p", "Heading 1", t("In breve", "Summary")), ("salto",), ("p", "Text body", t("Le conclusioni vanno qui, all'inizio. Chi ha poco tempo leggerà solo questa pagina.", "Put your conclusions here, at the start. Busy readers will only read this page.")),
        ("p", "Heading 1", t("Il punto di partenza", "Background")), ("p", "Text body", t("Racconta la situazione, perché te ne sei occupato e quali domande volevi chiarire.", "Describe the situation, why you looked into it and which questions you wanted to answer.")),
        ("p", "Heading 2", t("Come ho lavorato", "Method")), ("p", "Text body", t("Da dove arrivano i dati e come li hai raccolti.", "Where the data comes from and how you gathered it.")),
        ("tab", 3, 4, t("Voce|Prima|Dopo|Primo dato|120|180|Secondo dato|45|62|Terzo dato|8|15", "Item|Before|After|First figure|120|180|Second figure|45|62|Third figure|8|15"), "50,25", "bella"), ("p", "Heading 1", t("Cosa propongo", "Recommendations")), ("p", "Text body", t("Le azioni da fare, in ordine di importanza, con chi le fa ed entro quando.", "What to do next, in order of importance, with who does it and by when."))])
    yield ("verbale", t("Verbale", "Meeting notes"), "odt", [asp(BLU, 10.5, 28), ("macro", "Pagina", 21000, 29700, 2000, 2200),
        ("p", "Title", t("Verbale della riunione", "Meeting notes")), ("p", "Text body", t("Giorno, ora, luogo", "Day, time, place")), *piccolo, ("p", "Heading 2", t("Chi c'era", "Who was there")), ("p", "Text body", t("Nome, Nome, Nome", "Name, Name, Name")),
        ("p", "Heading 2", t("Di cosa abbiamo parlato", "What we discussed")), ("p", "Text body", t("Il primo argomento e che cosa è venuto fuori.", "The first topic and what came out of it.")), ("p", "Text body", t("Il secondo argomento e che cosa è venuto fuori.", "The second topic and what came out of it.")),
        ("p", "Heading 2", t("Cosa abbiamo deciso", "Decisions")), ("p", "Text body", t("Una decisione per riga, chiara anche per chi non c'era.", "One decision per line, clear even for those who weren't there.")),
        ("p", "Heading 2", t("Chi fa cosa", "Next steps")), ("tab", 3, 4, t("Cosa|Chi|Entro|Prima attività|Nome|Data|Seconda attività|Nome|Data|Terza attività|Nome|Data", "Task|Who|By|First task|Name|Date|Second task|Name|Date|Third task|Name|Date"), "56,24", "bella")])


def fogli(L):
    t = lambda i, e: i if L == "it" else e; euro = '#.##0,00 [$€-410]' if L == "it" else '#,##0.00'; euro0 = '#.##0 [$€-410]' if L == "it" else '#,##0'
    base = [("sfondo", "A1:Z200", BIANCO), ("car", "A1:Z200", M, 11, INCH, 100), ("all", "A1:Z200", 0), ("all", "B1:B200", 1), ("margine", "A1:Z200", 200), ("largo", "A", 700)]
    titolo = lambda x, sotto, fin: [("v", "B2", x), ("car", "B2", D, 24, NOTTE, 150), ("alto", "B2", 1300), ("v", "B3", sotto), ("car", "B3", M, 11, GRIGIO, 100), ("alto", "B3", 700)]
    def testa(r, c=BLU): return [("sfondo", r, c), ("car", r, M, 11, BIANCO, 150), ("alto", r, 850)]
    mesi = t("Gennaio Febbraio Marzo Aprile Maggio Giugno Luglio Agosto Settembre Ottobre Novembre Dicembre", "January February March April May June July August September October November December").split()
    b = [("foglio", t("Bilancio", "Budget")), *base, *titolo(t("Bilancio di casa", "Household budget"), t("Scrivi le tue cifre: totali e grafico si aggiornano da soli.", "Type your own figures: totals and chart update by themselves."), "F"),
         ("largo", "B", 4600), *[("largo", c, 3100) for c in "CDEF"], *[("v", f"{c}9", x) for c, x in zip("BCDE", t("Mese|Entrate|Uscite|Risparmio", "Month|Income|Spending|Savings").split("|"))], *testa("B9:E9"), ("all", "C9:E9", 3)]
    for i, m in enumerate(mesi):
        r = 10 + i; b += [("v", f"B{r}", m), ("n", f"C{r}", 2100 + (150 if i in (5, 11) else 0)), ("n", f"D{r}", [1500, 1420, 1580, 1490, 1610, 1700, 1950, 1880, 1540, 1480, 1520, 1990][i]), ("f", f"E{r}", f"=C{r}-D{r}")]
    b += [("alto", "B10:B21", 720), ("riga", "B10:E21", LINEA), ("all", "C10:E22", 3), ("v", "B22", t("Totale", "Total")), *[("f", f"{c}22", f"=SUM({c}10:{c}21)") for c in "CDE"], ("car", "B22:E22", M, 11, INCH, 150), ("sfondo", "B22:E22", VELO), ("alto", "B22", 850), ("num", "C10:E22", euro0, L)]
    for c, x, f, col in (("B", t("Entrate", "Income"), "=C22", NOTTE), ("C", t("Uscite", "Spending"), "=D22", ARANCIO), ("E", t("Risparmio", "Savings"), "=E22", VERDE)):
        fine = {"B": "B", "C": "D", "E": "E"}[c]
        if c != fine: b += [("unisci", f"{c}5:{fine}5"), ("unisci", f"{c}6:{fine}6")]
        b += [("v", f"{c}5", x), ("f", f"{c}6", f), ("num", f"{c}6", euro0, L), ("car", f"{c}5", M, 10, GRIGIO, 100), ("car", f"{c}6", D, 18, col, 150), ("all", f"{c}5:{c}6", 1)]
    b += [("sfondo", "B5:E6", VELO), ("alto", "B5", 700), ("alto", "B6", 1100), ("scegli", "B9:D21"), ("grafico", "colonne", t("Entrate e uscite", "Income and spending"), 15600, 3900, 13000, 8200), ("vista", "0", "C10")]
    yield ("bilancio", t("Bilancio di casa", "Household budget"), "ods", b)
    f = [("foglio", t("Fattura", "Invoice")), *base, *titolo(t("Fattura", "Invoice"), t("Numero 1   ·   data", "Number 1   ·   date"), "F"), ("largo", "B", 7600), ("largo", "C", 2400), ("largo", "D", 3200), ("largo", "E", 3400),
         ("v", "B5", t("Da", "From")), ("v", "B6", t("Il tuo nome", "Your name")), ("v", "B7", t("Indirizzo e partita IVA", "Address and VAT number")), ("v", "D5", t("A", "To")), ("v", "D6", t("Nome del cliente", "Client name")), ("v", "D7", t("Indirizzo", "Address")),
         ("car", "B5:E5", M, 10, GRIGIO, 100), ("car", "B6:E6", M, 12, INCH, 150), *[("v", f"{c}10", x) for c, x in zip("BCDE", t("Descrizione|Quantità|Prezzo|Totale", "Description|Quantity|Price|Total").split("|"))], *testa("B10:E10", NOTTE), ("all", "C10:E10", 3)]
    for i, (x, q, p) in enumerate(((t("Primo servizio", "First service"), 1, 450), (t("Secondo servizio", "Second service"), 3, 80), (t("Terzo servizio", "Third service"), 2, 120))):
        f += [("v", f"B{11 + i}", x), ("n", f"C{11 + i}", q), ("n", f"D{11 + i}", p)]
    f += [("f", f"E{r}", f'=IF(C{r}="";"";C{r}*D{r})') for r in range(11, 19)] + [("alto", "B11:B18", 780), ("riga", "B11:E18", LINEA), ("num", "D11:E22", euro, L), ("all", "C11:E22", 3)]
    f += [("v", "D20", t("Imponibile", "Subtotal")), ("f", "E20", "=SUM(E11:E18)"), ("v", "D21", t("IVA", "VAT")), ("n", "C21", .22 if L == "it" else .2), ("num", "C21", "0%", L), ("f", "E21", "=E20*C21"), ("v", "D22", t("Da pagare", "Amount due")), ("f", "E22", "=E20+E21"), ("alto", "B20:B22", 780), ("sfondo", "D22:E22", VELO), ("car", "D22:E22", M, 13, NOTTE, 150),
          ("v", "B24", t("Pagamento entro 30 giorni. Grazie!", "Payment due within 30 days. Thank you!")), ("car", "B24", M, 10, GRIGIO, 100), ("vista", "0", "B11")]
    yield ("fattura", t("Fattura", "Invoice"), "ods", f)
    g = t("Lunedì Martedì Mercoledì Giovedì Venerdì Sabato Domenica", "Monday Tuesday Wednesday Thursday Friday Saturday Sunday").split()
    s = [("foglio", t("Settimana", "Week")), *base, *titolo(t("La mia settimana", "My week"), t("Una casella per ogni cosa da fare.", "One box for each thing to do."), "I"), ("largo", "B", 2000), *[("largo", c, 3500) for c in "CDEFGHI"], *[("v", f"{c}5", x) for c, x in zip("CDEFGHI", g)], *testa("C5:G5"), *testa("H5:I5", ARANCIO), ("all", "C5:I5", 2)]
    for i, h in enumerate(range(8, 20)): s += [("v", f"B{6 + i}", f"{h}:00"), ("alto", f"B{6 + i}", 950)]
    s += [("car", "B6:B17", M, 10, GRIGIO, 100), ("all", "B6:B17", 3), ("margine", "B6:B17", 200), ("riga", "C6:I17", LINEA), ("all", "C6:I17", 2), ("acapo", "C6:I17"), ("sfondo", "H6:I17", 0xFFF8F0), ("v", "C7", t("Riunione", "Meeting")), ("sfondo", "C7", 0xCFE5FF), ("v", "E10", t("Palestra", "Gym")), ("sfondo", "E10", 0xC9F2D9), ("v", "G14", t("Cena fuori", "Dinner out")), ("sfondo", "G14", 0xFFD9BF), ("vista", "0", "C6")]
    yield ("settimana", t("Settimana", "Week planner"), "ods", s)
    a = [("foglio", t("Progetto", "Project")), *base, *titolo(t("Piano del progetto", "Project plan"), t("Lo stato di avanzamento si calcola da solo.", "Progress is worked out for you."), "F"), ("largo", "B", 7200), ("largo", "C", 3600), ("largo", "D", 3200), ("largo", "E", 3200), ("largo", "F", 2800),
         *[("v", f"{c}7", x) for c, x in zip("BCDEF", t("Attività|Chi|Inizio|Fine|Fatto", "Task|Who|Start|End|Done").split("|"))], *testa("B7:F7", VERDE), ("v", "B5", t("Avanzamento", "Progress")), ("f", "C5", '=AVERAGE(F8:F13)'), ("num", "C5", "0%", L), ("car", "C5", D, 20, VERDE, 150), ("alto", "B5", 1200), ("sfondo", "B5:F5", 0xEAF7F0), ("all", "C5", 1)]
    for i, (x, q) in enumerate(((t("Raccogliere le idee", "Gather ideas"), 1), (t("Scegliere la strada", "Choose a direction"), 1), (t("Preparare i materiali", "Prepare materials"), .6), (t("Costruire", "Build"), .3), (t("Provare", "Test"), 0), (t("Consegnare", "Deliver"), 0))):
        a += [("v", f"B{8 + i}", x), ("v", f"C{8 + i}", t("Nome", "Name")), ("f", f"D{8 + i}", f"=TODAY()+{i * 7}"), ("f", f"E{8 + i}", f"=D{8 + i}+6"), ("n", f"F{8 + i}", q)]
    a += [("alto", "B8:B13", 820), ("riga", "B8:F13", LINEA), ("num", "D8:E13", "D MMM", L), ("num", "F8:F13", "0%", L), ("all", "D7:F13", 2), ("vista", "0", "B8")]
    yield ("progetto", t("Piano del progetto", "Project plan"), "ods", a)


def presenta(L):
    t = lambda i, e: i if L == "it" else e
    tema = lambda a, b, ang, c1, c2: ("macro", "Tema", a, b, ang, D, M, c1, c2)
    W, H = 28000, 15750
    def giro(t1, t2, a, b, c1, c2, pal, acc, ombra):
        """copertina, elenco, tre punti, un numero, saluto"""
        return [("dia", 0, "prima"), ("scrivi", t1), ("scrivi", t2), ("posto", 0, 2200, 4300, 20000, 4300, 0, 54, 2), ("posto", 1, 2200, 9000, 18000, 1800, 0, 22, 0), ("forma", "ellipse", 22300, -2600, 9600, 9600, pal), ("forma", "ellipse", 21200, 6200, 1500, 1500, acc),
                ("dia", 1), ("scrivi", t("Di cosa parliamo", "What we'll cover")), ("scrivi", t("Il primo punto, in poche parole|Il secondo punto|Il terzo punto|Che cosa succede adesso", "The first point, in a few words|The second point|The third point|What happens next")), ("posto", 0, 2200, 1500, 23600, 2200, 0, 38, 1), ("posto", 1, 2200, 4500, 20000, 9000, 0, 24),
                ("dia", 19), ("scrivi", t("Tre idee, una per volta", "Three ideas, one at a time")), ("posto", 0, 2200, 1500, 23600, 2200, 0, 38, 1),
                *[("forma", "round-rectangle", 2200 + i * 8100, 5000, 7400, 7600, ombra[0], x, ombra[1], 20) for i, x in enumerate(t("Prima idea|Seconda idea|Terza idea", "First idea|Second idea|Third idea").split("|"))], *[("forma", "ellipse", 2900 + i * 8100, 5700, 1100, 1100, [acc, pal, BLU][i]) for i in range(3)],
                ("dia", 0), ("scrivi", "75%"), ("scrivi", t("Un numero solo resta in mente più di dieci", "One number is remembered better than ten")), ("posto", 0, 2200, 3400, 23600, 5600, 0, 120, 2), ("posto", 1, 2200, 9300, 20000, 2000, 0, 24, 0),
                ("dia", 0), ("scrivi", t("Grazie", "Thank you")), ("scrivi", t("nome@esempio.it", "name@example.com")), ("posto", 0, 2200, 4300, 20000, 4300, 0, 60, 2), ("posto", 1, 2200, 9000, 18000, 1800, 0, 22, 0), ("forma", "ellipse", 20500, 8800, 11000, 11000, pal), ("prima",)]
    yield ("notte", t("Notte", "Night"), "odp", [tema(0x0B1E4B, NOTTE, 45, BIANCO, 0xD7E6FF), *giro(t("Il titolo della presentazione", "Your presentation title"), t("Una frase per incuriosire", "One line to spark interest"), 0, 0, 0, 0, BLU, ARANCIO, (0x1B3C94, BIANCO)), tema(0x0B1E4B, NOTTE, 45, BIANCO, 0xD7E6FF)])
    yield ("cielo", t("Cielo", "Sky"), "odp", [tema(0xF8FBFF, 0xD9E9FE, 45, NOTTE, 0x2A3850), *giro(t("Il titolo della presentazione", "Your presentation title"), t("Una frase per incuriosire", "One line to spark interest"), 0, 0, 0, 0, CIELO, ARANCIO, (BIANCO, NOTTE)), tema(0xF8FBFF, 0xD9E9FE, 45, NOTTE, 0x2A3850)])
    yield ("carta", t("Carta", "Paper"), "odp", [tema(0xFFFBF5, 0xFFFBF5, 0, 0x3A2412, 0x6B5644), *giro(t("Il titolo della presentazione", "Your presentation title"), t("Una frase per incuriosire", "One line to spark interest"), 0, 0, 0, 0, 0xFFD9B0, ARANCIO, (0xFFEBD3, 0x3A2412)), tema(0xFFFBF5, 0xFFFBF5, 0, 0x3A2412, 0x6B5644)])


def main(uscita, solo=""):
    if not solo: sys.exit(max(subprocess.run([sys.executable, __file__, uscita, L]).returncode for L in ("it", "en")))      # un giro per lingua: alla seconda volta il motore non salva più i testi
    sp = importlib.util.spec_from_file_location("motore", APP + "/motore.py"); mo = importlib.util.module_from_spec(sp); sp.loader.exec_module(mo)
    from PySide6.QtGui import QColor, QImage, QPainter
    tmp = tempfile.mkdtemp(); mo.BASIC = tmp + "/o.bas"
    open(mo.BASIC, "w", encoding="utf-8").write(open(APP + "/ufficio/orbita.bas", encoding="utf-8").read().replace("  Select Case v(0)\n", '  Select Case v(0)\n    Case "Costruisci" : Costruisci(v(1))\n') + open(os.path.join(R, "strumenti/modelli.bas"), encoding="utf-8").read())
    m = mo.Motore(tmp + "/casa", lambda *a: None, lambda *a: None)
    def fai(f):
        e = threading.Event(); r = []
        def g():
            try: r.append(f())
            except Exception as x: print("ERRORE", repr(x))
            e.set()
        m.fai(g); e.wait(60); return r[0] if r else None
    for L in (solo,):
        d = os.path.join(uscita, L); os.makedirs(d, exist_ok=True); el = []
        for tipo, fab, gen in (("scrivi", "swriter", scrivi), ("fogli", "scalc", fogli), ("presenta", "simpress", presenta)):
            for nome, titolo, est, righe in gen(L):
                if fai(lambda: m.apri("private:factory/" + fab, "it-IT" if L == "it" else "en-GB")): sys.exit("non si apre")
                pezzi = [[]]
                for r in righe: pezzi.append([r]) or pezzi.append([]) if r[0] == "macro" else pezzi[-1].append(r)
                for p in pezzi:
                    if p and p[0][0] == "macro": fai(lambda: m.macro(*p[0][1:]))
                    elif p:
                        with open(tmp + "/righe", "w", encoding="utf-8") as f: f.write("\n".join("\t".join(str(x) for x in r) for r in p))
                        fai(lambda: m.macro("Costruisci", tmp + "/righe"))
                f = f"{nome}.{est}"
                if not fai(lambda: m.salva(os.path.join(d, f), est)): print("NON SALVATO", f, fai(lambda: m.k.testo("getError")))
                def foto():
                    W, H = m.misure()
                    if tipo == "scrivi": x, y, w, h = [int(v) for v in m.d.testo("getPartPageRectangles").split(";")[0].split(",")]
                    elif tipo == "fogli": x, y, w, h = 0, 0, {"bilancio": 16700, "settimana": 16500, "progetto": 13200}.get(nome, 11000), 0; h = round(w * .74)
                    else: x, y, w, h = 0, 0, W, H
                    pw = 600; ph = round(pw * h / w); b = m.dipingi(0 if tipo == "presenta" else None, pw, ph, x, y, w, h); i = QImage(pw, ph, QImage.Format.Format_RGB32); i.fill(QColor("white")); q = QPainter(i); q.drawImage(0, 0, QImage(b, pw, ph, pw * 4, QImage.Format.Format_ARGB32_Premultiplied)); q.end(); (i.copy(3, 3, pw - 6, ph - 6) if tipo == "presenta" else i).save(os.path.join(d, f + ".jpg"), None, 90)
                fai(foto); el.append({"tipo": tipo, "nome": titolo, "file": f})
        json.dump(el, open(os.path.join(d, "elenco.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    if os.path.exists("/tmp/male"): print(open("/tmp/male").read())
    sys.stdout.flush(); os._exit(0)


if __name__ == "__main__": main(*sys.argv[1:])
