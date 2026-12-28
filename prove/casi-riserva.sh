# Internet cade a metà di un compito: continua il cervello di casa. E la memoria (PARTE=4 di SOLO=agente)
C=~/.local/share/orbita/astro/ai; mkdir -p $C/motore; touch $C/pronta; echo '{"scheda":false}' > $C/scelta
cat > $C/motore/llama-server <<'P'
#!/usr/bin/python3 -I
import http.server, json, os, socketserver, sys
a = sys.argv; via = a[a.index("--host") + 1]
class S(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.0"
    def address_string(s): return "-"
    def log_message(s, *_): pass
    def do_GET(s): s.send_response(200); s.end_headers(); s.wfile.write(b"{}")
    def do_POST(s):
        q = json.loads(s.rfile.read(int(s.headers["Content-Length"]))); s.send_response(200); s.end_headers()
        if s.path != "/completion" or q.get("n_predict") == 0: s.wfile.write(b"{}"); return
        open("/tmp/casa", "a").write(q["prompt"] + "\n=====\n")
        if "json_schema" in q: n = open("/tmp/casa").read().count("COMPITO: "); t = json.dumps({"pensiero": "", "azione": "comando" if n == 1 else "fine", "numero": 0, "testo": "echo ciao > ~/Documenti/riserva.txt" if n == 1 else "Finito da casa"})
        else: t = "PARLA" if q.get("id_slot") == 0 else "Da casa: sei a posto."
        s.wfile.write(("data: " + json.dumps({"content": t, "stop": True}) + "\n\n").encode())
class U(socketserver.ThreadingMixIn, socketserver.UnixStreamServer): daemon_threads = True
U(via, S).serve_forever()
P
chmod +x $C/motore/llama-server; detto() { stato | jq -r '.voce[3]'; }; fermo() { for _ in $(seq 75); do [ "$(ag)" = false ] && [ "$(st)" = dice ] && return; sleep .2; done; }
ipc astro "ricordati che sono allergico alle noci"; sleep 1.5; detto | grep -q ricordo; verifica "ricordati che" $?; foto r1-ricordo; ipc voce chiudi; sleep .5
compito '{"azione":"comando","testo":"echo uno > ~/Documenti/online.txt"}' '{"azione":"aspetta","testo":""}' '{"azione":"aspetta","testo":""}' '{"azione":"aspetta","testo":""}' '{"azione":"fine","testo":"online"}'
ipc astro "metti due file di prova nei documenti senza noci"; for _ in $(seq 60); do [ -f ~/Documenti/online.txt ] && break; sleep .2; done; pkill -f cervello-finto; for _ in $(seq 60); do grep -q COMPITO /tmp/casa 2>/dev/null && break; sleep .1; done; sleep .2; foto r2-riserva; fermo
[ -f ~/Documenti/riserva.txt ] && detto | grep -q 'Finito da casa'; verifica "cade internet: finisce il cervello di casa" $?; foto r3-finito
grep -q 'allergico alle noci' /tmp/letto; verifica "il compito ha i ricordi che c'entrano" $?; grep -q 'lanciato: echo uno' /tmp/casa; verifica "quello di casa sa cosa era già fatto" $?; ipc voce chiudi; sleep .5
ipc astro "che dolce posso mangiare con le noci"; sleep 1; fermo; detto | grep -q 'Da casa'; verifica "anche le domande passano a casa" $?; grep -c 'allergico alle noci' /tmp/casa | grep -qv '^0'; verifica "e casa ha i ricordi" $?; ipc voce chiudi; sleep .5
ipc astro "cosa sai di me?"; sleep 1.5; detto | grep -q 'noci'; verifica "cosa sai di me" $?; foto r4-sai; ipc voce chiudi; sleep .5
ipc astro "dimentica che sono allergico alle noci"; sleep 1.5; ipc voce chiudi; sleep .5; ipc astro "cosa sai di me?"; sleep 1.5; ! detto | grep -q 'noci'; verifica "dimentica" $?; ipc voce chiudi
python3 - <<'P'
import sqlite3,os; d=sqlite3.connect(os.path.expanduser("~/.local/share/orbita/astro/memoria.db")); print(d.execute("select che,domanda,risposta from storia").fetchall())
P
