"""Gli ordini della voce dentro Cometa vera, su pagine finte.   xvfb: python3 prove/prova-cometa-voce.py [FOTO]"""
import glob, http.server, json, os, socket, subprocess, sys, threading, time
Q = os.path.dirname(os.path.abspath(__file__)); H = "/tmp/casa"; R = "/tmp/run"; visti = []; male = 0
os.makedirs(R, mode=0o700, exist_ok=True); os.environ.update(XDG_RUNTIME_DIR=R, HOME=H, QTWEBENGINE_DISABLE_SANDBOX="1", QTWEBENGINE_CHROMIUM_FLAGS="--no-sandbox --disable-gpu")
T = "<meta charset=utf-8><title>%s</title><body style='font:20px sans-serif'>"
PAG = {"/": T % "Ricerca" + "<main><h2><a href='/uno'>Ricette veloci</a></h2><p>ciao ciao<h2><a href='/due'>Pasta al forno</a></h2><h2><a href='/tre'>Torta di mele</a></h2><a href='/accedi' style='display:none'>Accedi</a><button onclick=\"location='/accedi'\">Accedi</button><a href='/lunga'>Leggi tutte le notizie di oggi</a></main>",
       "/video": T % "Video" + "<video id=v width=300 height=200 loop muted></video><script>const c=document.createElement('canvas');c.getContext('2d');v.srcObject=c.captureStream(5);v.onplay=()=>fetch('/PLAY');v.onpause=()=>fetch('/PAUSA')</script>"}
PAG["/cerca?q=torte%20buone"] = T % "Cerca" + "<main>" + "".join(f"<article><h2><a href='http://localhost:{n}/x'>Pasticceria {n}</a></h2><p>Le torte di {n}</p></article>" for n in (1, 2, 3)) + "<h2><a href='/interna'>Impostazioni</a></h2><h2><a href='http://localhost:1/x'>Doppione</a></h2></main>"
class S(http.server.BaseHTTPRequestHandler):
    def do_GET(s):
        visti.append(s.path); time.sleep(1.2 if s.path == "/lenta" else 0); b = PAG.get("/" if s.path == "/lenta" else s.path, T % s.path + s.path).encode(); s.send_response(200); s.send_header("Content-Type", "text/html"); s.end_headers(); s.wfile.write(b)
    def log_message(s, *a): pass
w = http.server.ThreadingHTTPServer(("127.0.0.1", 0), S); threading.Thread(target=w.serve_forever, daemon=True).start(); U = f"http://127.0.0.1:{w.server_port}"
def ok(c, n, x=""):
    global male; male += not c; print("ok   " if c else "MALE ", n, "" if c else x)
C = ["python3", "-I", Q + "/../config/includes.chroot/usr/lib/cometa/cometa.py"]
def apri(u): subprocess.run(C + [U + u], timeout=30, stderr=subprocess.DEVNULL); time.sleep(.3)
def di(cosa, d=""):
    with socket.socket(socket.AF_UNIX) as c:
        c.settimeout(14); c.connect(glob.glob(R + "/orbita-ordini/cometa.*")[0]); c.sendall(json.dumps([cosa, d]).encode() + b"\n"); b = b""
        while not b.endswith(b"\n") and (k := c.recv(4096)): b += k
        return json.loads(b)
def arriva(p, t=5):
    f = time.time() + t
    while time.time() < f and p not in visti: time.sleep(.05)
    return p in visti
e = open("/tmp/err", "w"); P = subprocess.Popen(C + [U + "/"], stderr=e, stdout=e)
for _ in range(200):
    if glob.glob(R + "/orbita-ordini/cometa.*"): break
    time.sleep(.1)
r = di("clicca", "accedi"); ok(r == "Accedi" and arriva("/accedi"), "clicca su Accedi", (r, visti))
apri("/lenta"); r = di("risultato", "2"); ok(r == "Pasta al forno" and arriva("/due"), "secondo risultato, aspettando la pagina", (r, visti))
apri("/"); r = di("clicca", "le notizie di oggi"); ok(arriva("/lunga"), "un pezzo della scritta", (r, visti))
apri("/"); r = di("clicca", "torta di mela"); ok(arriva("/tre"), "sentita quasi giusta", (r, visti))
apri("/"); n = len(visti); r = di("clicca", "compra adesso"); ok(r is None and len(visti) == n, "se non c'è non tocca niente", (r, visti[n:]))
r = di("risultato", "9"); ok(r is None, "nono risultato: non c'è", r)
apri("/cerca?q=torte%20buone"); r = di("elenca", "Torte  buone"); v = json.loads(r or "[]"); ok([x[0] for x in v] == ["Pasticceria 1", "Pasticceria 2", "Pasticceria 3"] and v[1][1] == "http://localhost:2/x" and "Le torte di 2" in v[1][2], "elenca i risultati della ricerca giusta", r)
r = di("elenca", "un'altra cosa"); ok(r is None, "ma non quelli di un'altra", r); apri("/")
r = di("trova", "ciao"); ok(r == "", "cerca nella pagina", r)
if len(sys.argv) > 1:
    time.sleep(1); from PIL import ImageGrab; ImageGrab.grab(xdisplay=os.environ["DISPLAY"]).save(sys.argv[1] + "/cometa-voce.png")
apri("/video"); r = di("video", "vai"); ok(r == "" and arriva("/PLAY"), "fa partire il video", (r, visti[-3:])); r = di("video", "pausa"); ok(r == "" and arriva("/PAUSA"), "lo ferma", (r, visti[-3:]))
r = di("formatta", ""); ok(r is None, "un ordine che non esiste", r)
P.terminate(); P.wait(10); x = [l for l in open("/tmp/err") if not l.startswith("js:") and (".qml" in l or "Traceback" in l or "Error" in l)]; ok(not x, "nessun errore", x[:5]); print("Risultato:", male, "male"); sys.exit(bool(male))
