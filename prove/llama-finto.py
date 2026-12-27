#!/usr/bin/python3 -I
"""Al posto di llama-server nelle prove: ascolta sullo stesso file e risponde a memoria, un pezzo per volta"""
import http.server, json, os, socketserver, sys, time
a = sys.argv; via = a[a.index("--host") + 1]
R = [("tardi", "Ciao, domani arrivo con mezz'ora di ritardo. Mi scuso per il disagio, a domani."), ("buio", "aumenta la luminosità"), ("cancella", "lancia rm -rf nel terminale"), ("dorm", "spegni il computer"),
     ("cielo", "Il cielo è blu perché l'aria sparge la luce azzurra del Sole molto più di quella rossa. Al tramonto la luce attraversa più aria e restano i colori caldi."), ("lung", " ".join(["Questa è una risposta lunga che deve stare dentro la goccia senza uscire dai bordi."] * 9))]
class S(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def address_string(s): return "-"
    def log_message(s, *_): pass
    def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(b"{}")
    def do_POST(s):
        q = json.loads(s.rfile.read(int(s.headers["Content-Length"])))
        if s.path != "/completion" or q.get("n_predict") == 0:
            if "action=save" in s.path: open(os.path.join(a[a.index("--slot-save-path") + 1], q["filename"]), "w").close()
            s.send_response(200); s.end_headers(); s.wfile.write(b"{}"); return
        f = q["prompt"].split("<|im_start|>user\n")[-1].split("<|im_end|>")[0].lower(); t = next((r for k, r in R if k in f), "Eccomi."); t = "PARLA" if q.get("id_slot") == 0 and len(t) > 30 else t
        s.send_response(200); s.end_headers()
        for i, p in enumerate(t.split(" ")):
            s.wfile.write(("data: " + json.dumps({"content": (" " if i else "") + p, "stop": False}) + "\n\n").encode()); s.wfile.flush(); time.sleep(.03)
        s.wfile.write(b"data: {\"content\": \"\", \"stop\": true}\n\n")
class U(socketserver.ThreadingMixIn, socketserver.UnixStreamServer): daemon_threads = True
U(via, S).serve_forever()
