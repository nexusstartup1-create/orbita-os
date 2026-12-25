"""Prove della finestra Tor di Cometa che non hanno bisogno di rete: cometa-venv/bin/python -I prove/prova-tor.py"""
import importlib.util, json, os, sys, tempfile
T = tempfile.mkdtemp(); os.environ.update(XDG_CONFIG_HOME=T, XDG_DATA_HOME=T, XDG_RUNTIME_DIR=T); sys.dont_write_bytecode = True
f = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "config/includes.chroot/usr/lib/cometa/tor.py")
s = importlib.util.spec_from_file_location("tor", f); t = importlib.util.module_from_spec(s); s.loader.exec_module(t); bad = 0
def ok(n, c):
    global bad; bad += not c; print("  BENE " if c else "  MALE ", n)
FP = "A" * 40
ok("ponte obfs4", t.clean_bridge(f"Bridge obfs4 1.2.3.4:443 {FP} cert=ab+/x iat-mode=0") == f"obfs4 1.2.3.4:443 {FP} cert=ab+/x iat-mode=0")
ok("ponte semplice", t.clean_bridge("1.2.3.4:9001") == "1.2.3.4:9001")
for n, x in (("a capo", "1.2.3.4:443\nExitNodes {xx}"), ("virgolette", f'obfs4 1.2.3.4:443 {FP} cert=a" Log=x'), ("programma", "ClientTransportPlugin x exec /bin/sh"), ("commento", f"obfs4 1.2.3.4:443 {FP} cert=a#b"), ("vuoto", "")): ok("ponte rifiutato: " + n, t.clean_bridge(x) == "")
with open(os.path.join(os.path.dirname(f), "ponti.json")) as h: B = json.load(h)
ok("ponti ufficiali tutti validi", all(t.clean_bridge(b) for l in B.values() for b in l) and {"snowflake", "obfs4"} <= set(B))
os.makedirs(T + "/cometa"); w = lambda d: open(T + "/cometa/tor.json", "w").write(d) and None
w('{"livello":"boh","ponti":"x","miei":["1.2.3.4:443\\nLog x","5.6.7.8:443"]}'); ok("impostazioni rovinate: valori sicuri", t.settings() == {"livello": "standard", "ponti": "no", "miei": ["5.6.7.8:443"]}); w("{"); ok("file rotto", t.settings()["ponti"] == "no")
c = t.torrc({"ponti": "snowflake", "miei": []}); ok("torrc: niente porta in rete, niente DNS in chiaro", "SocksPort unix:" in c and "ControlSocket " in c and "SafeSocks 1" in c and "ClientOnly 1" in c and "UseBridges 1" in c and "ORPort" not in c)
ok("torrc senza ponti", "UseBridges" not in t.torrc({"ponti": "no", "miei": []})); ok("stanza senza rete", "--unshare-net" in t.room() and "--die-with-parent" in t.room())
g = t.flags("massimo"); ok("opzioni: proxy sempre, anche per localhost", "--proxy-server=socks5://127.0.0.1:9150" in g and "<-loopback>" in g and "NOTFOUND" in g); ok("livelli: motore senza compilatore", "--jitless" in g and "--jitless" not in t.flags("standard"))
print(f"Risultato: {bad} male" if bad else "Risultato: tutto bene")
