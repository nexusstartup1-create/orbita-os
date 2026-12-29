"""Il telefono collegato: codice QR (letto da zbar, se c'è), accoppiamento, file nei due sensi, porte chiuse a chi non deve entrare."""
import http.client, json, os, re, shutil, subprocess, sys, tempfile, threading, time
B = "/bin-orbita/orbita-telefono"; C = tempfile.mkdtemp(); E = {**os.environ, "HOME": C, "ORBITA_PORTA_TEL": "47912"}; male = 0
def ok(n, v):
    global male; male += not v; print(("  BENE  " if v else "  MALE  ") + n)
if shutil.which("zbarimg"):
    for t in ("http://10.0.0.2:47800/c/AbC-123_xyz0", "ciao", "http://192.168.100.155:47800/c/AbC-123_xyz0", "x" * 62, "y" * 42, "z" * 26):
        r = subprocess.run([B, "qr", t], capture_output=True, text=True).stdout.split(); n = len(r) + 8; g = ["0" * n] * 4 + ["0000" + x + "0000" for x in r] + ["0" * n] * 4
        open(C + "/q.pgm", "wb").write(f"P5 {n * 6} {n * 6} 255\n".encode() + b"".join(bytes(255 * (c == "0") for c in x for _ in range(6)) * 6 for x in g)); z = subprocess.run(["zbarimg", "-q", "--raw", C + "/q.pgm"], capture_output=True, text=True).stdout.strip(); ok(f"QR da {len(t)} caratteri", z == t)
os.makedirs(C + "/bin"); open(C + "/rete", "w").write("casa"); open(C + "/bin/nmcli", "w").write(f"""#!/bin/sh\nr=$(cat {C}/rete)\ncase "$*" in *UUID,TYPE*) echo "$r:802-11-wireless";; *key-mgmt*) [ "$r" = bar ] || echo "802-11-wireless-security.key-mgmt:wpa-psk";; esac\n"""); os.chmod(C + "/bin/nmcli", 0o755); E["PATH"] = C + "/bin:" + E["PATH"]
def risponde():
    import socket
    try: socket.create_connection(("127.0.0.1", 47912), 1).close(); return True
    except OSError: return False
def scrivi(**k): p.stdin.write(json.dumps(k) + "\n"); p.stdin.flush()
p = subprocess.Popen([B, "servi"], env=E, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1); ev = []
threading.Thread(target=lambda: [ev.append(json.loads(l)) for l in p.stdout], daemon=True).start()
def ultimo(k, f=lambda e: True, t=8):
    fine = time.time() + t
    while time.time() < fine:
        x = [e for e in ev if e["ev"] == k and f(e)]
        if x: return x[-1]
        time.sleep(.05)
    return {}
def q(m, via, corpo=None, bis=None, **h):
    c = http.client.HTTPConnection("127.0.0.1", 47912, timeout=10); c.request(m, via, corpo, {**({"Cookie": bis} if bis else {}), "X-Orbita": "1", **{k.replace("_", "-"): v for k, v in h.items()}}); r = c.getresponse(); return r.status, r.read(), r
s = ultimo("stato"); ok("parte e dice lo stato", bool(s)); ok("senza telefoni la porta è chiusa", not risponde()); scrivi(aperto=True); time.sleep(1); ok("col pannello aperto risponde", risponde())
import importlib.machinery, importlib.util
cod = None
# il codice si legge dal QR: qui si prova tutto il giro, come farebbe il telefono
if shutil.which("zbarimg"):
    r = s["qr"]; n = len(r) + 8; g = ["0" * n] * 4 + ["0000" + x + "0000" for x in r] + ["0" * n] * 4; open(C + "/q.pgm", "wb").write(f"P5 {n * 6} {n * 6} 255\n".encode() + b"".join(bytes(255 * (c == "0") for c in x for _ in range(6)) * 6 for x in g))
    cod = subprocess.run(["zbarimg", "-q", "--raw", C + "/q.pgm"], capture_output=True, text=True).stdout.strip()
ok("codice inventato rifiutato", q("GET", "/c/inventato")[0] == 403); ok("senza codice niente lista, invio, testo", [q("GET", "/lista")[0], q("PUT", "/su?nome=a", b"x")[0], q("POST", "/testo", b"x")[0]] == [403] * 3)
via = "/c/" + cod.rsplit("/", 1)[1]; st, _, r = q("GET", via, User_Agent="iPhone"); bis = r.getheader("Set-Cookie").split(";")[0]; ok("il codice giusto collega", st == 303 and "HttpOnly" in r.getheader("Set-Cookie") and ultimo("collegato")["nome"] == "iPhone"); ok("lo stesso codice non vale due volte", q("GET", via)[0] == 403)
ok("un altro sito non può usarlo", q("GET", "/lista", bis=bis, Host="cattivo.com:47912")[0] == 403 and q("POST", "/testo", b"x", bis, X_Orbita="0")[0] == 403)
D = C + "/Scaricati/Dal telefono/"; g = os.urandom(30 << 20); ok("foto dal telefono", q("PUT", "/su?nome=IMG%201.heic&data=1700000000", g, bis)[0] == 200 and open(D + "IMG 1.heic", "rb").read() == g and int(os.stat(D + "IMG 1.heic").st_mtime) == 1700000000); q("PUT", "/su?nome=IMG%201.heic", b"altra", bis); ok("stesso nome: non sovrascrive", os.path.getsize(D + "IMG 1 2.heic") == 5)
q("PUT", "/su?nome=..%2F..%2F.bashrc", b"x", bis); q("PUT", "/su?nome=" + "%C3%A8" * 300 + ".jpg", b"x", bis); ok("nomi strani restano nella cartella", len(os.listdir(D)) == 4 and not os.path.exists(C + "/.bashrc")); ok("avvisa la scrivania", ultimo("arrivato", lambda e: e["nome"] == "IMG 1 2.heic") != {})
import socket
k = socket.create_connection(("127.0.0.1", 47912)); k.sendall(f"PUT /su?nome=mezzo HTTP/1.1\r\nHost: 127.0.0.1:47912\r\nCookie: {bis}\r\nX-Orbita: 1\r\nContent-Length: 1000\r\n\r\nabc".encode()); k.close(); time.sleep(.5); ok("invio interrotto: nessun avanzo", len(os.listdir(D)) == 4)
q("POST", "/testo", "ciao https://esempio.it è".encode(), bis); ok("testo dal telefono", ultimo("testo").get("testo") == "ciao https://esempio.it è")
open(C + "/relazione è.pdf", "wb").write(g[:9999]); p.stdin.write(json.dumps({"manda": [C + "/relazione è.pdf", "/etc", "/non/esiste"]}) + "\n" + json.dumps({"testo": "nota"}) + "\n"); p.stdin.flush(); ultimo("stato", lambda e: len(e["cose"]) == 2); l = json.loads(q("GET", "/lista", bis=bis)[1])["cose"]; ok("il telefono vede file e testo", [x.get("nome") or x["testo"] for x in l] == ["nota", "relazione è.pdf"] and "file" not in l[1])
i = l[1]["id"]; ok("lo scarica, anche a pezzi", q("GET", "/giu/" + i, bis=bis)[1] == g[:9999] and q("GET", "/giu/" + i, bis=bis, Range="bytes=100-199")[1] == g[100:200] and q("GET", "/giu/" + i)[0] == 403); ok("segnato come preso", any(c["preso"] for c in ultimo("stato", lambda e: any(c["preso"] for c in e["cose"]))["cose"]))
scrivi(aperto=False); time.sleep(1); ok("sulla rete di casa resta raggiungibile", risponde())
open(C + "/rete", "w").write("bar"); time.sleep(7); ok("su un'altra rete la porta si chiude da sola", not risponde() and ultimo("stato", lambda e: e["fuori"]).get("fuori") is True)
scrivi(aperto=True); time.sleep(1); ok("al bar risponde solo col pannello aperto", risponde()); scrivi(aperto=False); time.sleep(1); ok("e poi si richiude", not risponde()); ok("il bar non diventa di casa", "bar" not in open(C + "/.config/orbita/telefono-reti.json").read())
scrivi(fidati=1); time.sleep(1); ok("se lo chiede la persona sì", risponde()); open(C + "/rete", "w").write("casa"); time.sleep(6)
t = json.load(open(C + "/.config/orbita/telefoni.json")); ok("chiave non in chiaro, file privato", bis.split("=")[1] not in json.dumps(t) and os.stat(C + "/.config/orbita/telefoni.json").st_mode & 0o77 == 0); p.stdin.write(json.dumps({"dimentica": t[0]["id"]}) + "\n"); p.stdin.flush(); ultimo("stato", lambda e: ev and e is ev[-1] and not e["telefoni"]); ok("dimenticato: non entra più", q("GET", "/lista", bis=bis)[0] == 403)
p.stdin.close(); ok("si spegne con la scrivania", p.wait(5) is not None); shutil.rmtree(C); print("RISULTATO telefono", "tutto bene" if not male else f"{male} male"); sys.exit(bool(male))
