# Cometa con Tor.
#
# Come è fatta la finestra Tor (cometa --tor):
#   1. il "guardiano" (questo file, fuori) avvia un tor tutto suo, senza root, con una presa SOCKS su un file;
#   2. il browser gira dentro bubblewrap SENZA rete: ha solo una sua 127.0.0.1, dove un piccolo ponte porta a quel file.
#      Quindi non può uscire niente che non passi da Tor: né DNS, né WebRTC, né un difetto del browser.
#      Se tor si ferma, si ferma tutto (non si passa mai alla rete normale);
#   3. "Nuova identità" chiude il browser e lo riapre da zero, con circuiti nuovi.
# Su disco resta solo lo stato di tor (i nodi di guardia, che per sicurezza devono restare gli stessi) e il livello scelto.
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import threading
import time

from PySide6.QtCore import QObject, Signal, Slot, Property, QTimer

HERE = os.path.dirname(os.path.abspath(__file__))
HOME = os.path.expanduser("~")
CONF = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config")), "cometa")
STATE = os.path.join(os.environ.get("XDG_DATA_HOME", os.path.join(HOME, ".local", "share")), "cometa", "tor")
RUN = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/run/user/%d" % os.getuid(), "cometa-tor")
SOCKS, CONTROL, OPEN = os.path.join(RUN, "socks"), os.path.join(RUN, "controllo"), os.path.join(RUN, "apri")
PORT = 9150                       # dentro la stanza senza rete: lì non c'è nessun altro
AGAIN = 77                        # uscita del browser che vuol dire "nuova identità"
LEVELS = ("standard", "sicuro", "massimo")


# ───────────── il guardiano ─────────────
def settings():
    try:
        with open(os.path.join(CONF, "tor.json"), encoding="utf-8") as f:
            d = json.load(f)
    except (OSError, ValueError):
        d = {}
    return {"livello": d.get("livello") if d.get("livello") in LEVELS else "standard",
            "ponti": d.get("ponti") if d.get("ponti") in ("no", "snowflake", "obfs4", "miei") else "no",
            "miei": [b for b in d.get("miei", []) if clean_bridge(b)] if isinstance(d.get("miei"), list) else []}


def clean_bridge(line):
    """Una riga di ponte come le dà bridges.torproject.org; niente a capo o virgolette, che cambierebbero la configurazione di tor."""
    t = re.sub(r"^\s*bridge\s+", "", str(line), flags=re.I).strip()
    return t if re.fullmatch(r"(?:(?:obfs4|snowflake) )?(?:\d{1,3}(?:\.\d{1,3}){3}|\[[0-9a-fA-F:]+\]):\d{1,5}(?: [0-9A-Fa-f]{40})?(?: [\w-]+=[^\s\"\\#]+)*", t) else ""


def bridges(st):
    """Le righe da dare a tor per i ponti scelti."""
    if st["ponti"] == "no":
        return []
    if st["ponti"] == "miei":
        return st["miei"]
    try:
        with open(os.path.join(HERE, "ponti.json"), encoding="utf-8") as f:
            return [b for b in json.load(f).get(st["ponti"], []) if clean_bridge(b)]
    except (OSError, ValueError):
        return []


def transports():
    out = []
    for name, exe in (("snowflake", "snowflake-client"), ("obfs4", "obfs4proxy")):
        path = shutil.which(exe) or shutil.which("lyrebird" if name == "obfs4" else exe)
        if path:
            out.append(f"{name} exec {path}")
    return out


def torrc(st):
    lines = [f"DataDirectory {STATE}", f"SocksPort unix:{SOCKS} IsolateDestAddr IsolateDestPort", f"ControlSocket {CONTROL}",
             "CookieAuthentication 0", "ClientOnly 1", "SafeSocks 1", "AvoidDiskWrites 1", "Log notice stdout",
             f"__OwningControllerProcess {os.getpid()}"]
    lines += [f"ClientTransportPlugin {t}" for t in transports()]
    b = bridges(st)
    if b:
        lines += ["UseBridges 1"] + [f"Bridge {x}" for x in b]
    return "\n".join(lines) + "\n"


def tell(text):
    print(text, file=sys.stderr)
    if shutil.which("notify-send"):
        subprocess.run(["notify-send", "-a", "Cometa", "-i", "cometa", "Finestra Tor", text], check=False)


def pass_on(urls):
    try:
        with socket.socket(socket.AF_UNIX) as c:
            c.settimeout(1.5); c.connect(OPEN); c.sendall(json.dumps({"urls": urls}).encode())
        return True
    except OSError:
        return False


def room():
    """bubblewrap: tutto come fuori, ma senza rete, senza le prese che risolvono i nomi o parlano con la rete, senza le tue chiavi."""
    b = ["bwrap", "--dev-bind", "/", "/", "--unshare-net", "--die-with-parent"]
    for d in ("/run/systemd/resolve", "/run/nscd", "/run/avahi-daemon", "/run/dbus", "/run/NetworkManager", "/run/tor", "/run/docker",
              os.path.join(HOME, ".ssh"), os.path.join(HOME, ".gnupg"), os.path.join(HOME, ".local/share/cometa/profilo"), STATE):
        if os.path.isdir(d) and os.path.realpath(d) == d:
            b += ["--tmpfs", d]
    for f in ("/run/docker.sock", "/run/nscd.socket"):
        if os.path.exists(f):
            b += ["--ro-bind", "/dev/null", f]
    return b


def guardian(urls):
    if pass_on(urls):
        return 0
    if not shutil.which("tor") or not shutil.which("bwrap"):
        tell("Manca un componente: serve l'aggiornamento di Orbita (tor e bubblewrap).")
        return 1
    for d in (RUN, STATE):
        os.makedirs(d, mode=0o700, exist_ok=True)
        os.chmod(d, 0o700)
    for f in (SOCKS, CONTROL, OPEN):
        if os.path.exists(f):
            os.remove(f)
    rc_file = os.path.join(RUN, "torrc")
    with open(os.open(rc_file, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as f:
        f.write(torrc(settings()))
    open(os.path.join(RUN, "vuoto"), "w").close()
    log = open(os.path.join(RUN, "diario"), "w", encoding="utf-8")
    tor = subprocess.Popen(["tor", "-f", rc_file, "--defaults-torrc", os.path.join(RUN, "vuoto")], stdout=log, stderr=log,
                           stdin=subprocess.DEVNULL, start_new_session=True)
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(0))
    env = dict(os.environ, TZ="UTC")
    try:
        while True:
            rc = subprocess.run(room() + ["--", sys.executable, "-I", os.path.join(HERE, "cometa.py"), "--tor-dentro", *urls], env=env).returncode
            if rc != AGAIN:
                return rc
            urls = []
    finally:
        tor.terminate()
        try:
            tor.wait(4)
        except subprocess.TimeoutExpired:
            tor.kill()
        shutil.rmtree(RUN, ignore_errors=True)


# ───────────── dentro la stanza ─────────────
def forward():
    """127.0.0.1:9150 (solo qui dentro) → la presa di tor. È l'unica uscita."""
    srv = socket.socket(); srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", PORT)); srv.listen(128)

    def pump(a, b):
        try:
            while True:
                d = a.recv(65536)
                if not d:
                    break
                b.sendall(d)
        except OSError:
            pass
        try:
            b.shutdown(socket.SHUT_WR)
        except OSError:
            pass

    def serve(c):
        u = socket.socket(socket.AF_UNIX)
        try:
            u.connect(SOCKS)
        except OSError:
            c.close(); u.close(); return
        t = threading.Thread(target=pump, args=(u, c), daemon=True); t.start()
        pump(c, u); t.join(); c.close(); u.close()

    def loop():
        while True:
            c, _ = srv.accept()
            threading.Thread(target=serve, args=(c,), daemon=True).start()
    threading.Thread(target=loop, daemon=True).start()


def flags(level):
    """Le opzioni di Chromium della finestra Tor. La stanza senza rete basta da sola: queste servono contro il riconoscimento."""
    f = [f"--proxy-server=socks5://127.0.0.1:{PORT}", "--proxy-bypass-list=<-loopback>",
         '--host-resolver-rules="MAP * ~NOTFOUND , EXCLUDE 127.0.0.1"',
         "--force-webrtc-ip-handling-policy=disable_non_proxied_udp", "--webrtc-ip-handling-policy=disable_non_proxied_udp",
         "--disable-quic", "--no-pings", "--disable-background-networking", "--disable-domain-reliability", "--disable-breakpad",
         "--disable-gpu-shader-disk-cache", "--disable-remote-fonts" if level == "massimo" else ""]
    if level != "standard":
        f += ["--js-flags=--jitless", "--disable-3d-apis"]
    return " ".join(x for x in f if x)


# Valori uguali per tutti al posto di quelli del computer. Va in ogni pagina e in ogni riquadro, prima dei suoi script.
SAME = r"""(()=>{'use strict';
const D=Object.defineProperty,hide=(o,k,v)=>{try{D(o,k,{get:()=>v,configurable:true,enumerable:true})}catch(e){}};
const N=Navigator.prototype;hide(N,'hardwareConcurrency',4);hide(N,'deviceMemory',8);hide(N,'webdriver',false);hide(N,'maxTouchPoints',0);
for(const k of ['getBattery','connection','mediaDevices','usb','bluetooth','hid','serial','keyboard','requestMIDIAccess','getGamepads','geolocation','userAgentData'])try{if(k in N)hide(N,k,k==='getGamepads'?()=>[]:undefined)}catch(e){}
for(const k of ['RTCPeerConnection','webkitRTCPeerConnection','RTCDataChannel','RTCSessionDescription','RTCIceCandidate','OfflineAudioContext','webkitOfflineAudioContext','SpeechSynthesisUtterance','queryLocalFonts','Sensor','Accelerometer','Gyroscope'])try{if(k in window)D(window,k,{value:undefined,configurable:false,writable:false})}catch(e){}
try{hide(window,'speechSynthesis',undefined)}catch(e){}
const S=Screen.prototype;for(const [k,f] of [['width',()=>innerWidth],['availWidth',()=>innerWidth],['height',()=>innerHeight],['availHeight',()=>innerHeight],['colorDepth',()=>24],['pixelDepth',()=>24],['availLeft',()=>0],['availTop',()=>0]])try{D(S,k,{get:f,configurable:true})}catch(e){}
for(const [k,f] of [['outerWidth',()=>innerWidth],['outerHeight',()=>innerHeight],['screenX',()=>0],['screenY',()=>0],['screenLeft',()=>0],['screenTop',()=>0],['devicePixelRatio',()=>1]])try{D(window,k,{get:f,configurable:true})}catch(e){}
const pn=Performance.prototype.now;Performance.prototype.now=function now(){return Math.floor(pn.call(this)/100)*100};
// disegni su canvas: chi li rilegge trova tutto bianco, uguale per tutti
const white=d=>{d.data.fill(255);return d},gi=CanvasRenderingContext2D.prototype.getImageData;
CanvasRenderingContext2D.prototype.getImageData=function getImageData(...a){return white(gi.apply(this,a))};
const blank=c=>{const b=document.createElement('canvas');b.width=c.width;b.height=c.height;const x=b.getContext('2d');if(x){x.fillStyle='#fff';x.fillRect(0,0,b.width,b.height)}return b};
const H=HTMLCanvasElement.prototype,tu=H.toDataURL,tb=H.toBlob;H.toDataURL=function toDataURL(...a){return tu.apply(blank(this),a)};H.toBlob=function toBlob(...a){return tb.apply(blank(this),a)};
if(window.OffscreenCanvas){const O=OffscreenCanvas.prototype,cb=O.convertToBlob;O.convertToBlob=function convertToBlob(...a){const b=new OffscreenCanvas(this.width,this.height),x=b.getContext('2d');x.fillStyle='#fff';x.fillRect(0,0,b.width,b.height);return cb.apply(b,a)};
const oi=OffscreenCanvasRenderingContext2D.prototype.getImageData;OffscreenCanvasRenderingContext2D.prototype.getImageData=function getImageData(...a){return white(oi.apply(this,a))}}
for(const G of [window.WebGLRenderingContext,window.WebGL2RenderingContext])if(G){const g=G.prototype.getParameter;G.prototype.getParameter=function getParameter(p){return p===37445?'Google Inc.':p===37446?'ANGLE':g.call(this,p)};G.prototype.readPixels=function readPixels(...a){const o=a.find(x=>ArrayBuffer.isView(x));o&&o.fill(255)}}
const mt=CanvasRenderingContext2D.prototype.measureText;CanvasRenderingContext2D.prototype.measureText=function measureText(t){const m=mt.call(this,t),w=Math.round(m.width);return new Proxy(m,{get:(o,k)=>k==='width'?w:typeof o[k]==='number'?Math.round(o[k]):o[k]})};
})();"""

PHASES = ((0, "Avvio Tor"), (5, "Cerco un primo nodo"), (15, "Stringo la mano al nodo di guardia"), (30, "Scarico la mappa della rete"),
          (50, "Scarico i dettagli dei nodi"), (75, "Preparo il percorso"), (90, "Costruisco il primo circuito"), (100, "Collegato"))


class Control:
    """Il telefono con tor (protocollo di controllo), su una presa che solo noi possiamo aprire."""
    def __init__(self, on_event=None):
        self.s = socket.socket(socket.AF_UNIX); self.s.settimeout(8); self.s.connect(CONTROL)
        self.f = self.s.makefile("rb"); self.on_event = on_event; self.lock = threading.Lock()
        self.ask("AUTHENTICATE")

    def reply(self):
        out = []
        while True:
            raw = self.f.readline()
            if not raw:
                raise OSError("tor ha chiuso")
            l = raw.decode("utf-8", "replace").rstrip("\r\n")
            code, sep, rest = l[:3], l[3:4], l[4:]
            if sep == "+":
                out.append(rest)
                while True:
                    x = self.f.readline()
                    if not x:
                        raise OSError("tor ha chiuso")
                    x = x.decode("utf-8", "replace").rstrip("\r\n")
                    if x == ".":
                        break
                    out.append(x)
                continue
            out.append(rest)
            if sep == " ":
                return code, out

    def ask(self, line):
        assert "\n" not in line and "\r" not in line
        with self.lock:
            self.s.sendall((line + "\r\n").encode())
            code, out = self.reply()
        if code != "250":
            raise ValueError(out[0] if out else code)
        return out

    def info(self, key):
        o = self.ask("GETINFO " + key)
        return [o[0].split("=", 1)[1]] + o[1:-1] if len(o) > 1 else o


class Tor(QObject):
    """L'oggetto "tor" che la QML vede."""
    changed = Signal()
    circuitChanged = Signal()
    _do = Signal(object)

    def __init__(self):
        super().__init__()
        self.st = settings()
        self._pct, self._phase, self._error, self._circuit, self._hosts = 0, PHASES[0][1], "", [], {}
        self._c = None
        self._do.connect(lambda f: f())
        self._booted = self.st["livello"]
        threading.Thread(target=self._watch, daemon=True).start()
        threading.Thread(target=self._streams, daemon=True).start()

    # ── stato del collegamento ──
    def _connect(self):
        for _ in range(100):
            try:
                return Control()
            except OSError:
                time.sleep(0.1)
        return None

    def _watch(self):
        self._c = self._connect()
        if not self._c:
            self._do.emit(lambda: self._set(0, "", "Tor non è partito.")); return
        since, last = time.time(), -1
        while True:
            try:
                t = self._c.info("status/bootstrap-phase")[0]
            except (OSError, ValueError):
                self._do.emit(lambda: self._set(0, "", "Tor si è fermato. Per sicurezza la finestra non naviga più: chiudila e riaprila.")); return
            pct = int((re.search(r"PROGRESS=(\d+)", t) or [0, "0"])[1])
            warn = re.search(r'WARNING="([^"]*)"', t)
            if pct != last:
                since, last = time.time(), pct
            phase = [n for p, n in PHASES if pct >= p][-1]
            err = "" if pct >= 100 or time.time() - since < 25 else \
                "Ci sta mettendo tanto" + (f" ({warn[1]})" if warn else "") + ". Se la tua rete blocca Tor, prova con un ponte."
            self._do.emit(lambda p=pct, n=phase, e=err: self._set(p, n, e))
            time.sleep(0.4 if pct < 100 else 5)

    def _set(self, pct, phase, err):
        if (pct, phase, err) != (self._pct, self._phase, self._error):
            self._pct, self._phase, self._error = pct, phase, err
            self.changed.emit()

    # ── da quale circuito passa ogni sito ──
    def _streams(self):
        c = self._connect()
        if not c:
            return
        try:
            c.ask("SETEVENTS STREAM"); c.s.settimeout(None)
            while True:
                _, out = c.reply()
                m = re.match(r"STREAM \d+ (?:SENTCONNECT|SUCCEEDED) (\d+) (\S+):\d+", out[0])
                if m and m[1] != "0":
                    self._hosts[m[2].lower()] = m[1]
        except (OSError, ValueError):
            pass

    @Property(int, notify=changed)
    def percent(self):
        return self._pct

    @Property(bool, notify=changed)
    def ready(self):
        return self._pct >= 100

    @Property(str, notify=changed)
    def phase(self):
        return self._phase

    @Property(str, notify=changed)
    def error(self):
        return self._error

    @Property("QVariantList", notify=circuitChanged)
    def circuit(self):
        return self._circuit

    @Slot(str)
    def look(self, host):
        """Chiede il percorso del sito: [{ruolo, paese, ip}] dalla guardia all'uscita."""
        def go():
            out = []
            try:
                cid = self._hosts.get(host.lower())
                line = next((l for l in self._c.info("circuit-status") if l.split(" ")[0] == cid and " BUILT " in l), None) if cid else None
                hops = re.findall(r"\$([0-9A-F]{40})", line.split(" ")[2]) if line else []
                onion = host.endswith(".onion")
                for i, fp in enumerate(hops):
                    ns = next((l for l in self._c.info("ns/id/" + fp) if l.startswith("r ")), "").split(" ")
                    ip = ns[6] if len(ns) > 6 else ""
                    cc = self._c.info("ip-to-country/" + ip)[0] if ip else ""
                    out.append({"ruolo": ("Ponte" if self.st["ponti"] != "no" else "Guardia") if i == 0 else "Uscita" if i == len(hops) - 1 and not onion else "In mezzo",
                                "paese": cc.upper() if re.fullmatch(r"[a-z]{2}", cc) else "", "ip": ip})
            except (OSError, ValueError, AttributeError):
                out = []
            self._do.emit(lambda: (setattr(self, "_circuit", out), self.circuitChanged.emit()))
        threading.Thread(target=go, daemon=True).start()

    @Slot(str)
    def renew(self, host):
        """Percorso nuovo solo per questo sito: si chiude il suo circuito, tor ne fa un altro."""
        try:
            for h in [h for h in self._hosts if h == host or h.endswith("." + host.removeprefix("www."))]:
                cid = self._hosts.pop(h)
                try:
                    self._c.ask("CLOSECIRCUIT " + cid)
                except ValueError:
                    pass
            self._c.ask("SIGNAL NEWNYM")
        except (OSError, ValueError, AttributeError):
            pass
        self._circuit = []; self.circuitChanged.emit()

    def fresh(self):
        """Prima di riaprire da zero: tutti i circuiti di adesso si chiudono."""
        try:
            self._c.ask("SIGNAL NEWNYM")
            for l in self._c.info("circuit-status"):
                if l.split(" ")[0].isdigit():
                    try:
                        self._c.ask("CLOSECIRCUIT " + l.split(" ")[0])
                    except ValueError:
                        pass
        except (OSError, ValueError, AttributeError):
            pass

    # ── livello di sicurezza e ponti ──
    def _save(self):
        os.makedirs(CONF, exist_ok=True)
        f = os.path.join(CONF, "tor.json")
        with open(os.open(f + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as h:
            json.dump(self.st, h)
        os.replace(f + ".tmp", f)
        self.changed.emit()

    @Property(str, notify=changed)
    def level(self):
        return self.st["livello"]

    @Property(bool, notify=changed)
    def levelPending(self):
        """una parte del livello (il motore JavaScript) vale solo dalla prossima identità"""
        return (self.st["livello"] == "standard") != (self._booted == "standard")

    @Slot(str)
    def setLevel(self, v):
        if v in LEVELS:
            self.st["livello"] = v
            self._save()

    @Property(str, notify=changed)
    def bridge(self):
        return self.st["ponti"]

    @Property(str, notify=changed)
    def myBridges(self):
        return "\n".join(self.st["miei"])

    @Slot(str, str, result=str)
    def setBridge(self, kind, text):
        """Cambia ponte e ricomincia a collegarsi. Torna un messaggio se qualcosa non va."""
        if kind not in ("no", "snowflake", "obfs4", "miei"):
            return ""
        if kind == "miei":
            rows = [l for l in text.splitlines() if l.strip()]
            good = [b for b in map(clean_bridge, rows) if b]
            if not rows or len(good) != len(rows):
                return "Qualche riga non è un ponte. Copiale come te le dà bridges.torproject.org."
            self.st["miei"] = good
        self.st["ponti"] = kind
        self._save()
        b = bridges(self.st)
        try:
            self._c.ask("SETCONF DisableNetwork=1")
            self._c.ask("SETCONF " + " ".join('Bridge="%s"' % x for x in b) + " UseBridges=1" if b else "SETCONF UseBridges=0 Bridge")
            self._c.ask("SETCONF DisableNetwork=0")
        except (OSError, ValueError, AttributeError) as x:
            print("ponti:", x, file=sys.stderr)
            return "Tor non ha accettato questo ponte."
        return ""
