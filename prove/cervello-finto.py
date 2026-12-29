"""Un cervello che segue un copione, al posto del modello: /tmp/copione ha un passo per riga {"azione", "testo", "cerca": nome della cosa da premere}. Annota quello che ha letto"""
import http.server, json, re
class S(http.server.BaseHTTPRequestHandler):
    def log_message(s, *_): pass
    def do_POST(s):
        q = json.loads(s.rfile.read(int(s.headers["Content-Length"]))); u = q["messages"][-1]["content"]; u = u if isinstance(u, str) else u[0]["text"]
        c = ((q.get("response_format") or {}).get("json_schema") or {}).get("schema", {}).get("properties", {})
        if c and "azione" not in c:                                   # il piano, il controllo e l'interpretazione: /tmp/piano, /tmp/controllo e /tmp/capito, o niente di speciale
            f, x = ("piano", {"vuole": "", "passi": ["fare il compito"], "finito_quando": "", "domanda": ""}) if "passi" in c else ("controllo", {"finito": True, "manca": "", "risposta": ""}) if "finito" in c else ("capito", {"vuole": "", "ordine": "", "compito": "", "risposta": "Non lo so.", "ricorda": ""})
            open("/tmp/letto-" + f, "a").write(q["messages"][0]["content"] + "\n" + u + "\n=====\n")
            try: v = open("/tmp/" + f).read().strip().split("\n"); x = {**x, **json.loads(v[0])}; open("/tmp/" + f, "w").write("\n".join(v[1:]))
            except (OSError, ValueError): pass
            b = json.dumps({"choices": [{"message": {"content": json.dumps(x)}}]}).encode(); s.send_response(200); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b); return
        open("/tmp/letto", "a").write(u + "\n=====\n"); r = open("/tmp/copione").read().strip().split("\n"); a = json.loads(r[0]) if r[0] else {"azione": "fine", "testo": "copione finito"}
        n = 0
        if "cerca" in a:
            m = re.search(r"\[(\d+)\] [^«\n]*«" + a["cerca"], u); n = int(m[1]) if m else 0
        if "cerca" in a and not n and a.get("prova", 0) < 4: a["prova"] = a.get("prova", 0) + 1; r[0] = json.dumps(a); a = {"azione": "aspetta", "testo": ""}
        else: r = r[1:]
        open("/tmp/copione", "w").write("\n".join(r)); b = json.dumps({"choices": [{"message": {"content": json.dumps({"pensiero": "", "azione": a["azione"], "numero": n, "testo": a.get("testo", "")})}}]}).encode()
        s.send_response(200); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
http.server.ThreadingHTTPServer(("127.0.0.1", 8099), S).serve_forever()
