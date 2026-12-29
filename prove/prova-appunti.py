# Appunti detti ad Astro, ricerca fra le pagine e pagine simili
import importlib.util, os, sys, tempfile, time
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/"); male = 0
def porta(n, f): s = importlib.util.spec_from_file_location(n, R + f); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
P, A, M = porta("pagine", "app/pagine.py"), porta("appunti", "astro/appunti.py"), porta("ricordi", "astro/ricordi.py")
def v(t, x, y=""):
    global male; male += not x; print("  BENE " if x else "  MALE ", t, "" if x else y)
c = P.Casa(tempfile.mkdtemp() + "/Mente"); fa = lambda t, l=True, li="it": (lambda f: f and f())(A.capisci(t, li, c, l, M.SEGRETO)); di = lambda t: c.per_titolo(t)["testo"]
c.crea("Spesa", bb=P.leggi_blocchi("- [x] Pane")); vi = c.crea("Viaggio a Lisbona", bb=P.leggi_blocchi("Partiamo il 12 aprile\n\n## Regali\n\n- Elena: sciarpa blu\n- Marco: vino\n\nIl volo costa 180 euro, albergo vicino al castello"))
c.crea("Vacanze 2025", bb=P.leggi_blocchi("Lisbona o Porto? Albergo economico, volo ad aprile e castello da vedere")); c.crea("Ricetta torta", bb=P.leggi_blocchi("Farina, uova, zucchero")); c.crea("Rex", bb=P.leggi_blocchi("Il cagnolino mangia due volte. Veterinario in via Po"))
v("aggiunge a una pagina", fa("aggiungi il latte alla pagina Spesa") == "Aggiunto a «Spesa»." and "Il latte" in di("Spesa"), di("Spesa")); v("come le altre righe: da spuntare", c.apri(c.per_titolo("Spesa")["id"])[2][-1]["t"] == "fare")
v("detto al contrario", fa("scrivi nella pagina viaggio a Lisbona: comprare la guida") == "Aggiunto a «Viaggio a Lisbona».")
v("nome della pagina storto", fa("aggiungi le uova alla pagina delle spese") == "Aggiunto a «Spesa»."); v("pagina che non c'è: non la inventa", "Non trovo" in fa("aggiungi x alla pagina Zebra") and len(c.elenco()) == 5)
v("al volo", fa("Astro, appunta: idea per il logo") == "Scritto in «Appunti al volo»." and fa("prendi nota che il tetto perde") and "Il tetto perde" in di("Appunti al volo")); v("una data sola al giorno", di("Appunti al volo").count(time.strftime("%d/%m/%Y")) == 1)
v("password mai", "non li scrivo" in fa("appunta la password del wifi è pippo") and "pippo" not in di("Appunti al volo")); v("inglese", fa("take a note: call Bob", li="en") == "Saved in “Quick notes”.")
v("cosa ho scritto", "sciarpa" in fa("cosa ho scritto sui regali?"), fa("cosa ho scritto sui regali?")); v("senza permesso non legge", "prima" in fa("cosa ho scritto sul viaggio?", False)); v("niente", "non trovo" in fa("cosa ho scritto sui dinosauri?"), fa("cosa ho scritto sui dinosauri?"))
for t in ("che tempo fa?", "scrivi ciao", "segna un appuntamento domani alle 10", "aggiungi il latte alla lista", "scrivi una lettera al capo", "apri la pagina di Google", "cerca nei documenti la bolletta", "nota bene"): v("non è un appunto: " + t, A.capisci(t, "it", c, True) is None)
tt = lambda w: [p["titolo"] for p in c.cerca(w)]
v("cerca: parole sue", tt("lisbona") and tt("lisbona")[0] == "Viaggio a Lisbona", tt("lisbona")); v("cerca: cani trova il cagnolino", tt("cani") == ["Rex"], tt("cani")); v("cerca: errore di battitura", "Ricetta torta" in tt("riceta"), tt("riceta")); v("cerca: tutte le parole", tt("torta lisbona") == [], tt("torta lisbona")); v("cerca mentre scrivi", "Viaggio a Lisbona" in tt("lisb"))
v("Astro legge la sezione", "Regali: Elena" in c.contesto("cosa regalo a Elena?"), c.contesto("cosa regalo a Elena?")); v("niente a sproposito", c.contesto("quanto fa 12 per 7?") == "", c.contesto("quanto fa 12 per 7?"))
v("pagine simili", [p["titolo"] for p in c.simili(vi)] == ["Vacanze 2025"], [p["titolo"] for p in c.simili(vi)])
for i in range(500): open(f"{c.d}/p{i}.md", "w").write(f"# Capitolo {i}\n" + "\n".join(f"riga {k} parla di argomento{i} e pianeta{k % 40}" for k in range(60)))
c.elenco(); t = time.monotonic(); c.contesto("regali per Elena"); a = time.monotonic() - t; t = time.monotonic(); c.contesto("il cane dal veterinario"); c.simili(vi); b = time.monotonic() - t; v(f"500 pagine: la prima volta {a:.2f} s, poi {b:.2f} s", a < 2.5 and b < .5)
print("tutto bene" if not male else f"{male} male"); sys.exit(male > 0)
