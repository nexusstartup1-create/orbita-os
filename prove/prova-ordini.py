"""Gli ordini a voce dentro le app, con le app vere: si parla al loro posto sul canale che usa orbita-astro.
   in un contenitore con PySide6 (e LibreOffice per l'ufficio), con uno schermo Xvfb:   python3 prove/prova-ordini.py CASO [CARTELLA_FOTO]     casi: calcolatrice note file immagini scrivi fogli presenta"""
import glob, importlib.machinery, importlib.util, json, os, subprocess, sys, time
caso = sys.argv[1]; FOTO = sys.argv[2] if len(sys.argv) > 2 else "/tmp"; R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot"); H = os.path.expanduser("~"); male = []
os.environ.setdefault("XDG_RUNTIME_DIR", "/tmp/run"); os.makedirs(os.environ["XDG_RUNTIME_DIR"], mode=0o700, exist_ok=True)
for d in ("Documenti", "Immagini", "Scaricati"): os.makedirs(f"{H}/{d}", exist_ok=True)
os.makedirs(H + "/.config", exist_ok=True); open(H + "/.config/user-dirs.dirs", "w").write('XDG_DOCUMENTS_DIR="$HOME/Documenti"\nXDG_PICTURES_DIR="$HOME/Immagini"\n')
l = importlib.machinery.SourceFileLoader("v", R + "/usr/local/bin/orbita-astro"); v = importlib.util.module_from_spec(importlib.util.spec_from_loader("v", l)); l.exec_module(v)


def ok(c, x, e=""): print(("ok    " if c else "MALE  ") + x + ("" if c else f"   → {e!r}"), flush=True); c or male.append(x)
def di(cosa, d="", t=.35): r = v.ordina("orbita-" + caso, cosa, d, 25); time.sleep(t); return r
def foto(n):
    from PIL import ImageGrab
    ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(f"{FOTO}/ordini-{n}.png")
def tutto(q): return sorted(os.path.relpath(p, H) for p in glob.glob(H + "/" + q, recursive=True))


if caso == "immagini":
    from PIL import Image
    for i in range(3): Image.new("RGB", (400, 300), (40 * i, 120, 220)).save(f"{H}/Immagini/{i}.png")
p = subprocess.Popen([sys.executable, "-I", R + "/usr/lib/orbita/app/orbita-app.py", caso], stderr=open("/tmp/err", "w"), start_new_session=True)
if caso == "calcolatrice":
    for e, att in (("2×3", "2×3 = 6"), ("…+5", "6+5 = 11"), ("…²", "11² = 121"), ("20%×150", "20%×150 = 30"), ("√144", "√144 = 12"), ("(2+3)×4", "(2+3)×4 = 20"), ("−5×3", "−5×3 = −15"), ("0,1+0,2", "0,1+0,2 = 0,3"), ("5²+3,14", "5²+3,14 = 28,14"), ("2^10", "2^10 = 1024"), ("5!", "5! = 120"), ("2×π", "2×π = 6,28318530718"), ("200+10%", "200+10% = 220")):
        r = di("conto", e, .1 * len(e) + .45); ok(r == att, e, r)
        r = di("conto", "…×1", .7); ok(r is not None and r.startswith(att.split(" = ")[1] + "×1 ="), f"{e}: sullo schermo c'è {att.split(' = ')[1]}", r)       # quello che i tasti hanno scritto davvero
    ok(di("conto", "5÷0") not in (None, "") , "diviso zero lo dice"); foto(caso); ok(di("azzera") == "", "azzera"); ok(di("conto", "…+5") is None, "da vuota non può continuare"); ok(di("boh") is None, "una cosa che non sa")
elif caso == "note":
    ok(di("nota", "comprare il latte e il pane", 1) == "", "nota"); ok(di("scrivi", "e le uova", 1.4) == "", "scrivi"); n = [open(x).read() for x in glob.glob(H + "/**/Nota *.txt", recursive=True)]; ok(n == ["Comprare il latte e il pane e le uova"], "è nel file", n)
    ok(di("nota", "seconda", 1) == "", "un'altra"); n = sorted(open(x).read() for x in glob.glob(H + "/**/Nota *.txt", recursive=True)); ok(len(n) == 2 and n[1] == "Seconda", "la prima non si tocca", n); foto(caso)
elif caso == "file":
    ok(di("cartella", "vacanze", 1) == "" and os.path.isdir(H + "/Vacanze"), "cartella nuova"); ok(di("apri", "vacanze", .8) == "", "ci entra"); ok(di("cartella", "Foto 2026", .8) == "" and os.path.isdir(H + "/Vacanze/Foto 2026"), "una dentro l'altra", tutto("**"))
    ok(di("indietro") == "", "indietro"); ok(di("apri", "inesistente") is None, "quella che non c'è non si apre"); ok(di("cartella", "../fuori") is None, "niente nomi strani"); ok(di("ordina", "time") == "", "ordina"); foto(caso)
elif caso == "immagini":
    for x in ("avanti", "avanti", "ruota", "piu", "meno", "indietro"): ok(di(x) == "", x)
    foto(caso); ok(di("tutte") == "" and di("ruota") is None, "dalla griglia non si ruota")
else:
    if caso == "scrivi":
        for c, d in (("stile", "Title"), ("scrivi", "Relazione annuale")): ok(di(c, d) == "", c)
        time.sleep(4); di("pagina")          # un paragrafo nuovo
        for c, d in (("stile", "Text body"), ("scrivi", "Quest'anno è andata"), ("grassetto", ""), ("scrivi", "molto bene"), ("grassetto", ""), ("tabella", "4 3")): ok(di(c, d) == "", c)
    elif caso == "fogli":
        for c, d in (("metti", "B3\t25"), ("metti", "B4\t17,5"), ("cella", "B5"), ("somma", ""), ("metti", "A3\ttotale"), ("foglio", "")): ok(di(c, d, .6) == "", c)
        time.sleep(3)
    else:
        for c, d in (("nuova", ""), ("nuova", ""), ("prima", ""), ("proietta", "")): ok(di(c, d, 1.5 if c != "nuova" else 4) == "", c)
        foto("proietta"); ok(di("dopo") == "" and di("ferma") == "", "avanti e ferma")
    time.sleep(5); foto(caso); f = glob.glob(H + "/Documenti/*.*"); ok(len(f) == 1, "si è salvato da solo", f)
    if f and caso == "scrivi":
        import docx; d = docx.Document(f[0]); t = [(x.style.name, x.text) for x in d.paragraphs]; ok(t[0] == ("Title", "Relazione annuale"), "titolo", t); ok(any("Quest'anno è andata molto bene" in x[1] for x in t), "testo, con lo spazio in mezzo", t)
        ok(any(r.bold and "molto bene" in r.text for x in d.paragraphs for r in x.runs), "grassetto"); ok(len(d.tables) == 1 and (len(d.tables[0].rows), len(d.tables[0].columns)) == (3, 4), "tabella 3 per 4")
    if f and caso == "fogli":
        import openpyxl; w = openpyxl.load_workbook(f[0]); s = w.worksheets[0]; ok(s["B3"].value == 25 and s["A3"].value == "totale", "celle", [[c.value for c in r] for r in s.iter_rows()]); ok(len(w.worksheets) == 2, "foglio nuovo", w.sheetnames); ok(s["B4"].value == 17.5 and s["B5"].value == "=SUM(B3:B4)", "somma", (s["B4"].value, s["B5"].value))
    if f and caso == "presenta":
        import pptx; ok(len(pptx.Presentation(f[0]).slides) == 3, "diapositive", len(pptx.Presentation(f[0]).slides))
e = [x for x in open("/tmp/err").read().splitlines() if (".qml" in x or "Error" in x or "Traceback" in x) and "Conflicting properties" not in x]      # quello di Proiezione c'è da sempre
ok(not e, "nessun errore nell'interfaccia", e[:4]); p.terminate()
print("RISULTATO", caso, "MALE: " + ", ".join(male) if male else "tutto bene"); sys.stdout.flush(); os._exit(bool(male))
