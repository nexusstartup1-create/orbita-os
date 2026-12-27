import http.server, functools, sys, os, re, time
# Serve il pacchetto di aggiornamento SOLO alla rete di casa (192.168.1.x), al Mac stesso e alle sue macchine virtuali (65 Docker, 105 UTM).
# Accetta anche rapporti di testo (POST /rapporto/<nome>, max 2 MB) salvati in sys.argv[2].
OUT = sys.argv[2] if len(sys.argv) > 2 else None
class H(http.server.SimpleHTTPRequestHandler):
    def handle_one_request(self):
        ip = self.client_address[0]
        if not (ip.startswith("192.168.1.") or ip.startswith("192.168.65.") or ip.startswith("192.168.105.") or ip == "127.0.0.1"):
            self.close_connection = True
            return
        return super().handle_one_request()
    def do_POST(self):
        m = re.fullmatch(r"/rapporto/([A-Za-z0-9_-]{1,40})", self.path)
        n = int(self.headers.get("Content-Length") or 0)
        if not OUT or not m or n <= 0 or n > 2_000_000:
            self.send_error(400); return
        data = self.rfile.read(n)
        with open(os.path.join(OUT, f"{m.group(1)}-{time.strftime('%H%M%S')}.txt"), "wb") as f:
            f.write(data)
        self.send_response(200); self.end_headers(); self.wfile.write(b"ricevuto, grazie\n")
    def log_message(self, fmt, *a):
        sys.stdout.write("%s %s\n" % (self.client_address[0], fmt % a)); sys.stdout.flush()
http.server.ThreadingHTTPServer(("0.0.0.0", 8765), functools.partial(H, directory=sys.argv[1])).serve_forever()
