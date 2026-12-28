"""Le pagine di Mente: scritte e rilette restano identiche, i collegamenti seguono i titoli, niente si perde.   python3 prove/prova-pagine.py"""
import importlib.util, json, os, random, sys, tempfile
Q = os.path.dirname(os.path.abspath(__file__)); D = "/usr/lib/orbita/app" if os.path.exists("/usr/lib/orbita/app/pagine.py") else Q + "/../config/includes.chroot/usr/lib/orbita/app"
s = importlib.util.spec_from_file_location("pagine", D + "/pagine.py"); P = importlib.util.module_from_spec(s); s.loader.exec_module(P)
male = 0
def ok(c, t):
    global male; print(("  ok  " if c else "MALE  ") + t); male += not c
r = random.Random(7); PEZZI = ["ciao", " ", "\n", "# ", "- ", "- [x] ", "1. ", "> ", "[!nota] ", "```", "---", "|", "\\", "<br>", "**", "[[Pagina]]", "▸ ", "![a](b)", "]", "è 🌍", "  ", "\t", "&#93;", "`"]
def frase(n=6): return "".join(r.choice(PEZZI) for _ in range(r.randint(0, n)))
def caso():
    t = r.choice(P.TIPI); x = frase(); b = P.blocco(t, x, False, "", r.randint(0, 3))
    if t in ("fare", "piega"): b["on"] = r.random() < .5
    if t in ("riga", "tabella", "bacheca"): b["x"] = ""
    if t == "codice": b["dati"] = r.choice(["", "python", "c++"]); b["x"] = x.replace("\t", " ")
    if t == "img": b["dati"] = r.choice(["Immagini/a b (2).png", "x.png"])
    if t == "tabella": c = r.randint(1, 3); b["dati"] = json.dumps([[frase(3).strip(" \t") for _ in range(c)] for _ in range(r.randint(1, 3))], ensure_ascii=False)
    if t == "bacheca": b["dati"] = json.dumps([{"nome": frase(2).strip(" \t"), "schede": [frase(3).strip(" \t") for _ in range(r.randint(0, 3))]} for _ in range(r.randint(1, 3))], ensure_ascii=False)
    return b
rotti = []
for _ in range(4000):
    bb = [caso() for _ in range(r.randint(1, 5))]; t = P.scrivi({"titolo": "Prova", "id": "abcd"}, bb); d, q = P.leggi(t)
    if q != bb or d.get("titolo") != "Prova": rotti.append((bb, q, t))
ok(not rotti, f"4000 pagine a caso scritte e rilette identiche (rotte: {len(rotti)})")
for bb, q, t in rotti[:3]:
    for a, b in zip(bb, q + [None] * 9):
        if a != b: print("   scritto", a, "\n   riletto", b, "\n  ", repr(t)); break
for _ in range(2000): P.leggi(frase(30))
ok(True, "testi storti: nessun errore")
_, q = P.leggi("Titolo di prima\nseconda riga\n\n* uno\n* due\n  * dentro\n\n|a|b|\n|---|---|\n|1|2|\n\n***\n#### quattro\n")
ok([b["t"] for b in q] == ["testo", "punto", "punto", "punto", "tabella", "riga", "h3"] and q[3]["liv"] == 1 and json.loads(q[4]["dati"]) == [["a", "b"], ["1", "2"]], "markdown scritto da altri")
with tempfile.TemporaryDirectory() as d:
    c = P.Casa(d + "/Mente"); ok(c.elenco() == [], "cartella che non c'è: elenco vuoto")
    a = c.crea("Viaggio a Lisbona", bb=[P.blocco(x="Il volo è a maggio, vedi [[Bilancio]]"), P.blocco("fare", "prenotare l'albergo")]); b = c.crea("Bilancio", padre=a, bb=[P.blocco(x="Albergo e volo per Lisbona")]); e = c.crea("Bilancio")
    ok(c.trova(e)["titolo"] == "Bilancio 2", "due pagine con lo stesso titolo non si confondono")
    t, _, q = c.rinomina(b, "Spese: maggio/giugno"); ok(t == "Spese: maggio/giugno" and os.path.basename(q) == "Spese maggio giugno.md" and c.trova(a)["legami"] == [t], "rinominare: file pulito e collegamenti aggiornati")
    c.cambia(b, icona="razzo", preferita="sì"); x = c.trova(b); ok(x["icona"] == "razzo" and x["preferita"] and x["testo"] == "Albergo e volo per Lisbona", "cambiare icona non tocca il testo")
    ok([p["id"] for p in c.sotto(a)] == [a, b], "le pagine dentro")
    c.cambia(a, padre=b); ok(sum(p["padre"] == "" for p in c.elenco()) >= 1 and all(p["id"] for p in c.elenco()), "un giro di padri non fa sparire le pagine")
    c.cambia(a, padre=""); open(d + "/Mente/Appunto mio.md", "w").write("# Ciao\n\nscritto a mano"); m = c.per_titolo("appunto mio"); c.cambia(m["id"], colore="verde")
    ok(c.trova(m["id"])["colore"] == "verde" and "scritto a mano" in c.trova(m["id"])["testo"], "un .md messo a mano diventa una pagina")
    ok(c.cerca("albergo")[0]["id"] in (a, b) and c.cerca("zzz") == [], "cerca")
    ok("Viaggio a Lisbona" in c.contesto("quando ho il volo?") and c.contesto("elefanti") == "", "i pezzi per Astro")
    n = P.mappa(c.elenco(), [{"id": 1, "testo": "Il mio albergo preferito è a Lisbona"}]); k = {x["titolo"]: x for x in n}
    ok(any(che == "scritto" for _, che in k["Viaggio a Lisbona"]["legami"]) and k["Spese: maggio/giugno"]["gruppo"] == "Viaggio a Lisbona" and any(x["tipo"] == "ricordo" and x["legami"] for x in n), "la mappa del cervello")
    ok(all([a, che] in n[b]["legami"] for a, x in enumerate(n) for b, che in x["legami"]), "ogni collegamento vale nei due sensi")
sys.exit(bool(male))
