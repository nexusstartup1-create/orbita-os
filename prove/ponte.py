#!/usr/bin/env python3
"""Ponte verso la macchina virtuale di prova: ponte.py servi CARTELLA  |  ponte.py fai [-t SEC] COMANDO
La macchina chiede il prossimo comando (curl), lo esegue e rimanda l'uscita. Ascolta solo su questo Mac (127.0.0.1)."""
import http.server, os, queue, sys, threading, urllib.request
PORT = 8799
if sys.argv[1] == "fai":
    a = sys.argv[2:]; t = 90
    if a[0] == "-t": t = int(a[1]); a = a[2:]
    r = urllib.request.Request(f"http://127.0.0.1:{PORT}/fai", data=" ".join(a).encode(), headers={"T": str(t)})
    sys.stdout.write(urllib.request.urlopen(r, timeout=t + 5).read().decode(errors="replace")); sys.exit()
todo, done, lock = queue.Queue(), queue.Queue(), threading.Lock()
class H(http.server.SimpleHTTPRequestHandler):
    def out(self, b): self.send_response(200); self.send_header("Content-Length", str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_GET(self):
        if self.path == "/giro": return self.out(b"while :; do curl -sm 40 http://10.0.2.2:%d/prossimo > /tmp/cmd && [ -s /tmp/cmd ] && { bash /tmp/cmd > /tmp/esito 2>&1 </dev/null; curl -s --data-binary @/tmp/esito http://10.0.2.2:%d/esito; } || sleep 1; done\n" % (PORT, PORT))
        if self.path == "/prossimo":
            try: return self.out(todo.get(timeout=30))
            except queue.Empty: return self.out(b"")
        super().do_GET()
    def do_POST(self):
        b = self.rfile.read(int(self.headers["Content-Length"] or 0))
        if self.path == "/esito": done.put(b); return self.out(b"")
        if self.path == "/fai":
            with lock:
                while not done.empty(): done.get()
                todo.put(b)
                try: r = done.get(timeout=int(self.headers["T"]))
                except queue.Empty: r = b"[nessuna risposta]\n"
            return self.out(r)
        open(os.path.basename(self.path), "wb").write(b); self.out(b"")
    def log_message(self, *a): pass
os.chdir(sys.argv[2]); http.server.ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
