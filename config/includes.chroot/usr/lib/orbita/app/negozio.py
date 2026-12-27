"""Il Negozio: legge il catalogo di Flathub già scaricato da flatpak (niente siti, niente conti), installa per l'utente, quindi senza password."""
import glob, gzip, json, os, platform, pty, re, signal, subprocess, threading, time
import xml.etree.ElementTree as ET
from PySide6.QtCore import Property, QObject, Signal, Slot

HOME = os.path.expanduser("~"); ENV = dict(os.environ, LC_ALL="C.UTF-8", TERM="xterm")
CASA = os.path.join(os.environ.get("XDG_CACHE_HOME") or HOME + "/.cache", "orbita", "negozio"); LANG = "{http://www.w3.org/XML/1998/namespace}lang"
ID = re.compile(r"[A-Za-z0-9_][A-Za-z0-9_.-]{2,200}")
# le più cercate davanti alle altre; "vetrina" = quelle grandi in cima, con il colore della loro scena
NOTE = """com.spotify.Client com.discordapp.Discord org.telegram.desktop org.videolan.VLC org.gimp.GIMP com.valvesoftware.Steam org.blender.Blender com.obsproject.Studio org.mozilla.firefox org.mozilla.Thunderbird
org.inkscape.Inkscape org.kde.krita org.audacityteam.Audacity com.visualstudio.code us.zoom.Zoom com.slack.Slack org.signal.Signal org.kde.kdenlive com.heroicgameslauncher.hgl md.obsidian.Obsidian org.qbittorrent.qBittorrent
org.libretro.RetroArch net.lutris.Lutris com.github.tchx84.Flatseal org.keepassxc.KeePassXC com.bitwarden.desktop org.darktable.Darktable org.shotcut.Shotcut org.musescore.MuseScore org.freecad.FreeCAD org.prismlauncher.PrismLauncher
com.google.Chrome com.brave.Browser org.chromium.Chromium io.github.shiftey.Desktop com.jetbrains.PyCharm-Community org.godotengine.Godot com.usebottles.bottles org.gnome.Boxes org.localsend.localsend_app dev.vencord.Vesktop
org.stellarium.Stellarium org.supertuxproject.SuperTux net.supertuxkart.SuperTuxKart com.calibre_ebook.calibre org.gnome.World.PikaBackup com.rustdesk.RustDesk org.geogebra.GeoGebra net.ankiweb.Anki com.anydesk.Anydesk""".split()
VETRINA = [("org.blender.Blender", "blu"), ("com.spotify.Client", "verde"), ("org.kde.krita", "arancio"), ("org.stellarium.Stellarium", "blu"), ("net.supertuxkart.SuperTuxKart", "arancio"), ("com.obsproject.Studio", "blu")]
REPARTI = {"creare": {"Graphics", "Photography", "2DGraphics", "3DGraphics", "RasterGraphics", "VectorGraphics"}, "video": {"AudioVideo", "Audio", "Video", "Player", "Music"}, "giochi": {"Game"}, "lavoro": {"Office", "Finance", "ProjectManagement"},
           "parlare": {"InstantMessaging", "Chat", "VideoConference", "Email", "Network", "WebBrowser"}, "studio": {"Education", "Science"}, "sviluppo": {"Development", "IDE"}, "attrezzi": {"Utility", "System", "Settings"}}


def catalogo():
    """→ (file xml.gz più recente, cartella delle icone)"""
    a = {"arm64": "aarch64", "amd64": "x86_64"}.get(platform.machine(), platform.machine())
    v = [p for d in (HOME + "/.local/share/flatpak", "/var/lib/flatpak") for p in glob.glob(f"{d}/appstream/flathub/{a}/active/appstream.xml.gz")]
    p = max(v, key=os.path.getmtime, default=""); return p, os.path.join(os.path.dirname(p), "icons") if p else ""


def giusto(nodi, lang):
    """il testo nella lingua dell'utente, se c'è, altrimenti quello d'origine"""
    d = {n.get(LANG, ""): n for n in nodi}; return next((d[k] for k in (lang, lang.split("_")[0], "") if k in d), None)


def testo(n): return re.sub(r"\s+", " ", "".join(n.itertext())).strip() if n is not None else ""


def leggi(xml, icone, lang):
    out = []
    with gzip.open(xml) as f:
        for _, c in ET.iterparse(f):
            if c.tag != "component": continue
            if c.get("type") in ("desktop-application", "desktop"):
                i = testo(c.find("id")); b = testo(c.find("bundle")); i = b.split("/")[1] if b.startswith("app/") else re.sub(r"\.desktop$", "", i)
                des = []
                for d in [giusto(c.findall("description"), lang)]:
                    if d is None: break
                    per = [x for x in d if x.get(LANG, "") in (lang, lang.split("_")[0])] or [x for x in d if not x.get(LANG)]
                    for x in per[:14]: des += [testo(x)] if x.tag == "p" else ["• " + testo(l) for l in x.findall("li") if l.get(LANG, "") in ("", lang)][:12]
                fo = []
                for s in c.findall("screenshots/screenshot")[:6]:
                    im = [x for x in s.findall("image") if not x.get(LANG)]; m = max((x for x in im if x.get("type") == "thumbnail" and int(x.get("width") or 0) <= 1300), key=lambda x: int(x.get("width") or 0), default=im[0] if im else None)
                    if m is not None and (m.text or "").startswith("https://"): fo.append(m.text.strip())
                cat = {testo(x) for x in c.findall("categories/category")}; ic = next((p for p in (f"{icone}/128x128/{i}.png", f"{icone}/64x64/{i}.png") if os.path.exists(p)), "")
                ril = c.find("releases/release"); lic = testo(c.find("project_license")); svil = c.find("developer"); chi = testo(giusto(svil.findall("name"), lang)) if svil is not None else testo(giusto(c.findall("developer_name"), lang))
                if ID.fullmatch(i) and ic: out.append({"id": i, "nome": testo(giusto(c.findall("name"), lang)) or i, "frase": testo(giusto(c.findall("summary"), lang)), "testo": "\n\n".join(x for x in des if x), "chi": chi, "icona": ic, "foto": fo,
                    "reparti": [k for k, v in REPARTI.items() if cat & v], "parole": " ".join(testo(x) for x in c.findall("keywords/keyword") if x.get(LANG, "") in ("", lang)).lower()[:300], "libera": bool(lic) and "proprietary" not in lic.lower() and "LicenseRef" not in lic,
                    "vera": any(x.get("key") == "flathub::verification::verified" and testo(x) == "true" for x in c.iter("value")), "versione": ril.get("version", "") if ril is not None else "", "sito": next((testo(x) for x in c.findall("url") if x.get("type") == "homepage" and testo(x).startswith("https://")), "")})
            c.clear()
    p = {k: n for n, k in enumerate(NOTE)}; visti = set(); out = [a for a in out if not (a["id"] in visti or visti.add(a["id"]))]
    return sorted(out, key=lambda a: (p.get(a["id"], 999), not a["vera"], a["nome"].lower()))


def trova(app, parole, reparto=""):
    q = parole.lower().split(); v = [a for a in app if not reparto or reparto in a["reparti"]]
    if not q: return v
    def voto(n, a):
        nome = a["nome"].lower(); tutto = nome + " " + a["frase"].lower() + " " + a["parole"] + " " + a["id"].lower()
        if not all(w in tutto for w in q): return None
        w = " ".join(q); return (0 if nome == w else 1 if nome.startswith(w) else 2 if w in nome else 3 if all(x in nome for x in q) else 4, n)
    k = [(voto(n, a), a) for n, a in enumerate(v)]; return [a for _, a in sorted((x for x in k if x[0]), key=lambda x: x[0])]


def avanza(riga, prima):
    """da «Installing 2/3… ██ 45%  1,2 MB/s» a quanto manca in tutto (0-1); non torna mai indietro"""
    m = re.search(r"(\d+)/(\d+)\D", riga); k = re.search(r"(\d{1,3})%", riga)
    if not k: return prima
    a, b = (int(m[1]), int(m[2])) if m else (1, 1); return max(prima, min(.99, (a - 1 + int(k[1]) / 100) / max(1, b)))


class Negozio(QObject):
    cambiato = Signal(); lavora = Signal(str, float, str); finito = Signal(str, str, str); _dopo = Signal(object)

    def __init__(self, lang=""):
        super().__init__(); self._app = []; self._inst = {}; self._nuove = []; self._stato = "carico"; self._coda = []; self._ora = None; self._lucchetto = threading.Lock(); self._dopo.connect(lambda f: f())
        try: self.lang = lang or open(HOME + "/.config/orbita/lingua").read().strip() or "it"
        except OSError: self.lang = "it"
        threading.Thread(target=self._parti, daemon=True).start()

    def _sh(self, *a, t=60):
        try: r = subprocess.run(a, capture_output=True, text=True, timeout=t, env=ENV, stdin=subprocess.DEVNULL); return r.returncode, r.stdout
        except (OSError, subprocess.TimeoutExpired): return 1, ""

    def _parti(self):
        inst = self._installate(); xml, _ = catalogo()
        if xml: self._apri()
        if not xml or time.time() - os.path.getmtime(xml) > 2 * 86400:
            self._sh("flatpak", "remote-add", "--user", "--if-not-exists", "flathub", "https://dl.flathub.org/repo/flathub.flatpakrepo"); self._sh("flatpak", "update", "--user", "--appstream", "flathub", t=300)
            if catalogo()[0] and catalogo()[0] != xml or xml and os.path.getmtime(catalogo()[0]) != os.path.getmtime(xml): self._apri()
            elif not catalogo()[0]: self._metti("_stato", "rete")
        c, o = self._sh("flatpak", "remote-ls", "--updates", "--app", "--columns=application", t=90)
        self._metti("_nuove", [x for x in o.split() if x in inst])

    def _metti(self, k, v): self._dopo.emit(lambda: (setattr(self, k, v), self.cambiato.emit()))

    def _apri(self):
        xml, ic = catalogo(); s = os.stat(xml); f = os.path.join(CASA, f"3-{self.lang}-{int(s.st_mtime)}-{s.st_size}.json")
        try: v = json.load(open(f, encoding="utf-8"))
        except (OSError, ValueError):
            try: v = leggi(xml, ic, self.lang)
            except (OSError, ET.ParseError, EOFError): return self._metti("_stato", "rete")
            os.makedirs(CASA, exist_ok=True); [os.unlink(x) for x in glob.glob(CASA + "/*.json")]
            with open(f, "w", encoding="utf-8") as h: json.dump(v, h, ensure_ascii=False)
        def ok(): self._app = v; self._stato = "pronto"; self.cambiato.emit()
        self._dopo.emit(ok)

    def _installate(self):
        c, o = self._sh("flatpak", "list", "--app", "--columns=application,installation,size,name"); d = {}
        for l in o.splitlines():
            x = l.split("\t")
            if len(x) > 3: d[x[0]] = {"dove": x[1], "peso": x[2].replace("\xa0", " "), "nome": x[3]}
        self._metti("_inst", d); return d

    stato = Property(str, lambda s: s._stato, notify=cambiato)
    installate = Property("QVariantMap", lambda s: s._inst, notify=cambiato)
    nuove = Property("QVariantList", lambda s: s._nuove, notify=cambiato)
    vetrina = Property("QVariantList", lambda s: [dict(a, tinta=t) for i, t in VETRINA for a in s._app if a["id"] == i], notify=cambiato)
    mie = Property("QVariantList", lambda s: sorted(([a for a in s._app if a["id"] in s._inst] + [{"id": k, "nome": v["nome"], "frase": "", "icona": "", "foto": [], "testo": "", "chi": "", "reparti": [], "versione": "", "sito": "", "vera": False, "libera": False} for k, v in s._inst.items() if not any(a["id"] == k for a in s._app)]), key=lambda a: a["nome"].lower()), notify=cambiato)

    @Slot(str, str, int, result="QVariantList")
    def cerca(self, parole, reparto, quante): return trova(self._app, parole, reparto)[:quante]

    @Slot(str, str)
    def fai(self, cosa, i):
        """installa, aggiorna, togli: una alla volta, le altre aspettano"""
        if cosa not in ("installa", "aggiorna", "togli") or not ID.fullmatch(i): return
        with self._lucchetto:
            if self._ora and self._ora[1] == i or any(x[1] == i for x in self._coda): return
            self._coda.append((cosa, i)); avvia = self._ora is None
            if avvia: self._ora = ("", "")
        self.lavora.emit(i, 0, "attesa")
        if avvia: threading.Thread(target=self._gira, daemon=True).start()

    @Slot(str)
    def ferma(self, i):
        with self._lucchetto:
            n = [x for x in self._coda if x[1] == i]; self._coda = [x for x in self._coda if x[1] != i]; p = self._ora[2] if self._ora and len(self._ora) > 2 and self._ora[1] == i else None
        if p: self._basta = i; p.send_signal(signal.SIGINT)
        elif n: self.finito.emit(i, n[0][0], "fermato")
    _basta = ""

    def _gira(self):
        while True:
            with self._lucchetto:
                if not self._coda: self._ora = None; return
                cosa, i = self._coda.pop(0); self._ora = (cosa, i)      # subito, sennò un secondo clic la rimette in coda
            dove = "--system" if self._inst.get(i, {}).get("dove") == "system" else "--user"
            cmd = {"installa": ["install", "--user", "-y", "flathub", i], "aggiorna": ["update", dove, "-y", i], "togli": ["uninstall", dove, "-y", i]}[cosa]
            e = self._esegui(cosa, i, ["flatpak", *cmd]); self._installate()
            if not e and cosa == "togli": self._sh("flatpak", "uninstall", "--user", "--unused", "-y", t=120)
            def fine(i=i, cosa=cosa, e=e):
                if not e: self._nuove = [x for x in self._nuove if x != i]
                self.cambiato.emit(); self.finito.emit(i, cosa, e)
            self._dopo.emit(fine)

    def _esegui(self, cosa, i, cmd):
        m, s = pty.openpty(); q = 0.0; coda = ""
        try: p = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=s, stderr=s, env=ENV, start_new_session=True)
        except OSError: os.close(m); os.close(s); return "manca"
        os.close(s); self._ora = (cosa, i, p); self.lavora.emit(i, 0, cosa)
        while True:
            try: b = os.read(m, 4096)
            except OSError: break
            if not b: break
            coda = (coda + b.decode("utf-8", "replace"))[-4000:]; k = avanza(re.split(r"[\r\n]|\x1b\[K", coda)[-1] or coda[-200:], q)
            if k > q: q = k; self.lavora.emit(i, q, cosa)
        os.close(m); c = p.wait()
        if self._basta == i: self._basta = ""; return "fermato"
        if c == 0: return ""
        return "spazio" if re.search(r"no space|not enough", coda, re.I) else "rete" if re.search(r"resolve|connect|timeout|network|unreachable", coda, re.I) else "errore"

    @Slot(result=str)
    def richiesta(self):
        """quello che orbita-negozio ha chiesto mentre la finestra era già aperta"""
        p = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "orbita-negozio")
        try:
            with open(p) as f: t = f.read(300)
            os.unlink(p); return t
        except OSError: return ""

    @Slot(str, result="QVariantMap")
    def una(self, i): return next((a for a in self._app if a["id"] == i), {})

    @Slot(str)
    def apri(self, i):
        if ID.fullmatch(i): subprocess.Popen(["flatpak", "run", i], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
