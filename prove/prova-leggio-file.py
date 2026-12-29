"""La bottega di Leggio, senza finestra: ogni PDF che scrive si riapre con qpdf --check, pdftotext e pdfinfo.   python3 -B prove/prova-leggio-file.py   (serve PySide6, pikepdf, poppler, qpdf)"""
import json, os, re, unicodedata, shutil, subprocess, sys, tempfile, time
Q = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(Q, "../config/includes.chroot/usr/lib/orbita/app"); D = tempfile.mkdtemp(); J = lambda n: os.path.join(D, n); male = 0
subprocess.run([sys.executable, "-B", Q + "/pdf-finti.py", D], check=True, stdout=subprocess.DEVNULL); L = J("lavoro"); os.mkdir(L)
import pikepdf
def ok(t, c, extra=""):
    global male; male += not c; print(("  BENE  " if c else "  MALE  ") + t + ("" if c else f"   {str(extra)[:600]}"), flush=True)
B = subprocess.Popen([sys.executable, "-I", "-B", A + "/leggio/bottega.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env={**os.environ, "PARLA": "1"})
def chiedi(cosa, **k): B.stdin.write(json.dumps({"cosa": cosa, **k}) + "\n"); B.stdin.flush(); return json.loads(B.stdout.readline())
def sh(*c): r = subprocess.run(c, capture_output=True, text=True); return r.returncode, r.stdout, r.stderr
def testo(f, n=None, *x): return sh("pdftotext", "-layout", *(["-f", str(n), "-l", str(n)] if n else []), *x, f, "-")[1]
def sano(f, *x): r = sh("qpdf", "--check", *x, f); return r[0] == 0, r[1] + r[2]
def crudo(f):
    """tutto il file, aperto e scompattato: qui dentro si cerca quello che non deve esserci più"""
    g = J("crudo.pdf"); sh("qpdf", "--qdf", "--object-streams=disable", "--stream-data=uncompress", f, g); return open(g, "rb").read()
def fai(nome, sorg, pagine, **k): f = J(nome); r = chiedi("componi", sorgenti=[J(x) for x in sorg], pagine=pagine, cartella=L, esci=f, **k); return f, r
def P(n, s=0, g=0, segni=()): return {"s": s, "n": n, "g": g, "segni": list(segni)}

t0 = time.time(); r = chiedi("apri", file=J("lungo.pdf"), base=L); t1 = time.time() - t0
ok(f"apre 500 pagine in {t1:.2f} s", r["ok"] and len(r["pagine"]) == 500 and t1 < 2, r); ok("indice con i rami", len(r["indice"]) == 22 and r["indice"][1] == {"t": "Un dettaglio", "p": 3, "y": -1, "liv": 1}, r["indice"][:3])
ok("collegamenti: interno, esterno; quello che lancia un programma non c'è", [(x[2], x[3]) for x in r["link"]] == [("", 9), ("https://example.org/regolamento", -1)], r["link"])
for n, w in (("tagliato.pdf", None), ("rumore.pdf", "rotto"), ("vuoto.pdf", "rotto"), ("finto.pdf", "rotto"), ("non-c-è.pdf", "rotto")): r = chiedi("apri", file=J(n)); ok(f"{n}: {'si ripara o si spiega' if w is None else 'si spiega'}", r["ok"] or r["perche"] in ("rotto", "vuoto") if w is None else r.get("perche") == w, r)
r = chiedi("apri", file=J("enorme.pdf")); ok("pagine di misura assurda", r["ok"] and len(r["pagine"]) == 3, r)
r = chiedi("apri", file=J("protetto.pdf"), base=L); ok("protetto: chiede la password", r.get("perche") == "password"); r = chiedi("apri", file=J("protetto.pdf"), password="sbagliata", base=L); ok("password sbagliata: la richiede", r.get("perche") == "password")
r = chiedi("apri", file=J("protetto.pdf"), password="aprimi-1", base=L); ok("password per leggere: si legge ma non si cambia né si copia", r["ok"] and not r["modifica"] and not r["copia"] and "Capitolo 1" in testo(r["base"]), r); ok("la copia in chiaro la legge solo il padrone", oct(os.stat(r["base"]).st_mode)[-3:] == "600")
r = chiedi("apri", file=J("protetto.pdf"), password="padrone-1", base=L); ok("password del proprietario: si può tutto", r["ok"] and r["modifica"] and r["copia"], r); r = chiedi("apri", file=J("bloccato.pdf"), base=L); ok("bloccato senza password: solo lettura", r["ok"] and not r["modifica"], r)

# pagine
f, r = fai("ordine.pdf", ["lungo.pdf"], [P(2), P(0, g=90), P(9)]); t = testo(f); s = sano(f); ok("riordina, ruota, toglie: file sano", r["ok"] and s[0], (r, s)); ok("l'ordine è quello", re.findall(r"Capitolo (\d+)", t) == ["3", "1", "10"], re.findall(r"Capitolo (\d+)", t))
ok("ruotata", "Rot:             90" in re.sub(r"Page +2 rot: +", "Rot:             ", sh("pdfinfo", "-f", "2", "-l", "2", f)[1]), sh("pdfinfo", "-f", "2", "-l", "2", f)[1]); c = crudo(f); ok("le pagine tolte non restano nel file", os.path.getsize(f) < 90000 and c.count(b"/Type /Page\n") == 3, (os.path.getsize(f), c.count(b"/Type /Page\n")))
with pikepdf.open(f) as z:
    with z.open_outline() as o: v = [x.title for x in o.root]
ok("l'indice tiene solo quello che c'è ancora", v == ["Parte 1"], v)
f, r = fai("uguale.pdf", ["lungo.pdf"], [P(i) for i in range(500)]); ok("500 pagine intatte: indice e collegamenti restano", r["ok"] and len(chiedi("apri", file=f)["indice"]) == 22 and sano(f)[0], r)
k = chiedi("foto", file=J("foto.jpg"), esci=J("p1.pdf")); k2 = chiedi("foto", file=J("alta.png"), esci=J("p2.pdf")); f, r = fai("unito.pdf", ["breve.pdf", "p1.pdf", "modulo.pdf", "p2.pdf"], [P(0), P(0, 1), P(0, 2), P(1), P(1, 2), P(0, 3)], moduli={"2|nome": "Zoë Čapek 山田"}); t = testo(f)
ok("unisce PDF e immagini", r["ok"] and sano(f)[0] and "Pages:           6" in sh("pdfinfo", f)[1] and "Domanda di iscrizione" in t, r); a = chiedi("apri", file=f); ok("il modulo unito resta compilabile e compilato", len(a["campi"]) == 9 and "Zoë Čapek 山田" in unicodedata.normalize("NFKC", t), (len(a["campi"]), t[-900:]))
f, r = fai("doppio.pdf", ["modulo.pdf", "modulo.pdf"], [P(0), P(0, 1)], moduli={"0|nome": "Anna", "1|nome": "Bruno"}); a = chiedi("apri", file=f); v = {x["nome"]: x["v"] for x in a["campi"]}; ok("due moduli uguali: i nomi non si confondono", v.get("nome") == "Anna" and v.get("nome 2") == "Bruno" and sano(f)[0], v); ok("il campo della pagina lasciata fuori è sparito", b"4321" not in crudo(f))
f, r = fai("estratta.pdf", ["modulo.pdf"], [P(0)], solo=True); ok("estrarre una pagina non porta via i dati delle altre", r["ok"] and b"4321" not in crudo(f) and sano(f)[0], r); ok("si parte dai file originali, che non cambiano", "STIPENDIO" in testo(J("modulo.pdf")))

# segni: girano con la pagina, si rileggono uguali
SEG = [{"k": "evidenzia", "c": "#FFC928", "rr": [[60, 100, 200, 14], [60, 116, 120, 14]]}, {"k": "sottolinea", "c": "#1F7CF0", "rr": [[60, 140, 200, 14]]}, {"k": "barra", "c": "#EC4C4C", "rr": [[60, 160, 200, 14]]}, {"k": "nota", "c": "#FF7A1A", "x": 300, "y": 100, "t": "Da rivedere, però è bella ✓"},
       {"k": "penna", "c": "#19B36B", "s": 3, "pts": [[300, 200], [330, 240], [360, 200], [390, 240]]}, {"k": "testo", "c": "#101828", "x": 100, "y": 300, "w": 160, "h": 42, "g": 0, "s": 15, "t": "Città di Łódź\nseconda riga"}, {"k": "freccia", "c": "#EC4C4C", "s": 2.5, "pts": [[100, 400], [250, 450]]}]
def firma_():
    from PySide6.QtGui import QImage, QPainter, QPen, QColor; from PySide6.QtCore import QPointF
    i = QImage(400, 160, QImage.Format.Format_ARGB32); i.fill(0); p = QPainter(i); p.setPen(QPen(QColor("#14286A"), 8)); p.drawPolyline([QPointF(20 + x * 12, 80 + 50 * ((x * 7) % 5 - 2) / 2) for x in range(30)]); p.end(); i.save(L + "/firma.png")
firma_(); SEG.append({"k": "firma", "c": "#101828", "x": 300, "y": 300, "w": 150, "h": 60, "g": 0, "f": "firma.png"})
for n in range(4):
    f, r = fai(f"segni{n}.pdf", ["girato.pdf"], [P(i, segni=SEG if i == n else ()) for i in range(4)]); a = chiedi("apri", file=f, base=L); v = a.get("segni", {}).get(str(n), []); s = sano(f)
    dif = max((abs(p - q) for x, y in zip(SEG, v) for p, q in zip([z for k in ("rr", "pts") for h in x.get(k, []) for z in h] + [x.get("x", 0), x.get("y", 0), x.get("w", 0) if x["k"] != "nota" else 0], [z for k in ("rr", "pts") for h in y.get(k, []) for z in h] + [y.get("x", 0), y.get("y", 0), y.get("w", 0) if y["k"] != "nota" else 0])), default=99)
    ok(f"8 segni su una pagina girata di {n * 90}°: annotazioni vere, rilette al loro posto (scarto {dif:.2f} pt)", s[0] and [x["k"] for x in v] == [x["k"] for x in SEG] and dif < .1 and v[3]["t"] == SEG[3]["t"] and v[5]["t"] == SEG[5]["t"], (r, s, v)); ok("  il testo scritto si legge con pdftotext", "Łódź" in testo(f), testo(f, n + 1)[:300]); ok("  la base di lavoro non ha i segni due volte", "Łódź" not in testo(a["base"]))
with pikepdf.open(J("segni0.pdf")) as z: ok("tipi di annotazione standard", [str(x.Subtype) for x in z.pages[0].Annots] == ["/Highlight", "/Underline", "/StrikeOut", "/Text", "/Ink", "/FreeText", "/Line", "/Stamp"])

# moduli
f, r = fai("compilato.pdf", ["modulo.pdf"], [P(0), P(1)], moduli={"0|nome": "Lucía Muñoz", "0|note": "prima riga\nseconda riga molto lunga che deve andare a capo da sola perché non ci sta tutta", "0|accetto": "Si", "0|corso": "s", "0|turno": "P", "0|codice": "AB12"}); t = testo(f); a = {(x["nome"], x.get("on", "")): x["v"] for x in chiedi("apri", file=f)["campi"]}
ok("modulo compilato: valori nel file", r["ok"] and sano(f)[0] and a[("nome", "")] == "Lucía Muñoz" and a[("accetto", "Si")] == "Si" and a[("turno", "P")] == "P" and a[("corso", "")] == "s", (r, a)); ok("modulo compilato: si legge anche negli altri programmi", "Lucía Muñoz" in t and "Scherma" in t and "seconda riga" in t, t)
with pikepdf.open(f) as z: ok("caselle accese quelle giuste", [str(x.AS) for x in z.pages[0].Annots if "/AS" in x] == ["/Si", "/Off", "/P"])

# nascondere davvero
SEGRETI = [b"RSSMRA80A01H501U", b"0461", b"Mario Rossi", b"STIPENDIO", b"4321"]; pp = re.findall(r'<word xMin="([\d.]+)" yMin="([\d.]+)" xMax="([\d.]+)" yMax="([\d.]+)">(.*?)</word>', sh("pdftotext", "-bbox", "-f", "1", "-l", "1", J("breve.pdf"), "-")[1]); w = [x for x in pp if x[4] in ("RSSMRA80A01H501U", "Mario", "Rossi,", "telefono", "0461", "555123")]
box = {"k": "nascondi", "x": float(w[0][0]), "y": float(w[0][1]), "w": max(float(x[2]) for x in w) - float(w[0][0]), "h": float(w[0][3]) - float(w[0][1])}
f, r = fai("nascosto.pdf", ["breve.pdf"], [P(0, segni=[box, SEG[5]]), P(1), P(2), P(3)]); c = crudo(f); ok("nasconde: il file è sano e lo dice", r["ok"] and r.get("coperte") == 1 and sano(f)[0], r); ok("pdftotext sulla pagina coperta: niente", testo(f, 1).strip() == "", testo(f, 1)); ok("le altre pagine hanno ancora il loro testo", all(f"Capitolo {i}" in testo(f, i) for i in (2, 3, 4)))
ok("nel file scompattato il segreto non c'è, nemmeno nelle proprietà", not any(s in c or s.decode().encode("utf-16-be") in c for s in SEGRETI), [s for s in SEGRETI if s in c]); ok("e prima c'era", "RSSMRA80A01H501U" in testo(J("breve.pdf")))
sh("pdftoppm", "-r", "72", "-f", "1", "-l", "1", "-singlefile", f, J("n")); from PySide6.QtGui import QImage; i = QImage(J("n.ppm")); ok("il riquadro è nero dov'era il testo, e il resto si vede", i.pixelColor(int(box["x"] + box["w"] / 2), int(box["y"] + box["h"] / 2)).lightness() < 12 and any(i.pixelColor(x, 24 + y).lightness() < 120 for x in range(0, 120) for y in range(20)))
for n in range(4):
    g = 90 * n; w = [x for x in re.findall(r'<word xMin="([-\d.]+)" yMin="([-\d.]+)" xMax="([-\d.]+)" yMax="([-\d.]+)">(.*?)</word>', sh("pdftotext", "-bbox", "-cropbox", "-f", str(n + 1), "-l", str(n + 1), J("girato.pdf"), "-")[1]) if x[4] == "Segnalibro"][0]; b = {"k": "nascondi", "x": float(w[0]), "y": float(w[1]), "w": float(w[2]) - float(w[0]), "h": float(w[3]) - float(w[1])}
    f, r = fai("ng.pdf", ["girato.pdf"], [P(i, g=g if i == n else 0, segni=[b] if i == n else ()) for i in range(4)]); ok(f"pagina {n * 90}° girata ancora di {g}°: copre la parola giusta", r.get("coperte") == 1 and any(x["t"].endswith("egnalibro") and n + 1 not in x["pagine"] and len(x["pagine"]) == 3 for x in r["altrove"]) and not testo(f, n + 1).strip(), r)
f, r = fai("nmod.pdf", ["modulo.pdf"], [P(0), P(1, segni=[{"k": "nascondi", "x": 60, "y": 110, "w": 250, "h": 40}])]); c = crudo(f); ok("nasconde un campo compilato: sparisce anche dal modulo", r["ok"] and b"4321" not in c and "4321".encode("utf-16-be") not in c and b"riservato" not in c and len(chiedi("apri", file=f)["campi"]) == 8, r)
f, r = fai("nris.pdf", ["pesante.pdf"], [P(0, segni=[{"k": "nascondi", "x": 100, "y": 150, "w": 200, "h": 150}]), P(1)])
with pikepdf.open(f) as z: ok("la foto coperta non resta fra le risorse dell'altra pagina", r["ok"] and sorted(z.pages[1].obj.Resources.XObject.keys()) == ["/B"] and sum(1 for o in z.objects if isinstance(o, pikepdf.Stream) and o.get("/Subtype") == "/Image") == 2, list(z.pages[1].obj.Resources.XObject.keys()))

# peso e password
a = os.path.getsize(J("unito.pdf")); f, r = fai("leggero.pdf", ["unito.pdf"], [P(i) for i in range(6)], leggero="medio"); ok(f"più leggero: da {a // 1000} a {r.get('peso', 0) // 1000} kB", r["ok"] and r["peso"] < a * .5 and sano(f)[0] and "Domanda" in testo(f), r)
f, r = fai("chiuso.pdf", ["breve.pdf"], [P(i) for i in range(4)], cifra={"padrone": "Pàss wörd-9", "apre": "Pàss wörd-9"}); ok("mette la password", r["ok"] and sh("pdfinfo", f)[0] != 0 and chiedi("apri", file=f).get("perche") == "password" and chiedi("apri", file=f, password="Pàss wörd-9", base=L)["modifica"], r); ok("cifrato con AES a 256 bit", "AESv3" in sh("qpdf", "--show-encryption", "--password=Pàss wörd-9", f)[1], sh("qpdf", "--show-encryption", "--password=Pàss wörd-9", f))
x = chiedi("apri", file=f, password="Pàss wörd-9", base=L)["base"]; shutil.copy(x, J("base.pdf")); f, r = fai("aperto.pdf", ["base.pdf"], [P(i) for i in range(4)]); ok("toglie la password", r["ok"] and "Encrypted:       no" in sh("pdfinfo", f)[1])
f, r = fai("tiene.pdf", ["protetto.pdf"], [P(1, segni=SEG), P(0)], chiave="padrone-1"); ok("un file protetto cambiato tiene tutte e due le password e i divieti", r["ok"] and chiedi("apri", file=f).get("perche") == "password" and not chiedi("apri", file=f, password="aprimi-1", base=L)["modifica"] and len(chiedi("apri", file=f, password="padrone-1", base=L)["segni"]["0"]) == 8, r)
f, r = fai("tiene2.pdf", ["tiene.pdf"], [P(0), P(1)], chiave="padrone-1"); ok("  e i segni non si raddoppiano", r["ok"] and not chiedi("apri", file=f, password="padrone-1", base=L)["segni"], r)
r = chiedi("componi", sorgenti=[J("breve.pdf")], pagine=[P(0)], cartella=L, esci="/proc/niente.pdf"); ok("dove non si può scrivere lo dice", not r["ok"], r)
B.stdin.close(); B.wait(5); print("\nTUTTO BENE" if not male else f"\n{male} COSE NON VANNO"); os.environ.get("TIENI") and shutil.copytree(D, os.environ["TIENI"], dirs_exist_ok=True); sys.exit(bool(male))
