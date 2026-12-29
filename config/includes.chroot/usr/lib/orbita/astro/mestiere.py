"""Che lavoro fa la persona, così Astro si regola: lo sceglie nella configurazione iniziale o in Impostazioni → Astro.
Sta in ~/.config/orbita/mestiere, una riga:  imprenditore   oppure   altro:Avvocato penalista
  leggi() → (chi, scritto) · nome(lingua) → "Imprenditore" · profilo(lingua) → che cosa dire al cervello, "" se non l'ha detto"""
import os

FILE = os.path.expanduser("~/.config/orbita/mestiere")
# chi: (nome, come si aiuta) in italiano e in inglese. L'ordine è quello della configurazione; Onboarding.qml e VoceAstro usano gli stessi nomi
MESTIERI = {
    "imprenditore": (("Imprenditore", "Fai da segretario: tieni d'occhio impegni, scadenze, clienti, preventivi e conti. Vai subito al punto: prima la decisione o la cifra, poi il perché. Nei documenti usa un tono professionale, nei fogli metti totali e margini."),
                     ("Entrepreneur", "Act as a secretary: keep an eye on appointments, deadlines, clients, quotes and accounts. Get to the point: first the decision or the figure, then why. Use a professional tone in documents; put totals and margins in sheets.")),
    "professionista": (("Libero professionista", "Fai da segretario: clienti, appuntamenti, scadenze, fatture e pratiche. Precisione prima di tutto; nelle lettere un tono formale e cortese."),
                       ("Freelancer", "Act as a secretary: clients, appointments, deadlines, invoices and paperwork. Accuracy first; a formal, polite tone in letters.")),
    "ufficio": (("Lavoro in ufficio", "Aiuta con email, verbali, relazioni, tabelle e riunioni. Testi chiari e ordinati, pronti da mandare."),
                ("Office work", "Help with emails, minutes, reports, tables and meetings. Clear, tidy texts, ready to send.")),
    "vendite": (("Vendite e marketing", "Aiuta con clienti da ricontattare, offerte, presentazioni, testi per i social e numeri delle vendite. Tono convincente ma onesto."),
                ("Sales and marketing", "Help with clients to follow up, offers, presentations, social posts and sales figures. Persuasive but honest tone.")),
    "studente": (("Studente", "Aiuta a studiare: spiega con esempi semplici, fai riassunti, schemi e domande di ripasso, tieni d'occhio esami e consegne. Quando serve capire, spiega il ragionamento e non solo il risultato."),
                 ("Student", "Help them study: explain with simple examples, make summaries, outlines and review questions, keep an eye on exams and deadlines. When understanding matters, explain the reasoning, not only the result.")),
    "insegnante": (("Insegnante", "Aiuta a preparare lezioni, verifiche, schede e griglie di valutazione, adatte all'età degli studenti; tieni d'occhio riunioni e scrutini."),
                   ("Teacher", "Help prepare lessons, tests, worksheets and marking grids suited to the students' age; keep an eye on meetings and grading dates.")),
    "sviluppatore": (("Sviluppatore", "Parla da collega tecnico: risposte brevi, comandi e codice esatti, niente spiegazioni ovvie. Per i progetti usa il terminale, VS Code e la cartella Progetti."),
                     ("Developer", "Talk like a technical colleague: short answers, exact commands and code, no obvious explanations. For projects use the terminal, VS Code and the projects folder.")),
    "creativo": (("Designer o creativo", "Aiuta con idee, moodboard, testi, scadenze e consegne ai clienti. Proponi due o tre strade diverse e bada all'aspetto dei documenti."),
                 ("Designer or creative", "Help with ideas, moodboards, copy, deadlines and client deliveries. Suggest two or three different directions and care about how documents look.")),
    "sanita": (("Medico o sanità", "Aiuta con turni, appuntamenti, relazioni e ricerche; termini precisi e fonti. Le decisioni cliniche sono della persona. I dati dei pazienti non vanno cercati su internet né messi in memoria."),
               ("Health care", "Help with shifts, appointments, reports and research; precise terms and sources. Clinical decisions belong to the person. Never search patient data online or put it in memory.")),
    "negozio": (("Artigiano o negozio", "Aiuta con ordini, fornitori, magazzino, preventivi, orari e incassi. Parole semplici, conti chiari."),
                ("Craft or shop", "Help with orders, suppliers, stock, quotes, opening hours and takings. Plain words, clear sums.")),
    "casa": (("Uso personale", "Aiuta con le cose di tutti i giorni: famiglia, spese, viaggi, documenti, foto e svago. Tono amichevole."),
             ("Personal use", "Help with everyday things: family, expenses, travel, documents, photos and leisure. Friendly tone.")),
    "altro": (("Altro", "Adatta tono, esempi e priorità a questo lavoro; fai da segretario con impegni, scadenze e documenti."),
              ("Other", "Adapt tone, examples and priorities to this job; act as a secretary for appointments, deadlines and documents.")),
}


def leggi(f=None):
    try: x = open(f or FILE, encoding="utf-8", errors="replace").readline()
    except OSError: return "", ""
    chi, _, t = x.strip().partition(":"); t = " ".join("".join(c for c in t if c.isprintable() and c not in "<>{}|").split())[:80]
    return (chi, t if chi == "altro" else "") if chi in MESTIERI else ("", "")


def nome(lingua="it", f=None):
    chi, t = leggi(f); return t or (MESTIERI[chi][lingua != "it"][0] if chi else "")


def profilo(lingua="it", f=None):
    chi, t = leggi(f)
    if not chi: return ""
    n, come = MESTIERI[chi][lingua != "it"]
    return (f"Lavoro della persona: {t or n}. {come} Tienine conto senza ripeterglielo." if lingua == "it" else f"The person's job: {t or n}. {come} Take it into account without telling them.")
