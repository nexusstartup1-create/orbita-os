#!/usr/bin/python3 -I
"""Le app di Orbita: calcolatrice, file, immagini, note, programmi.   orbita-app NOME [FILE…]
Ogni app è un file QML in questa cartella; qui c'è "Sys", quello che il QML da solo non può fare."""
import atexit, hashlib, importlib.util, json, mimetypes, os, re, shutil, subprocess, sys, threading, time, urllib.parse

os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")
from PySide6.QtCore import QFileSystemWatcher, QMimeData, QMimeDatabase, QObject, Property, QSize, QTimer, QUrl, Qt, Signal, Slot
from PySide6.QtGui import QColor, QFont, QGuiApplication, QIcon, QImageReader, QPixmap, QSyntaxHighlighter, QTextCharFormat
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuick import QQuickImageProvider

HERE = os.path.dirname(os.path.abspath(__file__))
_sp = importlib.util.spec_from_file_location("lingua", os.path.join(HERE, "..", "lingua.py")); lingua = importlib.util.module_from_spec(_sp); sys.modules["lingua"] = lingua; _sp.loader.exec_module(lingua)
T = lingua.T
HOME = os.path.expanduser("~")
CONF = os.path.join(HOME, ".config", "orbita")
STATE = os.path.join(HOME, ".local/state/orbita/app")          # quello che le app ricordano da sole
VERS = os.path.join(HOME, ".local/share/orbita/versioni")       # com'erano i testi prima di ogni modifica
HEREF = os.path.join(os.environ.get("XDG_RUNTIME_DIR", ""), "orbita-app", str(os.getpid()))
APPS = {"stampa": "Stampa", "calcolatrice": "Calcolatrice", "file": "File", "immagini": "Immagini", "note": "Note", "programmi": "Programmi", "impostazioni": "Impostazioni", "ritocca": "Ritocca", "progetti": "Progetti", "scrivi": "Ufficio", "fogli": "Ufficio", "presenta": "Ufficio", "negozio": "Negozio", "monitor": "Monitor", "giochi": "Giochi", "mente": "Mente", "traccia": "Traccia", "impagina": "Impagina", "leggio": "Leggio", "onda": "Onda", "monta": "Monta"}
ACCENTS = {"blu": "#1F7CF0", "viola": "#7652F0", "verde": "#14995A", "arancio": "#EA6A0C", "rosa": "#DB3F78", "grafite": "#3B4658"}
IMAGES = (".png", ".jpg", ".jpeg", ".webp", ".gif", ".bmp", ".svg", ".tif", ".tiff", ".ico", ".avif", ".heic")
MIME = QMimeDatabase()


def read(p, d=""):
    try:
        with open(p, encoding="utf-8") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return d


def write(p, text):
    """scrive a parte e scambia: se manca la corrente resta quello di prima"""
    try:
        os.makedirs(os.path.dirname(p), mode=0o700, exist_ok=True); t = f"{p}.{os.getpid()}"
        with open(t, "w", encoding="utf-8", newline="") as f: f.write(text)
        os.chmod(t, 0o600); os.replace(t, p); return True
    except OSError: return False


def spawn(*cmd):
    try:
        subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
        return True
    except OSError:
        return False


def free(path):
    """primo nome libero: foto.png → foto (2).png; non si sovrascrive mai niente"""
    if not os.path.lexists(path):
        return path
    d, n = os.path.split(path)
    b, e = os.path.splitext(n) if not os.path.isdir(path) else (n, "")
    if b.endswith(".tar"):
        b, e = b[:-4], ".tar" + e
    i = 2
    while os.path.lexists(os.path.join(d, f"{b} ({i}){e}")):
        i += 1
    return os.path.join(d, f"{b} ({i}){e}")


def xdg(name, default):
    m = re.search(r'^XDG_%s_DIR="(.*)"' % name, read(os.path.join(HOME, ".config/user-dirs.dirs")), re.M)
    p = m[1].replace("$HOME", HOME) if m else os.path.join(HOME, default)
    return p if p.rstrip("/") != HOME else os.path.join(HOME, default)


def local(u):
    return QUrl(u).toLocalFile() if str(u).startswith("file:") else str(u)


def info(e):
    """una voce di cartella per il QML"""
    try:
        st = e.stat()
    except OSError:
        st = e.stat(follow_symlinks=False)
    d = e.is_dir()
    m = "inode/directory" if d else MIME.mimeTypeForFile(e.path, QMimeDatabase.MatchMode.MatchExtension)
    low = e.name.lower()
    return {"name": e.name, "path": e.path, "dir": d, "size": 0 if d else st.st_size, "time": int(st.st_mtime), "link": e.is_symlink(),
            "icon": "folder" if d else m.iconName(), "kind": T("Cartella") if d else m.comment() or T("File"), "pic": not d and low.endswith(IMAGES) and st.st_size < 60e6}


class Titolo(QSyntaxHighlighter):
    """nelle note la prima riga scritta è il titolo: più grande, solo da vedere"""
    def highlightBlock(self, t):
        prima = self.currentBlock().previous()
        gia = prima.isValid() and prima.userState() == 1
        if t.strip() and not gia:
            f = QTextCharFormat(); f.setFontFamilies(["Space Grotesk", "Manrope"]); f.setFontWeight(QFont.Weight.Bold); f.setProperty(QTextCharFormat.Property.FontPixelSize, 32); self.setFormat(0, len(t), f)
        elif t.lstrip().startswith(("- ", "• ", "* ")):        # i punti di un elenco nel colore di Orbita
            f = QTextCharFormat(); f.setFontWeight(QFont.Weight.Black); f.setForeground(QColor(self.accento)); self.setFormat(len(t) - len(t.lstrip()), 1, f)
        self.setCurrentBlockState(1 if gia or t.strip() else 0)


class Icons(QQuickImageProvider):
    """image://tema/NOME  → icona del tema (o del file, per i programmi Windows)"""
    def __init__(self):
        super().__init__(QQuickImageProvider.ImageType.Pixmap)

    def requestPixmap(self, name, size, want):
        name = urllib.parse.unquote(name)
        n = max(16, want.width() if want.width() > 0 else 64)
        ic = QIcon(name) if name.startswith("/") else QIcon.fromTheme(name)
        if ic.isNull():
            ic = QIcon.fromTheme("application-x-executable" if name.startswith("/") else "text-x-generic")
        p = ic.pixmap(QSize(n, n))
        if p.isNull():
            p = QPixmap(1, 1); p.fill(Qt.GlobalColor.transparent)
        return p


class Sys(QObject):
    themeChanged = Signal()
    dirChanged = Signal()
    busyChanged = Signal()
    finished = Signal(str)          # messaggio per l'utente, "" = tutto bene
    listed = Signal("QVariantList")
    opened = Signal(str)            # un'altra copia dell'app ha chiesto di aprire questo file
    _later = Signal(object)

    def __init__(self, args):
        super().__init__()
        self.args, self._busy, self._prog = args, "", 0.0
        self.watch = QFileSystemWatcher(self)
        self.watch.directoryChanged.connect(lambda _: self.soon.start())
        self.soon = QTimer(self, singleShot=True, interval=250); self.soon.timeout.connect(self.dirChanged)
        self._later.connect(lambda f: f())
        self.tw = QFileSystemWatcher([p for p in (CONF,) if os.path.isdir(p)], self)
        self.tw.directoryChanged.connect(lambda _: (self._theme(), self._lang()))
        self._theme(); self._lang()

    # ── lingua ── (testi in /usr/share/orbita/lingue, scelta in ~/.config/orbita/lingua)
    langChanged = Signal()
    def _lang(self):
        c = lingua.codice()
        if c != getattr(self, "_l", None): self._l = c; lingua.carica(c); self.langChanged.emit()
    lingua = Property(str, lambda s: s._l, notify=langChanged)
    locale = Property(str, lambda s: lingua.voce(s._l)[2], notify=langChanged)
    testi = Property("QVariantMap", lambda s: lingua.testi, notify=langChanged)
    lingue = Property("QVariantList", lambda s: lingua.elenco(), constant=True)

    # ── aspetto ──
    def _theme(self):
        t = read(os.path.join(CONF, "tema-app")).strip() == "scuro", ACCENTS.get(read(os.path.join(CONF, "accento")).strip(), ACCENTS["blu"])
        if t != getattr(self, "_t", None):
            self._t = t
            QIcon.setThemeName("Papirus-Dark" if t[0] else "Papirus")
            self.themeChanged.emit()
        k = read(os.path.join(CONF, "contrasto")).strip() == "si"
        if k != getattr(self, "_k", None): self._k = k; self.contrastoChanged.emit()
        f = os.path.exists(os.path.join(CONF, "meno-movimento"))
        if f != getattr(self, "_f", None): self._f = f; self.fermoChanged.emit()
    contrastoChanged = Signal()
    contrasto = Property(bool, lambda s: s._k, notify=contrastoChanged)
    fermoChanged = Signal()
    fermo = Property(bool, lambda s: s._f, notify=fermoChanged)          # Accessibilità → Meno movimento
    dark = Property(bool, lambda s: s._t[0], notify=themeChanged)
    accent = Property(str, lambda s: s._t[1], notify=themeChanged)
    arg = Property(str, lambda s: s.args[0] if s.args else "", constant=True)
    home = Property(str, lambda s: HOME, constant=True)
    busy = Property(str, lambda s: s._busy, notify=busyChanged)

    def _set(self, t):
        self._busy = T(t); self.busyChanged.emit()

    @Slot()
    def click(self):
        if os.path.exists("/usr/share/sounds/orbita/tasto.wav"):
            spawn("orbita-suono", "tasto")

    # ── ricordare ──
    @Slot(int, int)
    def resize(self, w, h):
        """cambia la misura della finestra già aperta: su Wayland l'app non può farlo da sé, lo chiede a Hyprland"""
        sig, run = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"), os.environ.get("XDG_RUNTIME_DIR", "")
        if not sig:
            return
        import socket
        try:
            with socket.socket(socket.AF_UNIX) as c:
                c.settimeout(0.5)
                c.connect(os.path.join(run, "hypr", sig, ".socket.sock"))
                c.sendall(f"/dispatch resizewindowpixel exact {w} {h},pid:{os.getpid()}".encode())
                c.recv(256)
        except OSError:
            pass

    @Slot(str, result=str)
    def recall(self, name): return read(os.path.join(STATE, name + ".json"))

    @Slot(str, str)
    def remember(self, name, text): write(os.path.join(STATE, name + ".json"), text)

    @Slot(str)
    def here(self, p):
        """cosa mostra adesso questa finestra: orbita-sessione la riapre lì"""
        if not os.environ.get("XDG_RUNTIME_DIR"): return
        if not getattr(self, "_here", None): atexit.register(lambda: os.path.exists(HEREF) and os.remove(HEREF)); self._here = True
        write(HEREF, p)

    # versioni di un testo: una ogni dieci minuti di lavoro (subito, se ne sparisce più di metà), per 90 giorni
    def _vdir(self, p): return os.path.join(VERS, hashlib.sha256(os.path.realpath(p).encode()).hexdigest()[:20])

    def _version(self, p, new):
        try:
            with open(p, encoding="utf-8", newline="") as f: old = f.read()
            d = self._vdir(p); have = sorted(int(n) for n in os.listdir(d) if n.isdigit()) if os.path.isdir(d) else []
            if not old.strip() or old == new or len(old) > 2e6: return
            cut = len(old) > 60 and len(new) < len(old) / 2
            if have and time.time() - have[-1] < 600 and not cut: return
            if have and read(os.path.join(d, str(have[-1]))) == old: return
            os.makedirs(VERS, mode=0o700, exist_ok=True); t = max(int(time.time()), have[-1] + 1 if have else 0); write(os.path.join(d, str(t)), old)
            for n in have[:-59] + [h for h in have if h < time.time() - 90 * 86400]:
                try: os.remove(os.path.join(d, str(n)))
                except OSError: pass
        except (OSError, UnicodeDecodeError): pass

    def versione_subito(self, p):
        """mette da parte il file com'è, senza aspettare i dieci minuti"""
        d = self._vdir(p); t = read(p); os.makedirs(VERS, mode=0o700, exist_ok=True)
        if t.strip(): write(os.path.join(d, str(int(time.time()))), t)

    @Slot(str, result="QVariantList")
    def versions(self, p):
        d = self._vdir(p)
        try: ns = sorted((int(n) for n in os.listdir(d) if n.isdigit()), reverse=True)
        except OSError: return []
        out = []
        for n in ns:
            t = read(os.path.join(d, str(n))); out.append({"id": n, "text": t, "words": len(t.split()), "line": " ".join(t.split())[:110]})
        return out

    # ── appunti ──
    @Slot(str)
    def copy(self, t): QGuiApplication.clipboard().setText(t)

    @Slot(result=str)
    def paste(self): return QGuiApplication.clipboard().text()

    @Slot("QVariantList", bool)
    def copyFiles(self, paths, cut):
        d = QMimeData(); us = [QUrl.fromLocalFile(p) for p in paths]
        d.setUrls(us)
        d.setData("x-special/gnome-copied-files", ("\n".join(["cut" if cut else "copy"] + [u.toString(QUrl.ComponentFormattingOption.FullyEncoded) for u in us])).encode())
        QGuiApplication.clipboard().setMimeData(d)

    @Slot(result=bool)
    def canPaste(self):
        d = QGuiApplication.clipboard().mimeData()
        return bool(d and d.hasUrls())

    @Slot(str)
    def pasteFiles(self, dest):
        d = QGuiApplication.clipboard().mimeData()
        if d and d.hasUrls():
            cut = bytes(d.data("x-special/gnome-copied-files")).startswith(b"cut")
            self.transfer([u.toLocalFile() for u in d.urls() if u.isLocalFile()], dest, cut)
            if cut: QGuiApplication.clipboard().clear()

    # ── cartelle ──
    @Slot(result="QVariantList")
    def places(self):
        out = [{"name": "Home", "icon": "home", "path": HOME}]
        for n, i, k, d in (("Scrivania", "desk", "DESKTOP", "Scrivania"), ("Documenti", "doc", "DOCUMENTS", "Documenti"), ("Scaricati", "down", "DOWNLOAD", "Scaricati"),
                           ("Immagini", "img", "PICTURES", "Immagini"), ("Musica", "music", "MUSIC", "Musica"), ("Video", "video", "VIDEOS", "Video")):
            p = xdg(k, d)
            if os.path.isdir(p): out.append({"name": n, "icon": i, "path": p})
        out.append({"name": "Cestino", "icon": "trash", "path": os.path.join(HOME, ".local/share/Trash/files")})
        return out

    # chiavette e dischi: li conosce orbita-dischi, lo stesso che usa la scrivania
    def drive(self, *a, t=60):
        try: return json.loads(subprocess.run(["orbita-dischi", *a], capture_output=True, text=True, timeout=t).stdout)
        except (OSError, ValueError, subprocess.TimeoutExpired): return None

    @Slot(result="QVariantList")
    def disks(self):
        out = []
        for d in self.drive("lista", t=6) or []:
            vols = [v for v in d["parti"] if v["stato"] in ("pronta", "chiusa")]
            out += [{"name": v["nome"] or (d["nome"] if len(vols) == 1 else T("Parte da %1", f"{round(v['tot'] / 1e9)} GB")), "icon": "disk", "path": v["dove"], "dev": v["dev"]} for v in vols]
        return out

    @Slot(result="QVariantList")
    def space(self):
        try: d = shutil.disk_usage(HOME); return [d.free, d.total]
        except OSError: return [0, 0]

    @Slot(str, result=int)
    def count(self, d):
        try:
            with os.scandir(d) as it: return sum(not e.name.startswith(".") for e in it)
        except OSError: return 0

    # gli ultimi file toccati nelle cartelle di casa (fuori dal filo principale: su un disco lento ci vuole un attimo)
    recentReady = Signal("QVariantList")

    @Slot()
    def recent(self):
        dirs = [p["path"] for p in self.places()[1:-1]]
        def go():
            out, left = [], 6000; coda = [(d, 0) for d in dirs]
            while coda and left > 0:
                d, k = coda.pop(0)
                try:
                    with os.scandir(d) as it:
                        for e in it:
                            left -= 1
                            if e.name.startswith((".", "~")) or e.name.endswith((".part", ".crdownload")): continue
                            try:
                                if e.is_dir(follow_symlinks=False): coda += [(e.path, k + 1)] if k < 2 else []
                                else: out.append((e.stat().st_mtime, e))
                            except OSError: pass
                except OSError: pass
            r = []
            for _, e in sorted(out, key=lambda x: -x[0])[:8]:
                try: r.append(info(e))
                except OSError: pass
            self._later.emit(lambda: self.recentReady.emit(r))
        threading.Thread(target=go, daemon=True).start()

    @Slot()
    def emptyTrash(self):
        def go():
            try: r = subprocess.run(["gio", "trash", "--empty"], capture_output=True, timeout=600).returncode
            except (OSError, subprocess.TimeoutExpired): r = 1
            self._later.emit(lambda: (self.dirChanged.emit(), self.finished.emit("Non sono riuscito a svuotare il cestino." if r else "")))
        threading.Thread(target=go, daemon=True).start()

    @Slot(str, result=str)
    def mount(self, dev):
        r = self.drive("monta", dev) or {}
        if r.get("msg"): self.finished.emit(r["msg"])
        return next((d["path"] for d in self.disks() if d["dev"] == dev), "")

    @Slot(str)
    def eject(self, dev):
        self.finished.emit((self.drive("espelli", dev, t=900) or {}).get("msg") or "Non riesco a espellere il disco. Riprova.")

    @Slot(str, bool)
    def list(self, path, hidden):
        if self.watch.directories(): self.watch.removePaths(self.watch.directories())
        try:
            with os.scandir(path) as it:
                out = []
                for e in it:
                    if hidden or not e.name.startswith("."):
                        try: out.append(info(e))
                        except OSError: pass
        except OSError as x:
            if not path.endswith("Trash/files"):
                self.finished.emit("Non hai il permesso di aprire questa cartella." if isinstance(x, PermissionError) else "Questa cartella non c'è più.")
            out = []
        else:
            self.watch.addPath(path)
        self.listed.emit(out)

    @Slot(str, str)
    def find(self, path, words):
        """cerca nelle sottocartelle, in sottofondo"""
        ws = words.lower().split(); self._find = key = object()

        def go():
            out, end = [], time.monotonic() + 8
            for d, ds, fs in os.walk(path):
                ds[:] = [x for x in ds if not x.startswith(".") and x not in ("node_modules", "__pycache__")]
                for n in ds + fs:
                    if all(w in n.lower() for w in ws): out.append(os.path.join(d, n))
                if len(out) > 300 or time.monotonic() > end or self._find is not key: break

            def show():
                if self._find is not key: return
                res = []
                for p in out[:300]:
                    try:
                        with os.scandir(os.path.dirname(p)) as it: res.append(info(next(e for e in it if e.path == p)))
                    except (OSError, StopIteration): pass
                self.listed.emit(res)
            self._later.emit(show)
        threading.Thread(target=go, daemon=True).start()

    @Slot()
    def stopFind(self): self._find = None

    @Slot(str, result=bool)
    def isDir(self, p): return os.path.isdir(p)

    @Slot(str, result=str)
    def path(self, u): return local(u)

    @Slot(str, result=str)
    def parent(self, p): return os.path.dirname(p.rstrip("/")) or "/"

    @Slot(str, str, result=str)
    def mkdir(self, d, name):
        if not name or "/" in name or name in (".", ".."): self.finished.emit("Questo nome non va bene."); return ""
        p = free(os.path.join(d, name))
        try: os.mkdir(p)
        except OSError: self.finished.emit("Qui non puoi creare cartelle."); return ""
        return p

    @Slot(str, str, result=str)
    def rename(self, p, name):
        q = os.path.join(os.path.dirname(p), name)
        if not name or "/" in name or name in (".", ".."): self.finished.emit("Questo nome non va bene."); return ""
        if q == p: return p
        if os.path.lexists(q): self.finished.emit(T("Esiste già «%1».", name)); return ""
        try: os.rename(p, q)
        except OSError: self.finished.emit("Non puoi rinominare questo elemento."); return ""
        return q

    @Slot("QVariantList")
    def trash(self, paths):
        r = subprocess.run(["gio", "trash", "--", *paths], capture_output=True, text=True)
        if r.returncode: self.finished.emit("Qualcosa non si è potuto spostare nel cestino.")
        else: spawn("orbita-suono", "cestino")

    @Slot("QVariantList", str, bool)
    def transfer(self, paths, dest, move):
        paths = [local(p) for p in paths if p]
        if self._busy: return self.finished.emit("Aspetta che finisca la copia in corso.")
        if not paths or not os.path.isdir(dest): return
        if move and all(os.path.dirname(p.rstrip("/")) == dest.rstrip("/") for p in paths): return
        real = os.path.realpath(dest)
        if any(os.path.isdir(p) and not os.path.islink(p) and (real + "/").startswith(os.path.realpath(p) + "/") for p in paths):
            return self.finished.emit("Non puoi mettere una cartella dentro sé stessa.")
        self._set("Sposto…" if move else "Copio…")

        def go():
            bad = ""
            for i, p in enumerate(paths):
                n = os.path.basename(p.rstrip("/")); q = free(os.path.join(dest, n))
                self._later.emit(lambda n=n, i=i: self._set(("→ " if move else "+ ") + f"«{n}» ({i + 1}/{len(paths)})"))
                try:
                    if move: shutil.move(p, q)
                    elif os.path.isdir(p) and not os.path.islink(p): shutil.copytree(p, q, symlinks=True)
                    else: shutil.copy2(p, q, follow_symlinks=False)
                except (OSError, shutil.Error) as x:
                    bad = "Il disco è pieno." if getattr(x, "errno", 0) == 28 else T("«%1» non si è potuto spostare del tutto." if move else "«%1» non si è potuto copiare del tutto.", n)
            self._later.emit(lambda: (self._set(""), self.finished.emit(bad), self.dirChanged.emit()))
        threading.Thread(target=go, daemon=True).start()

    @Slot(str)
    def extract(self, p):
        """estrae in una cartella nuova accanto all'archivio"""
        if self._busy: return
        n = re.sub(r"\.(zip|7z|rar|tgz|(tar\.)?(gz|xz|bz2|zst)|tar)$", "", os.path.basename(p), flags=re.I)
        q = free(os.path.join(os.path.dirname(p), n)); self._set("Estraggo…")

        def go():
            os.makedirs(q)
            tar = re.search(r"\.(tgz|tar(\.\w+)?)$", p, re.I)
            cmd = ["tar", "-xf", p, "-C", q, "--no-same-owner"] if tar else ["unzip", "-q", p, "-d", q] if p.lower().endswith(".zip") else ["7z", "x", "-y", "-o" + q, p]
            try: ok = subprocess.run(cmd, capture_output=True, stdin=subprocess.DEVNULL).returncode in (0, 1) and bool(os.listdir(q))
            except OSError: ok = False
            if not ok: shutil.rmtree(q, ignore_errors=True)
            self._later.emit(lambda: (self._set(""), self.finished.emit("" if ok else "Non riesco ad aprire questo archivio."), self.dirChanged.emit()))
        threading.Thread(target=go, daemon=True).start()

    @Slot(str)
    def open(self, p):
        if os.path.isdir(p): spawn(sys.executable, "-I", os.path.abspath(__file__), "file", p)
        elif p.lower().endswith((".exe", ".msi", ".bat", ".lnk")): spawn("orbita-windows", p)
        elif p.lower().endswith((".dmg", ".pkg")): spawn("orbita-mac", p)
        elif p.lower().endswith(".monta"): spawn("orbita-monta", p)
        else: spawn("gio", "open", p)

    @Slot(str, str)
    def openWith(self, app, p): spawn(app, *([p] if p else []))

    # ── immagini ──
    @Slot(str, result="QVariantList")
    def pictures(self, d):
        try:
            with os.scandir(d) as it: out = [(e.stat().st_mtime, e.path) for e in it if e.name.lower().endswith(IMAGES) and not e.name.startswith(".") and e.is_file()]
        except OSError: return []
        return [p for _, p in sorted(out, reverse=True)][:3000]

    # data e proporzioni di ogni foto, per il mosaico: le misure si ricordano, quelle nuove arrivano un attimo dopo
    albumReady = Signal(str, "QVariantList")

    @Slot(str)
    def album(self, d):
        foto = self.pictures(d); f = os.path.join(STATE, "misure.json")
        def go():
            try: note = json.loads(read(f, "{}"))
            except ValueError: note = {}
            def manda(): L = [{"path": p, "time": t, "k": note.get(c) or 1.5} for p, t, c in righe]; self._later.emit(lambda: self.albumReady.emit(d, L))
            righe = []
            for p in foto:
                try: t = int(os.path.getmtime(p)); righe.append((p, t, f"{p}|{t}"))
                except OSError: pass
            manda(); nuove = [(p, c) for p, _, c in righe if c not in note]
            for p, c in nuove:
                r = QImageReader(p); s = r.size(); k = s.width() / s.height() if s.isValid() and s.height() else 1.5
                if r.transformation().value & 4: k = 1 / k         # foto fatta col telefono in verticale
                note[c] = round(k, 3)
            if nuove: manda(); write(f, json.dumps(dict(list(note.items())[-12000:])))
        threading.Thread(target=go, daemon=True).start()

    @Slot(str, result=str)
    def about(self, p):
        try: n = os.path.getsize(p)
        except OSError: return ""
        s = QImageReader(p).size()
        return (f"{s.width()} × {s.height()} · " if s.isValid() else "") + (f"{n / 1e6:.1f} MB".replace(".", "," if self._l != "en" else ".") if n > 1e6 else f"{max(1, n // 1000)} kB")

    @Slot(result=str)
    def picturesDir(self): return xdg("PICTURES", "Immagini")

    @Slot(str, result=str)
    def url(self, p): return QUrl.fromLocalFile(p).toString(QUrl.ComponentFormattingOption.FullyEncoded)

    # ── note: file di testo in Documenti/Note ──
    @Slot("QVariant")
    def titolo(self, doc): Titolo.accento = self._t[1]; self._tit = Titolo(doc.textDocument())

    @Slot(result=str)
    def notesDir(self):
        d = os.path.join(xdg("DOCUMENTS", "Documenti"), "Note"); os.makedirs(d, exist_ok=True); return d

    @Slot(result="QVariantList")
    def notes(self):
        d, out = self.notesDir(), []
        for n in os.listdir(d):
            p = os.path.join(d, n)
            if n.endswith((".txt", ".md")) and os.path.isfile(p):
                t = read(p)[:4000]; ls = [x.strip("# \t") for x in t.splitlines() if x.strip("# \t")]
                out.append({"path": p, "title": ls[0][:80] if ls else T("Nota senza titolo"), "body": " ".join(ls[1:4])[:120], "time": int(os.path.getmtime(p)), "text": t.lower()})
        return sorted(out, key=lambda x: -x["time"])

    @Slot(result=str)
    def newNote(self):
        p = free(os.path.join(self.notesDir(), time.strftime("Nota %Y-%m-%d %H.%M.txt")))
        with open(p, "w", encoding="utf-8"): pass
        return p

    @Slot(str, result="QVariantMap")
    def load(self, p):
        try:
            if os.path.getsize(p) > 5e6: return {"ok": False, "why": "Il file è troppo grande per Note."}
            with open(p, encoding="utf-8", newline="") as f: return {"ok": True, "text": f.read(), "write": os.access(p, os.W_OK)}
        except UnicodeDecodeError: return {"ok": False, "why": "Questo non è un file di testo."}
        except OSError: return {"ok": False, "why": "Il file non si apre."}

    @Slot(str, str, result=bool)
    def save(self, p, text):
        """scrive a parte e scambia, tenendo permessi e collegamenti: se manca la corrente resta il file di prima"""
        p = os.path.realpath(p); tmp = f"{p}.orbita-{os.getpid()}"; self._version(p, text)
        try:
            with open(tmp, "w", encoding="utf-8", newline="") as f: f.write(text); f.flush(); os.fsync(f.fileno())
            if os.path.exists(p): shutil.copymode(p, tmp)
            os.replace(tmp, p); return True
        except OSError:
            try: os.remove(tmp)
            except OSError: pass
            self.finished.emit("Non riesco a salvare: il disco è pieno o il file è protetto."); return False

    # ── programmi Windows ──
    @Slot()
    def programs(self):
        def go():
            try: r = json.loads(subprocess.run(["orbita-windows", "--elenco"], capture_output=True, text=True, timeout=30).stdout)
            except (OSError, ValueError, subprocess.TimeoutExpired): r = {"pronto": False, "programmi": []}
            self._later.emit(lambda: self.programsReady.emit(r))
        threading.Thread(target=go, daemon=True).start()
    programsReady = Signal("QVariantMap")

    @Slot("QVariantList")
    def windows(self, args): spawn("orbita-windows", *[local(a) for a in args])


# ── un'app già pronta ── tutto il lento (caricare Qt e il QML) è già fatto: aspetta solo di sapere quale app deve diventare
PRONTA = os.path.join(os.environ.get("XDG_RUNTIME_DIR", ""), "orbita-app.pronta")
def memoria():
    m = dict(re.findall(r"^(MemTotal|MemAvailable):\s+(\d+)", read("/proc/meminfo"), re.M)); return int(m.get("MemTotal", 0)) / 1e6, int(m.get("MemAvailable", 0)) / 1e6
def firma(): return max((os.path.getmtime(os.path.join(d, f)) for d in (HERE, HERE + "/ui", HERE + "/ufficio", HERE + "/mente", HERE + "/ritocca", HERE + "/traccia", HERE + "/impagina", HERE + "/leggio", HERE + "/onda", HERE + "/monta") for f in os.listdir(d) if f.endswith((".py", ".qml"))), default=0)
def prepara_prossima():
    t, l = memoria()
    if os.environ.get("ORBITA_FOTO") or not os.environ.get("WAYLAND_DISPLAY") or t < 3.5 or l < 1 or os.path.exists(os.path.join(CONF, "senza-app-pronta")): return
    spawn("nice", "-n", "10", "python3", "-I", os.path.abspath(__file__), "--pronta", " " * 4000)      # gli spazi: posto per scriverci poi il nome dell'app
def cambia_nome(args):
    """ps, pgrep e orbita-sessione vedono il comando vero, non quello dell'attesa"""
    try:
        import ctypes
        f = read("/proc/self/stat").rsplit(")", 1)[1].split(); a, b = int(f[45]), int(f[46]); t = b"\0".join(os.fsencode(x) for x in ("python3", "-I", os.path.abspath(__file__), *args))[:b - a - 1]
        ctypes.memmove(a, t.ljust(b - a, b"\0"), b - a)
    except (OSError, ValueError, IndexError): pass
def attendi(app, e):
    """→ (nome, argomenti) quando qualcuno chiede un'app; esce se non serve più"""
    import socket
    from PySide6.QtCore import QSocketNotifier
    from PySide6.QtQml import QQmlComponent
    s = socket.socket(socket.AF_UNIX); prova = socket.socket(socket.AF_UNIX)
    try: prova.connect(PRONTA); sys.exit(0)                     # ce n'è già una
    except OSError: pass
    prova.close()
    try: os.unlink(PRONTA)
    except OSError: pass
    nata = firma(); tieni = []
    for n in ("File", "Note", "Impostazioni", "Progetti"):
        c = QQmlComponent(e, QUrl.fromLocalFile(os.path.join(HERE, n + ".qml"))); tieni.append(c); app.processEvents()
    os.umask(0o077); s.bind(PRONTA); s.listen(4); s.setblocking(False); esito = []; mio = os.stat(PRONTA).st_ino
    def via():
        try:
            if os.stat(PRONTA).st_ino == mio: os.unlink(PRONTA)
        except OSError: pass
        s.close()
    def arriva():
        try: c, _ = s.accept()
        except OSError: return
        try:
            c.settimeout(0.3); b = b""
            while not b.endswith(b"\0\0fine"):
                k = c.recv(65536)
                if not k: return
                b += k
            d, w, *a = [os.fsdecode(x) for x in b[:-6].split(b"\0")]
            if a[0] not in APPS or w != os.environ.get("WAYLAND_DISPLAY") or firma() != nata: c.sendall(b"no"); via(); os._exit(0)      # aggiornata nel frattempo: si parte da zero
            via(); c.sendall(b"si"); esito[:] = [d, a]; app.quit()
        except (OSError, IndexError, ValueError): pass
        finally: c.close()
    q = QSocketNotifier(s.fileno(), QSocketNotifier.Type.Read); q.activated.connect(arriva)
    def vale():                                                  # poca memoria, o il segnaposto non è più suo: se ne va
        try: ok = os.stat(PRONTA).st_ino == mio and firma() == nata and memoria()[1] > 0.6
        except OSError: ok = False
        if not ok: via(); os._exit(0)
    t = QTimer(); t.timeout.connect(vale); t.start(60000)
    app.exec(); q.setEnabled(False); t.stop()
    if not esito: via(); os._exit(0)
    try: os.setpriority(os.PRIO_PROCESS, 0, 0)
    except OSError: pass
    d, a = esito
    try: os.chdir(d)
    except OSError: pass
    cambia_nome(a); return a


def ascolta_ordini(app, w, nome):
    """la voce parla qui: una riga ["cosa", "dati"] → la funzione voce() della finestra → quello che risponde (null: non si può).
    La cartella è solo di chi usa il computer (0700)"""
    import socket
    from PySide6.QtCore import QSocketNotifier
    d = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/nessuna", "orbita-ordini"); p = os.path.join(d, f"orbita-{nome}.{os.getpid()}"); s = socket.socket(socket.AF_UNIX)
    try:
        os.makedirs(d, mode=0o700, exist_ok=True)
        if os.stat(d).st_uid != os.getuid(): return
        if os.path.exists(p): os.unlink(p)
        s.bind(p); s.listen(4); s.setblocking(False)
    except OSError: s.close(); return
    def via():
        try: os.unlink(p)
        except OSError: pass
    atexit.register(via)
    def arriva():
        try: c, _ = s.accept()
        except OSError: return
        with c:
            try:
                c.settimeout(.5); b = b""
                while not b.endswith(b"\n") and len(b) < 200000 and (k := c.recv(65536)): b += k
                cosa, dati = json.loads(b)
                if cosa in ("vedi", "premi", "doppio", "riempi", "scorri"):        # Astro guarda la finestra e ci lavora
                    sp = sys.modules.get("occhi")
                    if not sp: x = importlib.util.spec_from_file_location("occhi", os.path.join(HERE, "occhi.py")); sp = importlib.util.module_from_spec(x); x.loader.exec_module(sp); sys.modules["occhi"] = sp
                    r = sp.occhi(w, cosa, str(dati))
                else: r = w.voce(str(cosa), str(dati)) if hasattr(w, "voce") else None
                r = r.toVariant() if hasattr(r, "toVariant") else r
                c.sendall(json.dumps(r if isinstance(r, str) else None).encode() + b"\n")
            except (OSError, ValueError): pass
    q = QSocketNotifier(s.fileno(), QSocketNotifier.Type.Read, app); q.activated.connect(arriva); app._ordini = (s, q)


def main():
    if sys.argv[1:] == ["--prepara"]: return prepara_prossima()
    argv = sys.argv[1:]; pronta = argv[:1] == ["--pronta"]
    if not pronta and (not argv or argv[0] not in APPS): sys.exit(__doc__ + "\nApp: " + ", ".join(APPS))
    app = QGuiApplication(sys.argv[:1]); app.setApplicationName("orbita-app"); app.setQuitOnLastWindowClosed(True)
    s = Sys([]); e = QQmlApplicationEngine()
    e.addImageProvider("tema", Icons())
    e.rootContext().setContextProperty("Sys", s)
    if pronta: argv = attendi(app, e)
    name = argv[0]
    s.args = [os.path.abspath(local(a)) if name not in ("calcolatrice", "impostazioni", "progetti", "monitor", "negozio", "giochi", "mente") else a for a in argv[1:]]
    app.setApplicationName(f"orbita-{name}"); app.setDesktopFileName(f"orbita-{name}")
    app.setWindowIcon(QIcon.fromTheme(f"orbita-{name}"))
    extra = {"stampa": ("foglio_stampa", "Sta", "Stampa"), "impostazioni": ("sistema", "Set", "Impostazioni"), "ritocca": ("foglio", "", ""), "progetti": ("officina", "Off", "Officina"), "scrivi": ("ufficio", "Uff", "Ufficio"), "fogli": ("ufficio", "Uff", "Ufficio"), "presenta": ("ufficio", "Uff", "Ufficio"), "negozio": ("negozio", "Neg", "Negozio"), "monitor": ("monitor", "Mon", "Monitor"), "giochi": ("giochi", "Gio", "Giochi"), "mente": ("mente", "Men", "Mente"), "traccia": ("traccia", "Tra", "Traccia"), "impagina": ("impagina", "Imp", "Impagina"), "leggio": ("leggio", "Leg", "Leggio"), "onda": ("onda", "Ond", "Onda"), "monta": ("monta", "Mnt", "Monta")}.get(name)
    if extra:                                # il pezzo di Python che serve solo a quest'app
        sp = importlib.util.spec_from_file_location(extra[0], os.path.join(HERE, extra[0] + ".py")); mod = importlib.util.module_from_spec(sp); sp.loader.exec_module(mod)
        if extra[1]: s.extra = getattr(mod, extra[2])(*([name] if extra[0] == "ufficio" else [])); e.rootContext().setContextProperty(extra[1], s.extra)
        if name == "mente": s.extra.sys = s
        if name == "leggio": e.addImageProvider("leggio", s.extra.disegni)
        if name == "monta": e.addImageProvider("onda", s.extra.onde); s.extra.argomenti = s.args
        if extra[0] in ("ufficio", "traccia", "onda"): os.environ["QSG_RENDER_LOOP"] = "basic"      # le pagine le disegna Python: con il disegno in un filo a parte i due possono aspettarsi a vicenda per sempre
        if extra[0] == "ufficio":
            e.addImageProvider("ufficio", s.extra.strati)
    e.load(QUrl.fromLocalFile(os.path.join(HERE, APPS[name] + ".qml")))
    if not e.rootObjects(): sys.exit(1)
    ascolta_ordini(app, e.rootObjects()[0], name)
    if os.environ.get("ORBITA_FOTO"):        # prove: fotografa la finestra ed esci
        w = e.rootObjects()[0]
        QTimer.singleShot(int(os.environ.get("ORBITA_ATTESA", "1200")), lambda: (w.grabWindow().save(os.environ["ORBITA_FOTO"]), app.quit()))
    dopo = QTimer(app, singleShot=True, interval=2500); dopo.timeout.connect(prepara_prossima); dopo.start()
    r = app.exec()
    if dopo.isActive(): prepara_prossima()      # chiusa quasi subito: la prossima si prepara lo stesso
    if hasattr(getattr(s, "extra", None), "chiudi"): s.extra.chiudi(); atexit._run_exitfuncs(); os._exit(r)      # il motore dei documenti non sa spegnersi in fretta: salvato tutto, si esce
    del e; return r


if __name__ == "__main__":
    sys.exit(main())
