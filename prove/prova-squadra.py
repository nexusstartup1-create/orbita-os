# I cervelli online: chi risponde, chi si riposa, dove vanno le chiavi, cosa succede senza rete
import http.server, json, os, sys, threading, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/astro")); import nuvola as n
fa = {}; visti = []; male = 0
class H(http.server.BaseHTTPRequestHandler):
    def log_message(s, *_): pass
    def do_POST(s):
        c = json.loads(s.rfile.read(int(s.headers["content-length"]))); chi = s.path.split("/")[1]; visti.append((chi, c["model"], s.headers.get("authorization"), c))
        st, h, x = fa.get((chi, c["model"])) or fa.get(chi) or (200, {}, {"choices": [{"message": {"content": '{"ok":true}'}}]}); x = x(c) if callable(x) else x
        if isinstance(x, tuple): st, x = x
        b = json.dumps(x).encode(); s.send_response(st); [s.send_header(k, v) for k, v in h.items()]; s.send_header("content-length", str(len(b))); s.end_headers(); s.wfile.write(b)
w = http.server.ThreadingHTTPServer(("127.0.0.1", 0), H); threading.Thread(target=w.serve_forever, daemon=True).start()
gratis = {k: v[3] for k, v in n.SERVIZI.items()}
for k, v in list(n.SERVIZI.items()): n.SERVIZI[k] = (v[0], f"http://127.0.0.1:{w.server_port}/{k}", *v[2:])
def v(t, x):
    global male; print("  BENE " if x else "  MALE ", t); male += not x
def squadra(*k): visti.clear(); return n.Squadra({"acceso": True, "servizi": {x: {"chiave": "k-" + x} for x in k}})
S = {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"], "additionalProperties": False}
E = lambda m="": {"error": {"message": m}}
q = squadra(*n.SERVIZI); q.chiedi("s", "t", S); v("comincia da Groq", visti[0][:2] == ("groq", "openai/gpt-oss-120b") and q.ultimo == "Groq")
fa["groq"] = (429, {"retry-after": "120"}, E("Rate limit reached: requests per day (RPD)")); q.chiedi("s", "t", S); v("Groq ha finito: passa a un altro", q.ultimo == "SambaNova")
visti.clear(); q.chiedi("s", "t", S); v("e il modello finito non lo richiama", ("groq", "openai/gpt-oss-120b") not in [x[:2] for x in visti])
v("un giorno finito non dura due minuti", q.fermi[("groq", "openai/gpt-oss-120b")] - time.monotonic() > 800)
fa.clear(); fa["groq"] = (401, {}, E()); q = squadra("groq", "sambanova"); q.chiedi("s", "t", S); v("chiave sbagliata: lascia stare tutto il servizio", [x[0] for x in visti] == ["groq", "sambanova"])
v("ogni chiave va solo al suo servizio", all(x[2] == "Bearer k-" + x[0] for x in visti))
fa.clear(); q = squadra("openrouter"); fa["openrouter"] = (200, {}, {"error": {"code": 429, "message": "free-models-per-day"}})
try: q.chiedi("s", "t", S); v("errore dentro una risposta buona", False)
except n.Finiti as x: v("errore dentro una risposta buona", not x.rete and len(visti) == 1 and not q.liberi())
v("di OpenRouter solo modelli gratuiti", all(m.endswith(":free") or m == "openrouter/free" for m in gratis["openrouter"]))
fa.clear(); fa["sambanova"] = (200, {}, lambda c: (400, E("response_format json_schema not supported")) if "response_format" in c else (400, E("reasoning_effort unknown")) if "reasoning_effort" in c else (200, {"choices": [{"message": {"content": "<think>x</think>{\"ok\":true}"}}]}))
q = squadra("sambanova"); v("chi non conosce schemi risponde lo stesso", q.chiedi("s", "t", S) == '{"ok":true}'); k = len(visti); q.chiedi("s", "t", S); v("e la seconda volta va dritto", len(visti) == k + 1)
fa.clear(); q = squadra("groq", "openrouter"); q.chiedi("s", "t", S, "QUJD"); v("una fotografia va solo a chi vede", [x[1] for x in visti] == ["nvidia/nemotron-3.5-super-vl:free"]); v("senza chi vede non si offre", not squadra("groq").vede())
fa["groq"] = (404, {}, E()); q = squadra("groq")
try: q.chiedi("s", "t", S); v("modelli tolti dal servizio", False)
except n.Finiti as x: v("modelli tolti dal servizio: li prova tutti e lo dice", len(visti) == 3 and "modello" in x.args[0])
v("acceso senza chiavi, o spento con le chiavi: nessuno", not n.Squadra({"acceso": True, "servizi": {}}).posti and not n.Squadra({"acceso": False, "servizi": {"groq": {"chiave": "x"}}}).posti)
json.dump({"acceso": True, "tipo": "altro", "indirizzo": "http://192.168.1.10:11434", "modello": "m"}, open("/tmp/vecchia.json", "w")); v("la configurazione della 0.9.49 vale ancora", [p[0] for p in n.Squadra(n.leggi("/tmp/vecchia.json")).posti] == ["altro"])
v("tempi", n._secondi("2m59.5s") == 179.5 and abs(n._secondi("150ms") - .15) < 1e-9 and n._secondi("7") == 7)
w.shutdown(); w.server_close(); t = time.monotonic(); q = squadra("groq", "sambanova", "openrouter")
try: q.chiedi("s", "t", S); v("senza rete", False)
except n.Finiti as x: v("senza rete se ne accorge subito", x.rete and time.monotonic() - t < 3 and not q.liberi())
print("tutto bene" if not male else f"{male} male"); sys.exit(male > 0)
