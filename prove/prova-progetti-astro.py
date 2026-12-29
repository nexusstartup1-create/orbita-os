# Astro e i progetti: elenco, a che punto sono, aprirli.   python3 -B prove/prova-progetti-astro.py   (serve git)
import importlib.util, os, subprocess, sys, tempfile
H = os.path.realpath(tempfile.mkdtemp()); os.environ.update(HOME=H, XDG_CACHE_HOME=H + "/.cache", GIT_CONFIG_GLOBAL=H + "/g", GIT_CONFIG_SYSTEM="/dev/null"); open(H + "/g", "w").write("[user]\nname=P\nemail=p@example.invalid\n"); sys.dont_write_bytecode = True
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/astro/"); male = 0
def porta(n): s = importlib.util.spec_from_file_location(n, R + n + ".py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
G, S = porta("progetti"), porta("senso"); aperti = []
def v(t, x, y=""):
    global male; male += not x; print("  BENE " if x else "  MALE ", t, "" if x else y)
def di(t, li="it"): f = G.capisci(t, li, S, lambda d: aperti.append(os.path.basename(d)) or True); return f and f()
v("nessun progetto", "nessun" in di("che progetti ho?"))
for n, t, f in (("sito-pizzeria", "# Sito\nIl sito della pizzeria con menu e prenotazioni.", "index.html"), ("orbita-os-0.5", "Un sistema operativo.", "main.py"), ("CalcoloTasse", "", "main.py")):
    d = f"{H}/Progetti/{n}"; os.makedirs(d); open(d + "/README.md", "w").write(t); open(f"{d}/{f}", "w").close(); subprocess.run("git init -qb main && git add -A && git commit -qm 'Primo passo'", shell=True, cwd=d)
open(H + "/Progetti/sito-pizzeria/nuovo.txt", "w").close()
v("elenco", "3 progetti" in (x := di("che progetti ho?")) and "sito-pizzeria (oggi)" in x, x); x = di("a che punto è il progetto sito pizzeria?"); v("a che punto è", all(y in x for y in ("prenotazioni", "Primo passo", "un file cambiato")), x)
for t, n in (("apri il progetto orbita os", "orbita-os-0.5"), ("Astro, apri il progetto calcolo tasse", "CalcoloTasse"), ("apri il progetto pizeria", "sito-pizzeria"), ("open the project CalcoloTasse", "CalcoloTasse")): aperti.clear(); di(t); v(t, aperti == [n], aperti)
v("uno che non c'è", "Non trovo" in di("apri il progetto zebra")); v("inglese", "You have 3" in di("list my projects", "en"))
for t in ("apri il negozio", "progetta un foglio di calcolo", "crea un progetto nuovo", "apri progetti", "scrivi il progetto di scienze", "che cos'è un progetto"): v("non c'entra: " + t, G.capisci(t, "it", S) is None)
os.makedirs(H + "/Progetti/Ristrutturazione casa"); open(H + "/Progetti/Ristrutturazione casa/preventivo.odt", "w").close(); os.makedirs(H + "/Progetti/clienti/rossi/.git"); os.makedirs(H + "/Progetti/vuota"); os.makedirs(H + "/Documenti/Lettere"); open(H + "/Documenti/Lettere/a.odt", "w").close()
nn = {p["nome"] for p in G.leggi()}; v("anche quelli senza codice, e quelli raggruppati", nn == {"sito-pizzeria", "orbita-os-0.5", "CalcoloTasse", "Ristrutturazione casa", "rossi"}, nn)
v("la copia la legge solo la persona", os.stat(G.CASA).st_mode & 0o777 == 0o600 and len(G.ricordati()) == 5); print("tutto bene" if not male else f"{male} male"); sys.exit(male > 0)
