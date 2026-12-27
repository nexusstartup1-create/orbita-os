"""L'app Giochi: mette insieme i giochi di Steam, Heroic, Lutris, Negozio e Windows, li avvia con le prestazioni al massimo e legge i controller."""
import configparser, fcntl, glob, json, os, platform, re, shutil, sqlite3, struct, subprocess, sys, threading, time
from PySide6.QtCore import Property, QObject, QSocketNotifier, QTimer, Signal, Slot

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import controller

HOME = os.path.expanduser("~"); CONF = os.path.join(HOME, ".config/orbita/giochi.json"); VAR = HOME + "/.var/app"
NEG = {"com.valvesoftware.Steam": "Steam", "com.heroicgameslauncher.hgl": "Heroic", "net.lutris.Lutris": "Lutris", "org.libretro.RetroArch": "RetroArch", "org.prismlauncher.PrismLauncher": "Prism Launcher"}
FRASI = {"com.valvesoftware.Steam": "Il negozio di giochi più grande", "com.heroicgameslauncher.hgl": "I giochi di Epic, GOG e Amazon", "net.lutris.Lutris": "Raccoglie giochi da ogni parte", "org.libretro.RetroArch": "Le console di una volta", "org.prismlauncher.PrismLauncher": "Minecraft, con le mod"}
COMANDI = {"com.valvesoftware.Steam": "steam", "com.heroicgameslauncher.hgl": "heroic", "net.lutris.Lutris": "lutris", "org.libretro.RetroArch": "retroarch", "org.prismlauncher.PrismLauncher": "prismlauncher"}


def leggi(p, d=""):
    try:
        with open(p, encoding="utf-8", errors="replace") as f: return f.read()
    except OSError: return d
def carica(p, d):
    try: r = json.loads(leggi(p)); return r if isinstance(r, type(d)) else d
    except ValueError: return d
def primo(*v): return next((p for p in v if p and os.path.isfile(p)), "")
def flat(i): return any(os.path.isdir(d + "/app/" + i) for d in (HOME + "/.local/share/flatpak", "/var/lib/flatpak"))


# ── da dove vengono i giochi ── ogni funzione torna [{id, nome, da, copertina, icona, avvia}]
def steam():
    out, visti = [], set()
    for base, cmd in ((VAR + "/com.valvesoftware.Steam/.local/share/Steam", ["flatpak", "run", "com.valvesoftware.Steam"]), (VAR + "/com.valvesoftware.Steam/data/Steam", ["flatpak", "run", "com.valvesoftware.Steam"]), (HOME + "/.local/share/Steam", ["steam"]), (HOME + "/.steam/steam", ["steam"]), (HOME + "/.steam/debian-installation", ["steam"])):
        for lib in [base, *re.findall(r'"path"\s+"([^"]+)"', leggi(base + "/steamapps/libraryfolders.vdf"))]:
            for f in sorted(glob.glob(glob.escape(lib) + "/steamapps/appmanifest_*.acf")):
                t = leggi(f); i = re.search(r'"appid"\s+"(\d+)"', t); n = re.search(r'"name"\s+"([^"]*)"', t); u = re.search(r'"LastPlayed"\s+"(\d+)"', t)
                if not i or not n or i[1] in visti or re.match(r"Proton |Steam Linux Runtime|Steamworks Common|SteamVR$", n[1]): continue
                visti.add(i[1]); c = f"{base}/appcache/librarycache/{i[1]}"
                dentro = sorted(glob.glob(glob.escape(c) + "/**/library_600x900*.jpg", recursive=True))
                out.append({"id": "steam:" + i[1], "nome": n[1], "da": "Steam", "copertina": primo(c + "_library_600x900.jpg", *dentro), "icona": "", "ultima": int(u[1]) if u else 0, "avvia": [*cmd, "steam://rungameid/" + i[1]]})
    return out
def heroic():
    out = []
    for base, cmd in ((VAR + "/com.heroicgameslauncher.hgl/config/heroic", ["flatpak", "run", "com.heroicgameslauncher.hgl"]), (HOME + "/.config/heroic", ["heroic"])):
        nomi = {}
        for f in glob.glob(glob.escape(base) + "/store_cache/*_library.json"):
            d = carica(f, {})
            for g in [*(d.get("library") or []), *(d.get("games") or [])]:
                if isinstance(g, dict) and g.get("app_name"): nomi[g["app_name"]] = g.get("title") or g["app_name"]
        v = [("legendary", k, x.get("title") or nomi.get(k, k)) for k, x in carica(base + "/legendaryConfig/legendary/installed.json", {}).items() if isinstance(x, dict) and not x.get("is_dlc")]
        for s in ("gog", "nile"):
            d = carica(f"{base}/{s}_store/installed.json", {}).get("installed") or []
            v += [(s, x["appName"], nomi.get(x["appName"], x["appName"])) for x in d if isinstance(x, dict) and x.get("appName") and not x.get("is_dlc")]
        out += [{"id": f"heroic:{a}", "nome": n, "da": "Heroic", "copertina": "", "icona": "", "ultima": 0, "avvia": [*cmd, f"heroic://launch/{s}/{a}"]} for s, a, n in v if re.fullmatch(r"[\w.-]+", str(a))]
    return out
def lutris():
    out = []
    for base, cmd in ((VAR + "/net.lutris.Lutris/data/lutris", ["flatpak", "run", "net.lutris.Lutris"]), (HOME + "/.local/share/lutris", ["lutris"])):
        if not os.path.isfile(base + "/pga.db"): continue
        try:
            db = sqlite3.connect(f"file:{base}/pga.db?mode=ro", uri=True, timeout=1); r = db.execute("select id, slug, name, lastplayed from games where installed = 1").fetchall(); db.close()
        except sqlite3.Error: continue
        cov = [base + "/coverart", os.path.dirname(os.path.dirname(base)) + "/cache/lutris/coverart", HOME + "/.cache/lutris/coverart"]
        out += [{"id": f"lutris:{i}", "nome": n or s, "da": "Lutris", "copertina": primo(*(f"{c}/{s}.jpg" for c in cov)), "icona": "", "ultima": int(u or 0), "avvia": [*cmd, f"lutris:rungameid/{int(i)}"]} for i, s, n, u in r]
    return out
def voce(f, lingua="it"):
    c = configparser.ConfigParser(interpolation=None, strict=False, delimiters=("=",)); c.optionxform = str
    try: c.read_string(leggi(f)); e = c["Desktop Entry"]
    except (configparser.Error, KeyError): return None
    if e.get("NoDisplay") == "true" or e.get("Hidden") == "true" or e.get("Type", "Application") != "Application": return None
    return {"nome": e.get(f"Name[{lingua}]") or e.get("Name") or "", "icona": e.get("Icon", ""), "cat": set(e.get("Categories", "").split(";")), "exec": e.get("Exec", "")}
def programmi(lingua="it"):
    out, visti = [], set()
    for d in (HOME + "/.local/share/applications", HOME + "/.local/share/flatpak/exports/share/applications", "/var/lib/flatpak/exports/share/applications", "/usr/local/share/applications", "/usr/share/applications", "/usr/games"):
        for f in sorted(glob.glob(d + "/*.desktop")):
            i = os.path.basename(f)[:-8]
            if i in visti: continue
            visti.add(i); e = voce(f, lingua)
            if not e or "Game" not in e["cat"] or i in NEG or i in COMANDI.values() or i == "orbita-giochi" or re.search(r"steam://|lutris:rungame|heroic://", e["exec"]): continue
            out.append({"id": "app:" + i, "nome": e["nome"], "da": "", "copertina": "", "icona": e["icona"], "ultima": 0, "avvia": ["gio", "launch", f]})
    return out
def windows():
    """i programmi del disco Windows: l'utente dice quali sono giochi"""
    out = []
    for f in sorted(glob.glob(HOME + "/.local/share/applications/wine/**/*.desktop", recursive=True)):
        e = voce(f)
        if e and e["nome"] and not re.search(r"uninstall|disinstalla|readme|help$|website", e["nome"], re.I): out.append({"id": "win:" + os.path.relpath(f, HOME + "/.local/share/applications/wine"), "nome": e["nome"], "da": "Windows", "copertina": "", "icona": e["icona"], "ultima": 0, "avvia": ["orbita-windows", "--avvia", f]})
    return out


# ── controller ── li legge controller.py; questo serve solo se SDL non c'è ancora. /dev/input/js*: li può leggere chi sta usando il computer, senza permessi speciali
BTN = {0x130: "a", 0x131: "b", 0x133: "x", 0x134: "y", 0x136: "l", 0x137: "r", 0x138: "zl", 0x139: "zr", 0x13a: "indietro", 0x13b: "via", 0x13c: "casa", 0x13d: "ls", 0x13e: "rs", 0x220: "su", 0x221: "giu", 0x222: "sx", 0x223: "dx"}
ASSI = {0: "lx", 1: "ly", 2: "zl", 3: "rx", 4: "ry", 5: "zr", 16: "cx", 17: "cy", 9: "zr", 10: "zl"}
def pads():
    out = []
    for p in sorted(glob.glob("/sys/class/input/js*")):
        d = os.path.realpath(p + "/device"); n = leggi(d + "/name").strip()
        if not n or re.search(r"motion|accelerom|touchpad", n, re.I): continue
        carica_ = -1; stato = ""
        for g in (d, os.path.dirname(os.path.dirname(d))):
            for b in glob.glob(glob.escape(g) + "/power_supply/*") or glob.glob(glob.escape(g) + "/device/power_supply/*"):
                c = leggi(b + "/capacity").strip(); lv = leggi(b + "/capacity_level").strip(); carica_ = int(c) if c.isdigit() else {"Full": 100, "High": 80, "Normal": 60, "Low": 20, "Critical": 5}.get(lv, -1); stato = leggi(b + "/status").strip()
            if carica_ >= 0: break
        bus = leggi(d + "/id/bustype").strip(); out.append({"js": os.path.basename(p), "nome": re.sub(r"^(Sony Interactive Entertainment|Microsoft|Nintendo Co\., Ltd\.|Sony Computer Entertainment)\s+", "", n), "carica": carica_, "incarica": stato == "Charging", "filo": bus == "0003", "id": 0, "noto": True, "mio": False, "scritte": [""] * 4})
    return out


class Pad(QObject):
    """un controller aperto: racconta tasti e levette man mano che cambiano"""
    def __init__(s, js, dico):
        super().__init__(); s.js, s.dico, s.v = js, dico, {}
        s.fd = os.open("/dev/input/" + js, os.O_RDONLY | os.O_NONBLOCK)
        na, nb = bytearray(1), bytearray(1); assi, tasti = bytearray(64), bytearray(1024)
        try: fcntl.ioctl(s.fd, 0x80016a11, na); fcntl.ioctl(s.fd, 0x80016a12, nb); fcntl.ioctl(s.fd, 0x80406a32, assi); fcntl.ioctl(s.fd, 0x84006a34, tasti)
        except OSError: os.close(s.fd); raise
        s.assi = list(assi[:na[0]]); s.tasti = list(struct.unpack("<512H", tasti)[:nb[0]])
        # senza levette 3 e 4 la destra sta su 2 e 5 (molti controller generici)
        s.nomi = dict(ASSI) if 3 in s.assi and 4 in s.assi else {**ASSI, 2: "rx", 5: "ry"}
        s.q = QSocketNotifier(s.fd, QSocketNotifier.Type.Read, s); s.q.activated.connect(s.arriva)
    def capisci(s, dati):
        for k in range(0, len(dati) - 7, 8):
            _, val, tipo, n = struct.unpack("<IhBB", dati[k:k + 8]); tipo &= 0x7f
            if tipo == 1 and n < len(s.tasti): nome = BTN.get(s.tasti[n]); val = 1. if val else 0.
            elif tipo == 2 and n < len(s.assi): nome = s.nomi.get(s.assi[n]); val = max(-1., val / 32767); val = (val + 1) / 2 if nome in ("zl", "zr") else 0. if abs(val) < .12 else val
            else: continue
            if nome: s.v[nome] = val
    def arriva(s, *_):
        try: d = os.read(s.fd, 8 * 64)
        except BlockingIOError: return
        except OSError: d = b""
        if not d: s.chiudi(); return s.dico(None)
        s.capisci(d); s.dico(dict(s.v))
    def chiudi(s):
        if s.fd >= 0: s.q.setEnabled(False); os.close(s.fd); s.fd = -1


class Giochi(QObject):
    cambiato = Signal(); padCambiati = Signal(); premuti = Signal("QVariantMap"); sistemaLetto = Signal(); lezioneCambiata = Signal(); _dopo = Signal(object)
    def __init__(self):
        super().__init__(); self._dopo.connect(lambda f: f()); self._g, self._pronto, self._win = [], False, []; self._pad, self._p, self._sis = [], None, {}; self._corre = False
        c = carica(CONF, {}); self._c = {"aggiunti": [x for x in c.get("aggiunti", []) if isinstance(x, str)], "ultima": {k: v for k, v in (c.get("ultima") or {}).items() if isinstance(v, (int, float))}, "contatore": bool(c.get("contatore"))}; self._auto = self._leggiAuto()
        self._sdl = controller.Tutti(self); self._sdl.premuti.connect(self.premuti); self._sdl.lezione.connect(self.lezioneCambiata); self._sdl.cambiati.connect(self.guardaPad)
        self._t = QTimer(self, interval=2500); self._t.timeout.connect(self.guardaPad); self._t.start(); self.guardaPad(); self.leggi(); self.leggiSistema()
    def salva(self):
        try:
            os.makedirs(os.path.dirname(CONF), exist_ok=True); t = f"{CONF}.{os.getpid()}"
            with open(t, "w", encoding="utf-8") as f: json.dump(self._c, f, ensure_ascii=False)
            os.replace(t, CONF)
        except OSError: pass

    @Slot()
    def leggi(self):
        if self._corre: return
        self._corre = True
        def go():
            v, w = [], []; l = leggi(HOME + "/.config/orbita/lingua").strip() or "it"
            for f in (steam, heroic, lutris, lambda: programmi(l), windows):
                try: r = f()
                except Exception: r = []          # noqa: una raccolta rovinata non deve nascondere le altre
                if f is windows: w = r
                else: v += r
            def fine():
                self._corre = False; self._pronto = True; self._win = w; self._tutti = v; self._unisci()
            try: self._dopo.emit(fine)
            except RuntimeError: pass
        threading.Thread(target=go, daemon=True).start()
    def _unisci(self):
        g = self._tutti + [x for x in self._win if x["id"] in self._c["aggiunti"]]
        for x in g: x["ultima"] = max(int(x["ultima"]), int(self._c["ultima"].get(x["id"], 0)))
        self._g = sorted(g, key=lambda x: (-x["ultima"], x["nome"].lower())); self.cambiato.emit()
    pronto = Property(bool, lambda s: s._pronto, notify=cambiato)
    giochi = Property("QVariantList", lambda s: [{k: v for k, v in x.items() if k != "avvia"} for x in s._g], notify=cambiato)
    daWindows = Property("QVariantList", lambda s: [{"id": x["id"], "nome": x["nome"], "icona": x["icona"], "si": x["id"] in s._c["aggiunti"]} for x in s._win], notify=cambiato)
    negozi = Property("QVariantList", lambda s: [{"id": i, "nome": n, "frase": FRASI[i], "ci": flat(i) or bool(shutil.which(COMANDI[i]))} for i, n in NEG.items()], notify=cambiato)
    contatore = Property(bool, lambda s: s._c["contatore"], notify=cambiato); auto = Property(bool, lambda s: s._auto, notify=cambiato)
    def _leggiAuto(self): return (carica(HOME + "/.config/orbita/modi.json", {}).get("gioco") or {}).get("auto", True) is not False      # la scelta vera la tiene la scrivania

    @Slot(str, bool)
    def aggiungi(self, i, si):
        a = [x for x in self._c["aggiunti"] if x != i]; self._c["aggiunti"] = a + [i] if si else a; self.salva(); self._unisci()
    @Slot(str, bool)
    def scegli(self, cosa, si):
        if cosa == "contatore": self._c[cosa] = si; self.salva()
        elif cosa == "auto": self._auto = si; self._via(["qs", "-c", "orbita", "ipc", "call", "orbita", "modoOpzione", "gioco", "auto", "true" if si else "false"])
        self.cambiato.emit()
    def _via(self, a, env=None):
        try: subprocess.Popen(a, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, env=env); return True
        except OSError: return False
    def riga(self, x):
        """il comando vero e il suo ambiente: GameMode davanti; il contatore dei fotogrammi se richiesto"""
        a = list(x["avvia"]); e = controller.ambiente(dict(os.environ)); diretto = x["da"] in ("", "Windows")
        if self._c["contatore"] and (diretto or a[0] != "flatpak") and shutil.which("mangohud"): e["MANGOHUD"] = "1"; e.setdefault("MANGOHUD_CONFIG", "fps,frametime,cpu_temp,gpu_temp,position=top-left")
        return (["gamemoderun", *a] if diretto and "/flatpak/" not in a[-1] and shutil.which("gamemoderun") else a), e
    @Slot(str, result=bool)
    def avvia(self, i):
        x = next((g for g in self._g if g["id"] == i), None)
        if not x: return False
        a, e = self.riga(x); r = self._via(a, e)
        if r: self._c["ultima"][i] = int(time.time()); self.salva(); self._unisci()
        return r
    @Slot(str)
    def negozio(self, i):
        if i not in NEG: return
        self._via(["flatpak", "run", i] if flat(i) else [COMANDI[i]] if shutil.which(COMANDI[i]) else ["orbita-negozio", "app", i])
    @Slot(str)
    def apri(self, cosa): self._via({"negozio": ["orbita-negozio", "reparto", "giochi"], "bluetooth": ["orbita-impostazioni", "bluetooth"], "windows": ["orbita-windows"]}.get(cosa, ["true"]))

    # ── controller ──
    pad = Property("QVariantList", lambda s: s._pad, notify=padCambiati)
    @Slot()
    def guardaPad(self):
        v = self._sdl.elenco if self._sdl.L else pads()
        if v != self._pad: self._pad = v; self.padCambiati.emit()
        if self._sdl.L: return
        if self._p and self._p.fd < 0: self._p = None
        if self._p and self._p.js not in [x["js"] for x in v]: self._p.chiudi(); self._p = None
        if not self._p and v:
            try: self._p = Pad(v[0]["js"], lambda d: self.premuti.emit(d or {}))
            except OSError: pass

    lezione = Property("QVariantMap", lambda s: s._sdl.lezioneOra, notify=lezioneCambiata)
    @Slot(bool)
    def attiva(self, si): self._sdl.attivo(si)
    @Slot(int)
    def insegna(self, i): self._sdl.insegna(i)
    @Slot()
    def salta(self): self._sdl.salta()
    @Slot()
    def smetti(self): self._sdl.smetti()
    @Slot(int)
    def dimentica(self, i): self._sdl.dimentica(i)

    # ── il computer è pronto? ──
    sistema = Property("QVariantMap", lambda s: s._sis, notify=sistemaLetto)
    @Slot()
    def leggiSistema(self):
        def go():
            def out(*a):
                try: return subprocess.run(a, capture_output=True, text=True, timeout=5, errors="replace", env=dict(os.environ, LC_ALL="C")).stdout
                except (OSError, subprocess.TimeoutExpired): return ""
            s = [m for m in re.findall(r"^\S+ \"(?:VGA|3D|Display)[^\"]*\" \"([^\"]*)\" \"([^\"]*)\"", out("lspci", "-mm"), re.M)]; k = s[-1] if s else ("", "")
            m = re.search(r"\[([^\]]+)\]", k[1]); marca = re.search(r"\[([^\]]+)\]", k[0]); marca = "AMD" if "AMD" in k[0] else "NVIDIA" if "NVIDIA" in k[0] else "Intel" if "Intel" in k[0] else marca[1] if marca else ""
            r = {"scheda": (marca + " " + (m[1] if m else k[1])).strip(), "vulkan": bool(glob.glob("/usr/share/vulkan/icd.d/*.json")), "potenza": bool(shutil.which("powerprofilesctl")), "gamemode": bool(shutil.which("gamemoderun")), "mangohud": bool(shutil.which("mangohud")), "regole": bool(self._sdl.L) and bool(glob.glob("/usr/lib/udev/rules.d/*steam*") + glob.glob("/lib/udev/rules.d/*steam*")), "windows": bool(shutil.which("wine")) or platform.machine() not in ("x86_64", "AMD64"), "intel": platform.machine() in ("x86_64", "AMD64")}
            def fine(): self._sis = r; self.sistemaLetto.emit()
            try: self._dopo.emit(fine)
            except RuntimeError: pass
        threading.Thread(target=go, daemon=True).start()
    @Slot()
    def prepara(self):
        """mette quello che manca (chiede la password di amministratore)"""
        def go():
            try: subprocess.run(["pkexec", "/usr/local/sbin/orbita-giochi-root"], stdin=subprocess.DEVNULL, timeout=1200)
            except (OSError, subprocess.TimeoutExpired): pass
            try: self._dopo.emit(self.leggiSistema)
            except RuntimeError: pass
        threading.Thread(target=go, daemon=True).start()
    def chiudi(self):
        if self._p: self._p.chiudi()
