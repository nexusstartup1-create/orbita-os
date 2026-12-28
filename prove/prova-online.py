# Cervelli online e memoria nelle Impostazioni: dove finisce la chiave, e che non torni mai allo schermo
import http.server, json, os, stat, sys, threading
sys.path[:0] = ["/usr/lib/orbita/app", "/usr/lib/orbita"]; import sistema as s
buona = "segreta-buona-1"; visti = []; acceso_orbita = [False]; male = 0; vera = s.di_astro
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self): b = json.dumps({"acceso": acceso_orbita[0]}).encode(); self.send_response(200); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        self.rfile.read(int(self.headers["content-length"])); k = self.headers.get("authorization", ""); visti.append((self.path, k)); st = 429 if "piena" in k else 200 if k == "Bearer " + buona else 401
        b = json.dumps({"choices": [{"message": {"content": '{"ok":true}'}}]} if st == 200 else {"error": {"message": "no"}}).encode(); self.send_response(st); self.send_header("content-length", str(len(b))); self.end_headers(); self.wfile.write(b)
w = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=w.serve_forever, daemon=True).start()
def finta(nome):
    n = vera(nome)
    if nome == "nuvola":
        n.ORBITA = f"http://127.0.0.1:{w.server_port}/astro"
        for k, v in list(n.SERVIZI.items()): n.SERVIZI[k] = (v[0], f"http://127.0.0.1:{w.server_port}/{k}", *v[2:])
    return n
s.di_astro = finta
def v(t, x):
    global male; print("  BENE " if x else "  MALE ", t); male += not x
o = s.online_ora
v("all'inizio è spento e guardare non crea niente", o() == {"acceso": False, "ci": []} and not s.ricordi_ora()["fatti"] and not os.path.exists(s.ONLINE) and not os.path.exists(s.RICORDI))
e = s.a_voce("online-chiave", "groq", "sbagliata-1"); v("chiave sbagliata: lo dice e non la salva", "Groq" in e and not e.startswith("ok:") and not os.path.exists(s.ONLINE)); print("     ", e)
e = s.a_voce("online-chiave", "groq", " " + buona + " "); v("chiave giusta: acceso", e.startswith("ok:") and o() == {"acceso": True, "ci": ["groq"]}); print("     ", e)
e = s.a_voce("online-chiave", "sambanova", "chiave-piena"); v("buona ma con le richieste finite: la tiene e lo dice", e.startswith("ok:") and "sambanova" in o()["ci"]); print("     ", e)
v("il file lo legge solo la persona", stat.S_IMODE(os.stat(s.ONLINE).st_mode) == 0o600); v("le chiavi non tornano allo schermo", buona not in json.dumps(s.p_voce(), default=str))
s.a_voce("online", False); v("si spegne senza perdere le chiavi", o() == {"acceso": False, "ci": ["groq", "sambanova"]}); s.a_voce("online", True)
s.a_voce("online-via", "groq"); v("togliere una chiave la cancella dal file", buona not in open(s.ONLINE).read() and o()["acceso"]); s.a_voce("online-via", "sambanova"); v("tolta l'ultima non resta niente", not os.path.exists(s.ONLINE))
e = s.a_voce("online-orbita", True); v("il cervello di Orbita spento: lo dice e non resta niente", "spento" in e and not os.path.exists(s.ONLINE)); acceso_orbita[0] = True
s.a_voce("online-orbita", True); n = json.load(open(s.ONLINE))["servizi"]["orbita"]; v("acceso: un numero a caso, nessuna chiave", o() == {"acceso": True, "ci": ["orbita"]} and len(n["chiave"]) == 32); s.a_voce("online-orbita", False); v("spento: sparisce il numero", not os.path.exists(s.ONLINE))
s.a_voce("mente", True); v("Astro legge le pagine solo se lo dici", s.ricordi_ora()["pagine"]); s.a_voce("mente", False); v("e smette", not s.ricordi_ora()["pagine"])
s.a_voce("ricorda", "Sono vegetariano"); x = s.ricordi_ora(); v("aggiungere un ricordo", [f["testo"] for f in x["fatti"]] == ["Sono vegetariano"]); v("una password no", bool(s.a_voce("ricorda", "la password è pippo")))
s.a_voce("memoria", False); v("si spegne", not s.ricordi_ora()["acceso"]); s.a_voce("memoria", True); v("e si riaccende", s.ricordi_ora()["acceso"])
s.a_voce("dimentica", x["fatti"][0]["id"]); v("se ne toglie uno", not s.ricordi_ora()["fatti"]); s.a_voce("ricorda", "uno due"); s.a_voce("dimentica-tutto"); v("dimentica tutto", not s.ricordi_ora()["fatti"])
print("tutto bene" if not male else f"{male} male"); sys.exit(male > 0)
