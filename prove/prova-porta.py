"""Riportare i file da un altro computer (orbita-porta): una casa finta di Mac con dentro le trappole, in rete e da disco."""
import hashlib, importlib.machinery, importlib.util, json, os, re, signal, sqlite3, subprocess, sys, tempfile, time, unicodedata
B = sys.argv[1] if len(sys.argv) > 1 else "/bin-orbita/orbita-porta"; T = tempfile.mkdtemp(); M, C = T + "/vecchio", T + "/casa"; male = 0
def ok(n, v):
    global male; male += not v; print(("  BENE  " if v else "  MALE  ") + n)
def f(p, b=b"ciao", t=1700000000):
    p = os.path.join(M, p); os.makedirs(os.path.dirname(p), exist_ok=True); open(p, "wb").write(b); os.utime(p, (t, t)); return p
f("Desktop/uno.txt"); f("Desktop/" + unicodedata.normalize("NFD", "perché così.txt")); f("Desktop/Gioco.app/Contents/x"); f("Desktop/.DS_Store"); f("Documents/a/b/c/vuoto.txt", b""); f("Documents/.tesi.docx.icloud"); f("Documents/doppio.txt", b"dal backup")
f("Downloads/grande.bin", os.urandom(150 << 20)); [f(f"Downloads/tanti/{i}.txt", str(i).encode()) for i in range(4000)]; f("Library/segreto"); f(".ssh/id"); f("Progetti/x.py")
os.symlink("uno.txt", M + "/Desktop/link"); os.symlink("/etc/passwd", M + "/Desktop/fuori"); os.symlink("../../../x", M + "/Desktop/fuori2")
L = "Pictures/Foto.photoslibrary/"; U = ["%08d-0000-0000-0000-000000000000" % i for i in range(4)]; f(L + f"originals/0/{U[0]}.heic", b"H"); f(L + f"originals/0/{U[0]}_3.mov", b"M"); f(L + f"originals/0/{U[1]}.jpeg", b"J"); f(L + f"resources/derivatives/0/{U[2]}_1_102_o.jpeg", b"piccola"); os.makedirs(M + "/" + L + "database")
d = sqlite3.connect(M + "/" + L + "database/Photos.sqlite"); d.execute("create table ZASSET(ZFILENAME,ZDATECREATED,ZTRASHEDSTATE,ZADDITIONALATTRIBUTES)"); d.execute("create table ZADDITIONALASSETATTRIBUTES(Z_PK integer primary key,ZORIGINALFILENAME)")
for i, (e, q) in enumerate((("heic", 700000000), ("jpeg", 700000000), ("heic", 600000000), ("heic", 1))): d.execute("insert into ZASSET values(?,?,0,?)", (f"{U[i]}.{e}", q, i + 1)); d.execute("insert into ZADDITIONALASSETATTRIBUTES values(?,?)", (i + 1, "IMG_1.HEIC" if i < 2 else f"IMG_{i}.HEIC"))
d.commit(); d.close(); os.makedirs(C + "/Documenti"); open(C + "/Documenti/doppio.txt", "w").write("quello nuovo")
E = {**os.environ, "HOME": C, "XDG_RUNTIME_DIR": T, "ORBITA_PORTA": "47911"}
def r(*a, **k): return subprocess.run([sys.executable, B, *a], env={**E, **k}, capture_output=True, text=True)
srv = subprocess.Popen([sys.executable, "-u", B, "offri", M], env=E, stdout=subprocess.PIPE, text=True); cod = ""
for l in srv.stdout:
    m = re.fullmatch(r"\s+([A-Z2-9]{4} [A-Z2-9]{4})\n", l); cod = m[1] if m else cod
    if "smettere" in l: break
g = json.loads(r("guarda", "rete:127.0.0.1", ORBITA_CODICE=cod.lower()).stdout); q = {x["id"]: x["file"] for x in g["gruppi"]}
ok("il codice giusto apre, anche minuscolo", g["stato"] == "ok"); ok("gruppi giusti: " + str(q), q == {"DESKTOP": 3, "DOCUMENTS": 2, "DOWNLOAD": 4001, "foto": 3, "anteprime": 1, "altro": 1, "programmi": 1}); ok("conta icloud, foto perse e collegamenti che escono", (g["note"]["icloud"], g["note"]["perse"], g["note"]["link"]) == (1, 1, 2))
ok("codice sbagliato rifiutato", json.loads(r("guarda", "rete:127.0.0.1", ORBITA_CODICE="AAAABBBB").stdout)["stato"] == "codice")
k = subprocess.run(["openssl", "s_client", "-quiet", "-connect", "127.0.0.1:47911"], input="GET /elenco HTTP/1.0\r\n\r\n", capture_output=True, text=True, timeout=20).stdout; ok("senza codice non dà niente", "403" in k and "uno.txt" not in k)
G = "DESKTOP,DOCUMENTS,DOWNLOAD,foto,anteprime,altro"; p = subprocess.Popen([sys.executable, B, "copia", "rete:127.0.0.1", G], env={**E, "ORBITA_CODICE": cod}); time.sleep(.2)
for _ in range(400):
    s = json.loads(r("stato").stdout)
    if s.get("fatti", 0) > 300: break
    time.sleep(.01)
p.send_signal(signal.SIGKILL); p.wait(); ok("ucciso a metà: lo stato lo dice", json.loads(r("stato").stdout).get("perche") == "interrotto")
t = time.time(); r("copia", "rete:127.0.0.1", G, ORBITA_CODICE=cod); s = json.loads(r("stato").stdout); print("   ", s, round(time.time() - t, 1), "s"); ok("riprende e finisce", s["fase"] == "fatto" and s["gia"] > 300 and s["no"] == 0)
h = lambda p: hashlib.sha256(open(p, "rb").read()).digest(); D = C + "/Scaricati/"; ok("file identici, con la loro data", h(D + "grande.bin") == h(M + "/Downloads/grande.bin") and all(open(D + f"tanti/{i}.txt").read() == str(i) for i in range(4000)) and int(os.stat(D + "grande.bin").st_mtime) == 1700000000)
ok("non sovrascrive", open(C + "/Documenti/doppio.txt").read() == "quello nuovo" and open(C + "/Documenti/doppio (dal backup).txt").read() == "dal backup"); ok("accenti composti", os.path.exists(C + "/Scrivania/" + unicodedata.normalize("NFC", "perché così.txt")))
ok("collegamenti: dentro sì, fuori no", os.readlink(C + "/Scrivania/link") == "uno.txt" and not os.path.lexists(C + "/Scrivania/fuori") and not os.path.lexists(C + "/Scrivania/fuori2")); i = C + "/Immagini/"
ok("foto con nome e anno veri", sorted(os.listdir(i + "Foto/2023")) == ["IMG_1 (live).mov", "IMG_1.heic", "IMG_1.jpeg"] and os.listdir(i + "Foto solo in anteprima/2020") == ["IMG_2.jpeg"]); ok("niente programmi, Library, nascosti, avanzi", not os.path.exists(C + "/Scrivania/Gioco.app") and not os.path.exists(C + "/Library") and not os.path.exists(C + "/.ssh") and not [x for _, _, z in os.walk(C) for x in z if x.startswith(".porta")])
ok("il foglio elenca cosa manca", "tesi.docx" in open(C + "/Documenti/File riportati dal backup.txt").read()); r("copia", M, G); s = json.loads(r("stato").stdout); ok("rifatto da disco: c'è già tutto", s["fatti"] == 0 and s["gia"] >= 4009); srv.kill()
os.environ.update(E); sp = importlib.util.spec_from_loader("porta", importlib.machinery.SourceFileLoader("porta", B)); x = importlib.util.module_from_spec(sp); sp.loader.exec_module(x); os.symlink("/tmp", C + "/Scrivania/tana"); cat = ["HOME/../evaso", "HOME/.bashrc", "DESKTOP/tana/evaso", "HOME//etc/evaso", "ALTRO/evaso", "DESKTOP/../../evaso"]
class Cattivo:
    nome = "x"
    def elenco(s): return {"altro": [[n, c, 1, 1, None] for n, c in enumerate(cat)]}, {"icloud": [], "perse": 0, "link": 0, "illeggibili": 0}
    def pacco(s, ids): return iter(())
x.apri = lambda _: Cattivo(); x.copia("x", ["altro"]); ok("un elenco cattivo non scrive fuori posto", x.leggi_stato()["no"] == len(cat) and not os.path.lexists("/tmp/evaso") and not os.path.lexists(C + "/.bashrc"))
subprocess.run(["rm", "-rf", "--", T]); print("RISULTATO porta", "tutto bene" if not male else f"{male} male"); sys.exit(bool(male))
