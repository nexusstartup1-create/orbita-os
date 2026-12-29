"""I modelli con cui si comincia: documenti veri, fatti con gli stessi riquadri che usa la persona. Le foto le disegna strumenti/impagina3d.py, le miniature strumenti/impagina-modelli.py."""
NOMI = {"menu": "Menu", "locandina": "Locandina", "volantino": "Volantino", "rivista": "Rivista", "biglietto": "Biglietto da visita"}
SERIF, GRO, MAN, BEB = "Noto Serif Display", "Space Grotesk", "Manrope", "Bebas Neue"


class Doc:
    def __init__(s, w, h, colori, stili, marg=(15, 15, 15, 15), **k):
        s.i = 100; s.d = {"v": 1, "w": w, "h": h, "marg": list(marg), "lin": "it", "abb": 3, "colori": [{"id": f"c{i + 1}", "n": n, "c": c} for i, (n, c) in enumerate(colori)], "stili": [{"id": f"s{i + 1}", "n": n, **a} for i, (n, a) in enumerate(stili)], "pagine": [], "mastro": [], "storie": {}, **k}
        s.c = {n: f"c{i + 1}" for i, (n, _) in enumerate(colori)}; s.s = {n: f"s{i + 1}" for i, (n, _) in enumerate(stili)}; s.L = s.d["mastro"]
    def pagina(s, m=True): s.L = []; s.d["pagine"].append({"og": s.L, "m": m})
    def og(s, k, x, y, w, h, **a):
        s.i += 1; a = {n: s.c.get(v, v) if n in ("c", "bc") else v for n, v in a.items()}; s.L.append({"id": f"o{s.i}", "k": k, "x": x, "y": y, "w": w, "h": h, **a}); return f"o{s.i}"
    def testo(s, x, y, w, h, *P, **a):
        """P: (stile, testo) o (stile, testo, ritocchi); con segue=… il riquadro continua la storia di un altro"""
        if "segue" in a:
            v = a.pop("segue"); o = s.og("testo", x, y, w, h, st=s.d["storie_di"][v], **a); s.d["storie"][s.d["storie_di"][v]]["c"].append(o); s.d["storie_di"][o] = s.d["storie_di"][v]; return o
        o = s.og("testo", x, y, w, h, st=f"t{s.i + 1}", **a); s.d.setdefault("storie_di", {})[o] = f"t{s.i}"; s.d["storie"][f"t{s.i}"] = {"t": "\n".join(p[1] for p in P), "p": [{"s": s.s[p[0]], "o": {n: s.c.get(v, v) if n == "c" else v for n, v in (p[2] if len(p) > 2 else {}).items()}} for p in P], "r": [], "c": [o]}; return o


def menu(foto):
    d = Doc(210, 297, [("Pomodoro", "#C8321F"), ("Basilico", "#1F5B3C"), ("Crema", "#FFF4DF"), ("Inchiostro", "#2B1B14"), ("Limone", "#F6B91C")],
            [("Insegna", {"f": SERIF, "t": 47, "p": 800, "h": 98, "c": "c1"}), ("Sezione", {"f": SERIF, "t": 26, "p": 800, "i": True, "h": 110, "c": "c2", "do": 5}), ("Piatto", {"f": MAN, "t": 12.5, "p": 700, "h": 130, "c": "c4", "gu": True}), ("Ingredienti", {"f": MAN, "t": 9.5, "p": 500, "h": 135, "c": "c4", "do": 10}), ("Nota", {"f": MAN, "t": 9, "p": 600, "h": 145, "c": "c3"})], (18, 18, 18, 18), colonne=2, gut=12)
    d.pagina(); d.og("rett", -3, -3, 216, 303, c="Crema"); d.og("cerchio", 112, -46, 146, 146, c="Limone"); d.og("foto", 111, 8, 88, 82, img=foto("natura.png"), ad="dentro")
    d.testo(18, 22, 92, 42, ("Insegna", "Trattoria"), ("Insegna", "da Nives"))
    d.testo(18, 66, 84, 16, ("Ingredienti", "Cucina di casa, pane nostro, tovaglie a quadri.\nDal martedì alla domenica, a pranzo e a cena.", {"do": 0}))
    P = lambda *L: [x for n, p, i in L for x in (("Piatto", f"{n}\t{p}"), ("Ingredienti", i))]
    d.testo(18, 106, 81, 150, ("Sezione", "Per cominciare"), *P(("Crostini della Nives", "7", "Fegatini, capperi, un goccio di vin santo"), ("Panzanella", "8", "Pomodori, cetriolo, cipolla rossa, basilico"), ("Carciofi fritti", "9", "Croccanti, con la maionese della Nives"), ("Tagliere per due", "14", "Salumi del Casentino, pecorino, miele")), ("Sezione", "Primi", {"pr": 12}), *P(("Tagliatelle al ragù", "12", "Tirate a mano, ragù di quattro ore"), ("Tortelli di patate", "12", "Burro, salvia e tanto parmigiano"), ("Gnocchi al pesto", "11", "Basilico dell’orto, pinoli, fagiolini"), ("Pappa al pomodoro", "9", "Con l’olio nuovo, tiepida")))
    d.testo(111, 106, 81, 150, ("Sezione", "Secondi"), *P(("Pollo alla diavola", "14", "Limone, pepe nero, patate al forno"), ("Baccalà coi porri", "16", "Solo il venerdì"), ("Coniglio in umido", "15", "Olive nere, rosmarino, polenta"), ("Melanzane al forno", "11", "Pomodoro, provola, origano")), ("Sezione", "Dolci", {"pr": 12}), *P(("Torta della nonna", "6", "Crema, pinoli, zucchero a velo"), ("Cantucci e vin santo", "6", "Fatti stamattina"), ("Semifreddo al caffè", "6", "Con una spolverata di cacao"), ("Pesche al vino", "5", "Finché ce n’è")))
    d.og("rett", -3, 266, 216, 34, c="Basilico"); d.testo(18, 266, 110, 31, ("Nota", "Via dei Tintori 8 · Arezzo\nPer prenotare 000 000 0000"), va="c"); d.testo(128, 266, 64, 31, ("Nota", "Coperto 2 · Prezzi in euro\nAllergie? Chiedi alla Nives", {"al": "d"}), va="c"); return d.d


def locandina(foto):
    d = Doc(297, 420, [("Notte", "#16246E"), ("Sipario", "#E5342B"), ("Mais", "#FFD02E"), ("Lenzuolo", "#FFF7EA")],
            [("Titolone", {"f": BEB, "t": 250, "p": 700, "h": 82, "c": "c3"}), ("Data", {"f": BEB, "t": 62, "p": 700, "h": 95, "c": "c4"}), ("Film", {"f": GRO, "t": 21, "p": 700, "h": 125, "c": "c4"}), ("Anno", {"f": MAN, "t": 13, "p": 500, "h": 130, "c": "c3", "do": 9}), ("Righe", {"f": MAN, "t": 13, "p": 600, "h": 145, "c": "c4"})], (20, 20, 20, 20))
    d.pagina(); d.og("rett", -3, -3, 303, 426, c="Notte"); d.og("cerchio", 104, 190, 246, 246, c="Sipario")
    d.testo(20, 18, 260, 232, ("Titolone", "Cinema"), ("Titolone", "in cor"), ("Titolone", "tile"))
    d.og("foto", 126, 184, 170, 206, img=foto("popcorn.png"), ad="dentro", rot=6)
    d.testo(20, 262, 110, 24, ("Data", "3 – 24 luglio"))
    d.testo(20, 288, 110, 84, ("Film", "La bicicletta gialla"), ("Anno", "Giovedì 3, ore 21.30"), ("Film", "Tre zie e un faro"), ("Anno", "Giovedì 10, ore 21.30"), ("Film", "Il treno delle sei"), ("Anno", "Giovedì 17, ore 21.30"))
    d.testo(20, 376, 120, 26, ("Righe", "Cortile di via Lamarmora 12\nPorta una sedia, i popcorn li offriamo noi."), va="b"); return d.d


def volantino(foto):
    d = Doc(148, 210, [("Fragola", "#F2447C"), ("Panna", "#FFF6E4"), ("Pistacchio", "#0E6B57"), ("Mango", "#FFC933")],
            [("Grido", {"f": GRO, "t": 47, "p": 700, "h": 92, "sp": -3, "c": "c2"}), ("Sotto", {"f": MAN, "t": 12, "p": 700, "h": 135, "c": "c2"}), ("Buono", {"f": GRO, "t": 20, "p": 700, "h": 100, "sp": -2, "c": "c3"}), ("Piccolo", {"f": MAN, "t": 8.5, "p": 600, "h": 140, "c": "c3"})], (11, 11, 11, 11))
    d.pagina(); d.og("rett", -3, -3, 154, 216, c="Fragola"); d.og("cerchio", 58, 52, 112, 112, c="Mango"); d.og("foto", 72, 38, 66, 122, img=foto("gelato.png"), ad="dentro")
    d.testo(11, 14, 122, 66, ("Grido", "Il primo"), ("Grido", "lo offre"), ("Grido", "la casa"))
    d.testo(11, 92, 42, 60, ("Sotto", "Sabato 6 giugno apre la gelateria Tre Palline. Dalle 15 un cono piccolo è tuo, gratis."))
    d.og("rett", 11, 158, 126, 41, c="Panna", rag=6); d.og("rett", 14, 161, 120, 35, bc="Fragola", bs=1.2, tr="linee", rag=4)
    d.testo(20, 161, 62, 35, ("Buono", "Buono\nper un cono"), va="c"); d.testo(84, 161, 44, 35, ("Piccolo", "Ritaglia e porta questo pezzo in piazza Grande 3.\nVale fino al 30 giugno."), va="c"); return d.d


SCALE = """Una scala non serve solo a salire. Chi la disegna decide quanto deve durare il passaggio fra due posti, e in quel tempo può mettere una finestra, un gradino più largo, un muro caldo di sole a cui appoggiarsi.
Per anni le abbiamo nascoste. Negli edifici alti la scala è diventata una porta grigia in fondo al corridoio, con un maniglione rosso e una luce che si spegne da sola. Ci si passa quando l’ascensore è rotto, e si scende in fretta.
Eppure basta guardare i paesi costruiti in salita per capire che cosa abbiamo perso. Lì la scala è la strada: ci si siede la sera, ci si stende il bucato, i bambini imparano a contare saltando. Nessuno la chiama arredo urbano, ma lo è più di qualunque panchina.
Lo studio che ha progettato la casa di queste pagine è partito proprio da lì. Prima dei muri ha disegnato i gradini, poi ha lasciato che le stanze trovassero posto intorno. Il risultato è un edificio piccolo, quattro stanze in tutto, che sembra grande perché non si arriva mai da nessuna parte per la via più breve.
I colori fanno il resto. L’arancio segna dove si entra, l’azzurro dove ci si ferma. Il bianco è riservato ai gradini, così anche al buio il piede sa dove andare.
Costa di più? Un poco. Ma chi ci abita racconta che l’ascensore, previsto per legge e nascosto dietro una parete, lo usa soltanto chi porta la spesa. Gli altri salgono piano, e di solito a metà si fermano a parlare.
Abbiamo provato anche noi, un pomeriggio di giugno, con il metro in tasca. Dal portone alla terrazza ci sono quarantotto gradini, divisi in cinque rampe che non vanno mai nella stessa direzione. Alla seconda si vede il cortile, alla terza un pezzo di mare, alla quarta la cucina di chi ci abita, che infatti ci ha offerto un caffè.
Chi progetta scale sa che il numero giusto è una somma: due alzate più una pedata devono fare sessantatré centimetri, un passo comodo. Qui i conti tornano sempre tranne in un punto, dove il gradino è profondo il doppio. Non è un errore. È il posto in cui, verso le sei di sera, arriva il sole.
Forse è tutta qui la differenza fra un passaggio e un luogo: nel secondo qualcuno ha pensato che ti saresti fermato. Vale per le scale, ma anche per le piazze, i pianerottoli, le fermate dell’autobus. Costa un gradino largo e un po’ di pazienza.
Prima di andare via abbiamo rifatto il percorso al contrario. In discesa la casa è un’altra: le finestre inquadrano la strada, i colori si scambiano di posto, e l’ultima rampa porta dritta sotto un albero di fico. Qualcuno ci aveva lasciato una sedia. Ci siamo seduti anche noi, a guardare chi saliva."""

def rivista(foto):
    d = Doc(210, 297, [("Arancio", "#E8562C"), ("Blu", "#2453D6"), ("Inchiostro", "#161B2B"), ("Carta", "#FFFFFF"), ("Sabbia", "#FBE3CF")],
            [("Testata", {"f": GRO, "t": 158, "p": 700, "h": 85, "sp": -5, "c": "c3"}), ("Titolo", {"f": GRO, "t": 46, "p": 700, "h": 98, "sp": -2, "c": "c3"}), ("Sommario", {"f": MAN, "t": 14, "p": 600, "h": 138, "c": "c3"}), ("Testo", {"f": "Noto Serif", "t": 10.4, "p": 400, "h": 150, "al": "g", "sil": True, "ri": 4, "c": "c3"}), ("Apertura", {"f": "Noto Serif", "t": 10.4, "p": 400, "h": 150, "al": "g", "sil": True, "cap": 4, "c": "c3"}),
             ("Citazione", {"f": GRO, "t": 19, "p": 700, "h": 118, "al": "c", "c": "c4"}), ("Piede", {"f": MAN, "t": 8, "p": 700, "h": 135, "c": "c3"})], (18, 22, 16, 16), colonne=3, gut=5, fronte=True)
    d.testo(150, 281, 44, 6, ("Piede", "{n}", {"al": "d"})); d.testo(16, 281, 100, 6, ("Piede", "Largo · Estate"))
    d.pagina(False); d.og("foto", -3, -3, 216, 303, img=foto("casa.jpg"), ad="riempi", px=.1); d.testo(11, 8, 196, 52, ("Testata", "largo"))
    d.testo(66, 240, 130, 19, ("Titolo", "Elogio delle scale", {"t": 40, "al": "d"})); d.testo(76, 259, 120, 9, ("Sommario", "Perché vale la pena fare il giro lungo", {"t": 13, "al": "d"})); d.testo(14, 272, 80, 14, ("Piede", "Case, strade, persone\nNumero 7 · Estate", {"t": 9}), va="b")
    d.pagina(); d.og("foto", -3, -3, 213, 160, img=foto("scala.jpg"), ad="riempi")
    d.testo(16, 168, 118, 42, ("Titolo", "Elogio\ndelle scale")); d.testo(16, 208, 56, 60, ("Sommario", "Le abbiamo nascoste dietro una porta grigia. Una piccola casa le rimette al centro, e tutto il resto gira intorno.", {"t": 12}))
    P = SCALE.split("\n"); a = d.testo(80, 211, 114, 64, ("Apertura", P[0]), *[("Testo", x) for x in P[1:]], col=2, gut=5)
    d.pagina(); d.testo(16, 18, 178, 168, segue=a, col=3, gut=5); d.og("cerchio", 66, 58, 78, 78, c="Arancio", gira=5); d.testo(75, 74, 60, 46, ("Citazione", "«Nei paesi in salita la scala è la strada»"), va="c")
    d.og("rett", 16, 200, 178, 72, c="Sabbia", rag=5); d.testo(24, 207, 60, 58, ("Titolo", "Tre scale\nda vedere", {"t": 24}), va="c"); d.testo(92, 207, 94, 58, ("Sommario", "A Matera, dopo cena.", {"t": 11, "do": 5}), ("Sommario", "A Lisbona, prima che passi il tram.", {"t": 11, "do": 5}), ("Sommario", "A casa tua, a piedi.", {"t": 11}), va="c")
    d.pagina(False); d.og("rett", -3, -3, 216, 303, c="Blu"); d.og("cerchio", 45, 70, 120, 120, c="Arancio"); d.og("rett", 85, 130, 40, 60, c="Blu"); d.og("cerchio", 85, 110, 40, 40, c="Blu"); d.testo(16, 226, 178, 44, ("Sommario", "Il prossimo numero esce a settembre.\nParla di tetti.", {"c": "Carta", "al": "c"})); return d.d


def biglietto(foto):
    d = Doc(85, 55, [("Bosco", "#0F4B3E"), ("Creta", "#E2683C"), ("Gesso", "#FBF1E0"), ("Ocra", "#F2B53A")],
            [("Nome", {"f": GRO, "t": 17, "p": 700, "h": 104, "c": "c1"}), ("Mestiere", {"f": MAN, "t": 8, "p": 700, "h": 140, "c": "c2"}), ("Recapiti", {"f": MAN, "t": 7, "p": 600, "h": 150, "c": "c1"})], (6, 6, 6, 6))
    d.pagina(); d.og("rett", -3, -3, 91, 61, c="Bosco"); q = 61 / 3; O = -3
    for r, R in enumerate(("cqt.", ".tcq", "q.tc")):
        for c, k in enumerate(R):
            x, y = 85 + 3 - (4 - c) * q, O + r * q; h = q
            if k == "c": d.og("cerchio", x, y, q, h, c=("Creta", "Ocra", "Gesso")[(r + c) % 3])
            elif k == "q": d.og("rett", x, y, q, h, c=("Ocra", "Gesso", "Creta")[(r + c) % 3])
            elif k == "t": d.og("triangolo", x, y, q, h, c=("Gesso", "Creta", "Ocra")[(r + c) % 3])
    d.pagina(); d.og("rett", -3, -3, 91, 61, c="Gesso"); d.og("cerchio", 66, 6, 13, 13, c="Creta"); d.og("rett", 66, 6, 13, 6.5, c="Gesso"); d.og("cerchio", 69.5, 3.4, 6, 6, c="Ocra")
    d.testo(6, 6, 56, 20, ("Nome", "Marta\nFerri")); d.testo(6, 20.5, 50, 6, ("Mestiere", "Ceramiche fatte a mano")); d.testo(6, 32, 70, 17, ("Recapiti", "Bottega in vicolo del Forno 4, Faenza\n000 000 0000\nciao@martaferri.example"), va="b"); return d.d


def fai(n, foto): d = {"menu": menu, "locandina": locandina, "volantino": volantino, "rivista": rivista, "biglietto": biglietto}[n](foto); d.pop("storie_di", 0); return d
