#!/usr/bin/python3 -I
# Cometa: il browser di Orbita.
# Motore Chromium (QtWebEngine), interfaccia in QML (qml/Main.qml).
# Questo file prepara la parte di sicurezza, che in QML non si può fare:
#   - blocco di tracker e pubblicità (blocklist.txt + lista scaricata in fase di build)
#   - HTTPS sempre: le pagine http vengono portate su https (eccezioni per sito)
#   - cookie di terze parti bloccati, Do Not Track e Global Privacy Control
#   - user agent di Chrome normale (meno impronta digitale del "QtWebEngine/x.y")
#   - profilo privato separato, senza niente salvato su disco
import json
import os
import re
import sys
import time
import ipaddress
import socket
import threading
import urllib.parse
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)          # con -I la nostra cartella non c'è
TOR = "--tor-dentro" in sys.argv   # siamo il browser della finestra Tor (tor.py spiega come è fatta)
if TOR:
    import tor as torlib
    os.environ["QTWEBENGINE_CHROMIUM_FLAGS"] = torlib.flags(torlib.settings()["livello"])

# Opzioni di Chromium: vanno impostate prima di creare l'applicazione.
os.environ.setdefault("QTWEBENGINE_CHROMIUM_FLAGS", " ".join([
    "--webrtc-ip-handling-policy=default_public_interface_only",  # niente IP locali via WebRTC
    "--no-pings",                                                  # niente <a ping>
    "--disable-background-networking",
    "--disable-domain-reliability",
    "--disable-breakpad",
    "--enable-features=ReducedReferrerGranularity",
]))
os.environ.setdefault("QT_QUICK_CONTROLS_STYLE", "Basic")

from PySide6.QtCore import QLocale, QObject, QUrl, Signal, Slot, Property, QStandardPaths, QTimer, QCoreApplication, Qt
from PySide6.QtGui import QGuiApplication, QIcon, QImage
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtNetwork import QLocalServer, QNetworkAccessManager, QNetworkProxy, QNetworkRequest
from PySide6.QtWebEngineQuick import QtWebEngineQuick, QQuickWebEngineProfile
from PySide6.QtWebEngineCore import QWebEngineUrlRequestInterceptor, QWebEngineUrlRequestInfo, qWebEngineChromiumVersion

HOME = os.path.expanduser("~")
CONF = os.path.join(os.environ.get("XDG_CONFIG_HOME", os.path.join(HOME, ".config")), "cometa")
DATA = os.path.join(os.environ.get("XDG_DATA_HOME", os.path.join(HOME, ".local", "share")), "cometa")

# La versione vera del motore, scritta come la scrivono tutti i browser fatti con Chromium: il "QtWebEngine" in più
# faceva dire ad alcuni siti che il browser non è sicuro o non è supportato.
ENGINE = qWebEngineChromiumVersion()
UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/%s.0.0.0 Safari/537.36" % ENGINE.split(".")[0]

ACCENTS = {
    "blu": "#1F7CF0", "viola": "#7652F0", "verde": "#14995A",
    "arancio": "#EA6A0C", "rosa": "#DB3F78", "grafite": "#3B4658",
}


def read(path, default=""):
    try:
        with open(path, encoding="utf-8") as f:
            return f.read()
    except OSError:
        return default


def load_json(name, default):
    if TOR:                       # la finestra Tor non sa niente di quello che fai in quella normale
        return default
    try:
        with open(os.path.join(CONF, name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return default


def save_json(name, value):
    if TOR:                       # e non lascia niente su disco
        return
    os.makedirs(CONF, exist_ok=True)
    tmp = os.path.join(CONF, name + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=1)
    os.replace(tmp, os.path.join(CONF, name))


def load_blocklist():
    """Domini da bloccare: lista fornita con Cometa + lista scaricata in fase di build."""
    domains = set()
    for path in (os.path.join(HERE, "blocklist.txt"), os.path.join(HERE, "blocklist-extra.txt"),
                 os.path.join(CONF, "blocca.txt")):
        for line in read(path).splitlines():
            line = line.split("#", 1)[0].strip().lower()
            if not line:
                continue
            parts = line.split()
            d = parts[-1] if len(parts) > 1 else parts[0]   # accetta anche il formato hosts
            if "." in d and d not in ("localhost", "0.0.0.0"):
                domains.add(d.lstrip("."))
    return domains


def is_local(host):
    if host in ("localhost", "") or host.endswith(".local") or host.endswith(".localhost"):
        return True
    try:
        ip = ipaddress.ip_address(host.strip("[]"))
        return ip.is_private or ip.is_loopback or ip.is_link_local
    except ValueError:
        return False


def registrable(host):
    """Dominio "principale" approssimato (example.co.uk -> example.co.uk, a.b.example.com -> example.com)."""
    parts = host.split(".")
    if len(parts) <= 2:
        return host
    if len(parts[-1]) == 2 and parts[-2] in ("co", "com", "org", "net", "gov", "ac", "edu"):
        return ".".join(parts[-3:])
    return ".".join(parts[-2:])


def _fuori(url):
    """solo pagine web vere: niente file:// e niente apparecchi della rete di casa, se una pagina li indica come icona"""

    u = urllib.parse.urlparse(url)
    if u.scheme not in ("http", "https") or not u.hostname: raise ValueError("indirizzo non ammesso")
    for x in socket.getaddrinfo(u.hostname, None):
        if not ipaddress.ip_address(x[4][0].split("%")[0]).is_global: raise ValueError("indirizzo non ammesso")


class _SoloFuori(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl): _fuori(newurl); return super().redirect_request(req, fp, code, msg, headers, newurl)
    def http_request(self, req): _fuori(req.full_url); return req
    https_request = http_request


class Guard(QWebEngineUrlRequestInterceptor):
    """Guarda ogni richiesta prima che parta."""

    def __init__(self, browser):
        super().__init__()
        self.b = browser

    def interceptRequest(self, info: QWebEngineUrlRequestInfo):
        url = info.requestUrl()
        host = url.host().lower()
        first = info.firstPartyUrl().host().lower()
        if TOR and (is_local(host) and url.scheme() in ("http", "https", "ws", "wss")):
            info.block(True)      # dal browser Tor non si guarda nella rete di casa
            return
        if not TOR:
            info.setHttpHeader(b"DNT", b"1")
            info.setHttpHeader(b"Sec-GPC", b"1")

        # HTTPS sempre, per la pagina principale
        if (self.b.httpsOnly and url.scheme() == "http" and not is_local(host) and not host.endswith(".onion")
                and info.resourceType() == QWebEngineUrlRequestInfo.ResourceType.ResourceTypeMainFrame
                and host not in self.b.httpAllowed):
            u = QUrl(url)
            u.setScheme("https")
            if u.port() == 80:
                u.setPort(-1)
            info.redirect(u)
            return

        # tracker: mai la pagina principale, mai i siti in eccezione
        if (not self.b.blockTrackers or first in self.b.shieldOff
                or info.resourceType() == QWebEngineUrlRequestInfo.ResourceType.ResourceTypeMainFrame):
            return
        if registrable(host) == registrable(first):
            return
        if self.b.isTracker(host):
            info.block(True)
            self.b.countBlocked(first, host)


class Icons(QObject):
    """Le icone vere dei siti per i riquadri della nuova scheda.

    Cerca l'icona sul sito stesso (apple-touch-icon, poi <link rel=icon>, poi /favicon.ico),
    senza cookie e senza passare da servizi terzi, e la tiene in ~/.cache/cometa/icone.
    Le icone dei siti predefiniti sono già nella ISO, così funzionano anche senza rete.
    """
    changed = Signal()
    BUNDLED = os.environ.get("COMETA_ICONE") or "/usr/share/cometa/icone"
    CACHE = os.path.join(os.environ.get("XDG_CACHE_HOME", os.path.join(HOME, ".cache")), "cometa", "icone")

    def __init__(self):
        super().__init__()
        self._pending = set()
        self._rev = 0
        self.changed.connect(self._bump)

    def _bump(self):
        self._rev += 1

    @staticmethod
    def host_of(url):
        h = (urllib.parse.urlsplit(url).hostname or "").lower()
        return h[4:] if h.startswith("www.") else h

    @staticmethod
    def find(host):
        for d in (Icons.CACHE, Icons.BUNDLED):
            for kind in ("piena", "piccola"):
                f = os.path.join(d, f"{host}.{kind}.png")
                if os.path.isfile(f):
                    return f, kind == "piena"
        return None, False

    @Slot(str, int, result="QVariantMap")
    def get(self, url, rev=0):
        host = self.host_of(url)
        if not host or urllib.parse.urlsplit(url).scheme not in ("http", "https"):
            return {}
        f, full = self.find(host)
        if f:
            return {"src": QUrl.fromLocalFile(f).toString(), "full": full}
        if host not in self._pending and not os.path.exists(os.path.join(self.CACHE, host + ".nessuna")):
            self._pending.add(host)
            threading.Thread(target=self._fetch, args=(url, host), daemon=True).start()
        return {}

    @Property(int, notify=changed)
    def rev(self):
        return self._rev

    @staticmethod
    def _get(url, limit=1_500_000):
        req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Language": "it,en;q=0.8"})
        _fuori(url)
        with urllib.request.build_opener(_SoloFuori).open(req, timeout=8) as r:
            return r.geturl(), r.read(limit)

    @staticmethod
    def candidates(page_url, html):
        out = []
        for tag in re.findall(r"<link\b[^>]*>", html, re.I):
            rel = (re.search(r'rel\s*=\s*["\']([^"\']+)', tag, re.I) or [None, ""])[1].lower()
            href = (re.search(r'href\s*=\s*["\']([^"\']+)', tag, re.I) or [None, ""])[1]
            if not href or "icon" not in rel or "mask" in rel:
                continue
            sizes = re.findall(r"(\d+)x\d+", (re.search(r'sizes\s*=\s*["\']([^"\']+)', tag, re.I) or [None, ""])[1])
            size = max([int(x) for x in sizes] or [180 if "apple" in rel else 32])
            score = size + (1000 if "apple" in rel else 0) - (2000 if href.endswith(".svg") else 0)
            out.append((score, urllib.parse.urljoin(page_url, href)))
        out.sort(reverse=True)
        base = urllib.parse.urljoin(page_url, "/")
        return [u for _, u in out] + [base + "apple-touch-icon.png", base + "favicon.ico"]

    @staticmethod
    def fetch_to(url, host, folder):
        """Scarica l'icona migliore e la salva come host.piena.png (quadrata, a tutta superficie)
        o host.piccola.png (da mettere su un fondo bianco). Ritorna il file o None."""
        try:
            page, raw = Icons._get(url)
            html = raw.decode("utf-8", "replace")
        except Exception:
            page, html = url, ""
        for cand in Icons.candidates(page, html)[:6]:
            try:
                _, data = Icons._get(cand, 600_000)
            except Exception:
                continue
            img = QImage()
            if not img.loadFromData(data) or img.width() < 16:
                continue
            if img.width() > 192:
                img = img.scaled(192, 192, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            w, h = img.width(), img.height()
            corners = [img.pixelColor(x, y).alpha() for x, y in ((1, 1), (w - 2, 1), (1, h - 2), (w - 2, h - 2))]
            full = w >= 96 and abs(w - h) <= 2 and min(corners) == 255
            os.makedirs(folder, exist_ok=True)
            f = os.path.join(folder, f"{host}.{'piena' if full else 'piccola'}.png")
            img.save(f, "PNG")
            return f
        return None

    def _fetch(self, url, host):
        if not self.fetch_to(url, host, self.CACHE):
            try:
                os.makedirs(self.CACHE, exist_ok=True)
                open(os.path.join(self.CACHE, host + ".nessuna"), "w").close()
            except OSError:
                pass
        self.changed.emit()


class Browser(QObject):
    """L'oggetto "cometa" che la QML vede: impostazioni, preferiti, cronologia, contatori."""
    blocked = Signal(str, str)            # sito, dominio bloccato
    favoritesChanged = Signal()
    openRequested = Signal("QVariantList", bool)   # link aperti da altre app
    settingsChanged = Signal()
    totalChanged = Signal()
    ntpChanged = Signal()
    weatherChanged = Signal()

    def __init__(self):
        super().__init__()
        self.trackers = load_blocklist()
        s = load_json("impostazioni.json", {})
        self._https = s.get("httpsSempre", True)
        self._block = s.get("bloccaTracker", True)
        self._clearOnExit = s.get("cancellaAllaChiusura", False)
        self._search = s.get("ricerca", "duckduckgo")
        self._theme = s.get("tema", "chiaro")
        self._ntp = {"sfondo": "nasa", "statistiche": True, "orologio": True, "siti": True, "recenti": True}
        self._ntp.update(s.get("nuovaScheda", {}))
        self._weather = {}
        self._net = QNetworkAccessManager(self)
        self._weatherAt = 0
        self.shieldOff = set(s.get("scudoSpento", []))
        self.httpAllowed = set(s.get("httpConsentito", []))
        self._favorites = load_json("preferiti.json", [
            {"title": "Wikipedia", "url": "https://it.wikipedia.org"},
            {"title": "YouTube", "url": "https://www.youtube.com"},
            {"title": "Gmail", "url": "https://mail.google.com"},
            {"title": "GitHub", "url": "https://github.com"},
            {"title": "OpenStreetMap", "url": "https://www.openstreetmap.org"},
            {"title": "Flathub", "url": "https://flathub.org"},
        ])
        self._history = load_json("cronologia.json", [])
        st = load_json("statistiche.json", {})
        today = time.strftime("%Y-%m-%d")
        self._today = st.get("oggi", 0) if st.get("giorno") == today else 0
        self._total = st.get("totale", 0)
        self._dirty = False
        self._saver = QTimer(self, interval=4000, singleShot=True)
        self._saver.timeout.connect(self._flush)

    # ── tracker ──
    def isTracker(self, host):
        h = host
        while True:
            if h in self.trackers:
                return True
            i = h.find(".")
            if i < 0:
                return False
            h = h[i + 1:]

    def countBlocked(self, site, host):
        self._today += 1
        self._total += 1
        self.blocked.emit(site, host)
        self.totalChanged.emit()
        self._dirty = True
        if not self._saver.isActive():
            self._saver.start()

    def _flush(self):
        if self._dirty:
            save_json("statistiche.json", {"giorno": time.strftime("%Y-%m-%d"), "oggi": self._today, "totale": self._total})
            self._dirty = False

    @Property(int, notify=totalChanged)
    def blockedToday(self):
        return self._today

    @Property(int, notify=totalChanged)
    def blockedTotal(self):
        return self._total

    @Property(int, constant=True)
    def trackerCount(self):
        return len(self.trackers)

    # ── impostazioni ──
    def _saveSettings(self):
        save_json("impostazioni.json", {
            "httpsSempre": self._https, "bloccaTracker": self._block,
            "cancellaAllaChiusura": self._clearOnExit, "ricerca": self._search, "tema": self._theme,
            "nuovaScheda": self._ntp,
            "scudoSpento": sorted(self.shieldOff), "httpConsentito": sorted(self.httpAllowed),
        })
        self.settingsChanged.emit()

    def _get_https(self):
        return self._https

    def _set_https(self, v):
        self._https = bool(v)
        self._saveSettings()
    httpsOnly = Property(bool, _get_https, _set_https, notify=settingsChanged)

    def _get_block(self):
        return self._block

    def _set_block(self, v):
        self._block = bool(v)
        self._saveSettings()
    blockTrackers = Property(bool, _get_block, _set_block, notify=settingsChanged)

    def _get_clear(self):
        return self._clearOnExit

    def _set_clear(self, v):
        self._clearOnExit = bool(v)
        self._saveSettings()
    clearOnExit = Property(bool, _get_clear, _set_clear, notify=settingsChanged)

    # ── schede aperte: si ricordano sempre, quelle private mai ──
    @Slot(result="QVariantMap")
    def loadTabs(self):
        t = load_json("schede.json", {})
        ok = [x for x in t.get("schede", []) if isinstance(x, dict) and str(x.get("url", "")).startswith(("http://", "https://", "file://"))][:60] if isinstance(t, dict) else []
        return {"schede": ok, "attiva": int(t.get("attiva", 0)) if ok else 0}

    @Slot("QVariantList", int)
    def saveTabs(self, tabs, current):
        try:
            if self._clearOnExit:
                tabs = []
            save_json("schede.json", {"schede": [dict(t) for t in tabs], "attiva": current})
            os.chmod(os.path.join(CONF, "schede.json"), 0o600)
        except OSError:
            pass

    def _get_search(self):
        return self._search

    def _set_search(self, v):
        self._search = str(v)
        self._saveSettings()
    searchEngine = Property(str, _get_search, _set_search, notify=settingsChanged)

    def _get_theme(self):
        return self._theme

    def _set_theme(self, v):
        self._theme = "scuro" if v == "scuro" else "chiaro"
        self._saveSettings()
    theme = Property(str, _get_theme, _set_theme, notify=settingsChanged)

    # ── nuova scheda: sfondo, statistiche, orologio, meteo, preferiti ──
    @Property("QVariantMap", notify=ntpChanged)
    def ntp(self):
        return self._ntp

    @Slot(str, "QVariant")
    def setNtp(self, key, value):
        self._ntp = dict(self._ntp)
        self._ntp[key] = value
        self._saveSettings()
        self.ntpChanged.emit()

    @Property(str, notify=ntpChanged)
    def wallpaper(self):
        bg = self._ntp.get("sfondo", "nasa")
        if bg == "mia":
            for ext in ("png", "jpg", "jpeg", "webp"):
                p = os.path.join(CONF, "sfondo." + ext)
                if os.path.isfile(p):
                    return QUrl.fromLocalFile(p).toString() + "?" + str(int(os.path.getmtime(p)))
        if bg in ("orbita", "mia"):
            for p in (os.environ.get("COMETA_SFONDO", ""), "/usr/share/backgrounds/orbita/orbita.png"):
                if p and os.path.isfile(p):
                    return QUrl.fromLocalFile(p).toString()
        return ""

    # foto della NASA a rotazione (una diversa a ogni nuova scheda)
    @Property("QVariantList", constant=True)
    def photos(self):
        d = os.environ.get("COMETA_FOTO") or "/usr/share/cometa/sfondi"
        try:
            with open(os.path.join(d, "crediti.json"), encoding="utf-8") as f:
                items = json.load(f)
        except (OSError, ValueError):
            return []
        return [dict(it, url=QUrl.fromLocalFile(os.path.join(d, it["file"])).toString())
                for it in items if os.path.isfile(os.path.join(d, it["file"]))]

    @Property(str, constant=True)
    def defaultWallpaper(self):
        for p in (os.environ.get("COMETA_SFONDO", ""), "/usr/share/backgrounds/orbita/orbita.png"):
            if p and os.path.isfile(p):
                return QUrl.fromLocalFile(p).toString()
        return ""

    @Slot(str)
    def setWallpaperFile(self, url):
        """Copia l'immagine scelta nella cartella di Cometa, così resta anche se sposti l'originale."""
        import shutil
        src = QUrl(url).toLocalFile() or url
        ext = os.path.splitext(src)[1].lower().lstrip(".")
        if ext not in ("png", "jpg", "jpeg", "webp") or not os.path.isfile(src):
            return
        os.makedirs(CONF, exist_ok=True)
        for e in ("png", "jpg", "jpeg", "webp"):
            try:
                os.remove(os.path.join(CONF, "sfondo." + e))
            except OSError:
                pass
        shutil.copyfile(src, os.path.join(CONF, "sfondo." + ext))
        self.setNtp("sfondo", "mia")

    # ── meteo (Open-Meteo, niente chiavi né account; solo la città scelta in "Rendilo tuo") ──
    @Property("QVariantMap", notify=weatherChanged)
    def weather(self):
        return self._weather

    @Slot()
    def refreshWeather(self):
        city = read(os.path.join(HOME, ".config", "orbita", "citta")).strip().splitlines()
        city = city[0].strip() if city else os.environ.get("COMETA_CITTA", "")
        if not city or time.time() - self._weatherAt < 1800:
            return
        self._weatherAt = time.time()
        q = QUrl.toPercentEncoding(city).data().decode()
        self._get("https://geocoding-api.open-meteo.com/v1/search?count=1&language=it&name=" + q,
                  lambda g: self._forecast(g, city))

    def _get(self, url, done):
        req = QNetworkRequest(QUrl(url))
        req.setTransferTimeout(8000)
        reply = self._net.get(req)

        def finished():
            try:
                data = json.loads(bytes(reply.readAll().data()).decode() or "{}")
            except ValueError:
                data = {}
            reply.deleteLater()
            done(data)
        reply.finished.connect(finished)

    def _forecast(self, g, city):
        r = (g.get("results") or [None])[0]
        if not r:
            return
        url = ("https://api.open-meteo.com/v1/forecast?current=temperature_2m,weather_code,is_day&timezone=auto"
               "&latitude=%s&longitude=%s" % (r["latitude"], r["longitude"]))
        self._get(url, lambda f: self._setWeather(f, r.get("name", city)))

    def _setWeather(self, f, city):
        c = f.get("current") or {}
        if "temperature_2m" not in c:
            return
        self._weather = {"temp": round(c["temperature_2m"]), "code": int(c.get("weather_code", 0)),
                         "day": bool(c.get("is_day", 1)), "city": city}
        self.weatherChanged.emit()

    @Slot(str, result=bool)
    def shieldOn(self, host):
        return host.lower() not in self.shieldOff

    @Slot(str, bool)
    def setShield(self, host, on):
        host = host.lower()
        (self.shieldOff.discard if on else self.shieldOff.add)(host)
        self._saveSettings()

    @Slot(str)
    def allowHttp(self, host):
        self.httpAllowed.add(host.lower())
        self._saveSettings()

    # ── barra degli indirizzi ──
    @Slot(str, result=str)
    def toUrl(self, text):
        t = text.strip()
        if not t:
            return ""
        if not t.startswith("? ") and re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*:", t) and not re.match(r"^[^/\s]+:\d+", t):
            return t                                   # https://, file:, about:, view-source:
        if " " not in t and (re.match(r"^[^\s/]+\.[a-zA-Z]{2,}(:\d+)?(/.*)?$", t)
                             or re.match(r"^(localhost|\d+\.\d+\.\d+\.\d+)(:\d+)?(/.*)?$", t)):
            return ("http://" if is_local(t.split("/")[0].split(":")[0]) else "https://") + t
        q = QUrl.toPercentEncoding(t[2:] if t.startswith("? ") else t).data().decode()
        return {
            "duckduckgo": "https://duckduckgo.com/?q=",
            "startpage": "https://www.startpage.com/do/search?q=",
            "google": "https://www.google.com/search?q=",
            "brave": "https://search.brave.com/search?q=",
        }.get(self._search, "https://duckduckgo.com/?q=") + q

    @Slot(str, result="QVariantList")
    def suggest(self, text):
        t = text.strip().lower()
        if len(t) < 1:
            return []
        out, seen = [], set()
        for item in self._favorites + sorted(self._history, key=lambda h: -h.get("n", 1)):
            u, ti = item.get("url", ""), item.get("title", "")
            if u in seen:
                continue
            if t in u.lower() or t in ti.lower():
                out.append({"url": u, "title": ti, "fav": item in self._favorites})
                seen.add(u)
            if len(out) >= 6:
                break
        return out

    @Slot(str, str)
    def visited(self, url, title):
        if not url.startswith(("http://", "https://")):
            return
        for h in self._history:
            if h["url"] == url:
                h["n"] = h.get("n", 1) + 1
                h["title"] = title or h["title"]
                h["t"] = int(time.time())
                break
        else:
            self._history.append({"url": url, "title": title, "n": 1, "t": int(time.time())})
        self._history = sorted(self._history, key=lambda h: -h["t"])[:2000]
        save_json("cronologia.json", self._history)

    @Slot(int, result="QVariantList")
    def recent(self, n):
        """gli ultimi siti visti, uno per sito, senza quelli già tra i preferiti"""
        def host(u):
            return u.split("/")[2].removeprefix("www.") if u.count("/") >= 2 else u
        seen, out = {host(x.get("url", "")) for x in self._favorites}, []
        for h in sorted(self._history, key=lambda h: -h.get("t", 0)):
            k = host(h.get("url", ""))
            if k and k not in seen:
                seen.add(k); out.append({"url": h["url"], "title": h.get("title") or k, "host": k})
                if len(out) >= n:
                    break
        return out

    @Slot(str, result=bool)
    def openTor(self, url):
        """Apre la finestra Tor, che è un altro programma: niente in comune con questa."""
        import subprocess
        try:
            subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "cometa.py"), "--tor"] + ([url] if url else []),
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            return True
        except OSError:
            return False

    @Slot(str)
    def openFirefox(self, url):
        """Per i siti che accettano l'accesso solo dai browser che conoscono."""
        import shutil
        import subprocess
        exe = shutil.which("firefox-esr") or shutil.which("firefox")
        if exe and url.startswith("https://") and not TOR:
            subprocess.Popen([exe, "--new-window", url], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

    @Slot()
    def newIdentity(self):
        if TOR:
            QCoreApplication.exit(torlib.AGAIN)

    @Slot()
    def clearCookies(self):
        for p in getattr(self, "profiles", ()):
            p.clearHttpCache()
            p.cookieStore().deleteAllCookies()

    @Slot()
    def clearHistory(self):
        self._history = []
        save_json("cronologia.json", [])

    # ── pulsanti della finestra (giallo e verde) ──
    @Slot(result=bool)
    def moveWindow(self):
        """Sposta la finestra col mouse: Hyprland ignora la richiesta normale delle app (xdg_toplevel.move), va chiesto al suo plugin.
        Si chiama appena premuto il mouse: parte solo se poi si muove (Qt ci direbbe del movimento troppo tardi). Torna False se non siamo su Orbita."""
        return self._hypr("orbita:trascina")

    @staticmethod
    def _hypr(comando):
        sig, run = os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"), os.environ.get("XDG_RUNTIME_DIR", "")
        if not sig:
            return False
        import socket
        try:
            with socket.socket(socket.AF_UNIX) as c:
                c.settimeout(0.5)
                c.connect(os.path.join(run, "hypr", sig, ".socket.sock"))
                c.sendall(b"/dispatch " + comando.encode())
                return c.recv(256).startswith(b"ok")
        except OSError:
            return False

    @Slot(str)
    def windowAction(self, what):
        win = QGuiApplication.focusWindow() or (QGuiApplication.topLevelWindows() or [None])[0]
        if os.environ.get("HYPRLAND_INSTANCE_SIGNATURE"):
            if self._hypr({"riduci": "orbita:riduci", "ingrandisci": "fullscreen 1"}.get(what, "")):
                return
            import subprocess
            cmd = {"riduci": ["orbita-riduci"], "ingrandisci": ["hyprctl", "dispatch", "fullscreen", "1"]}.get(what)
            if cmd:
                try:
                    subprocess.Popen(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                    return
                except OSError:
                    pass
        if win is None:
            return
        if what == "riduci":
            win.showMinimized()
        elif what == "ingrandisci":
            win.showNormal() if win.visibility() == win.Visibility.Maximized else win.showMaximized()

    # ── preferiti ──
    @Property("QVariantList", notify=favoritesChanged)
    def favorites(self):
        return self._favorites

    @Slot(str, result=bool)
    def isFavorite(self, url):
        return any(f["url"] == url for f in self._favorites)

    @Slot(str, str)
    def toggleFavorite(self, url, title):
        if self.isFavorite(url):
            self._favorites = [f for f in self._favorites if f["url"] != url]
        else:
            self._favorites = self._favorites + [{"title": title or url, "url": url}]
        save_json("preferiti.json", self._favorites)
        self.favoritesChanged.emit()

    @Slot(str, result=int)
    def importFavorites(self, url):
        """i preferiti di un altro browser: il file .html che esportano tutti, o il file "Bookmarks" di Chrome ed Edge. → quanti nuovi"""
        import html
        p = QUrl(url).toLocalFile()
        try:
            if os.path.getsize(p) > 30_000_000: return -1
            with open(p, encoding="utf-8", errors="replace") as f: t = f.read()
        except OSError: return -1
        trovati = []
        if t.lstrip().startswith("{"):
            def giu(n):
                if isinstance(n, dict):
                    if n.get("type") == "url": trovati.append((n.get("name"), n.get("url")))
                    for x in n.values(): giu(x)
                elif isinstance(n, list):
                    for x in n: giu(x)
            try: giu(json.loads(t).get("roots", {}))
            except (ValueError, RecursionError): return -1
        else:
            trovati = [(html.unescape(re.sub(r"<[^>]*>", "", b)), html.unescape(a)) for a, b in re.findall(r'<a\s[^>]*?href="([^"]*)"[^>]*>(.*?)</a>', t, re.I | re.S)]
        ci = {f["url"] for f in self._favorites}; nuovi = []
        for nome, u in trovati:
            if isinstance(u, str) and re.match(r"https?://", u) and u not in ci and len(nuovi) < 5000:
                ci.add(u); nuovi.append({"title": " ".join(str(nome or "").split())[:200] or u, "url": u})
        if nuovi:
            self._favorites = self._favorites + nuovi; save_json("preferiti.json", self._favorites); self.favoritesChanged.emit()
        return len(nuovi) if trovati else -1

    # ── stampa ── la pagina diventa un PDF in memoria; la finestra di stampa lo butta quando si chiude
    @Slot(str, result=str)
    def printPath(self, title):
        if TOR: return ""
        d = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/nessuna", "orbita-stampa")
        try: os.makedirs(d, mode=0o700, exist_ok=True)
        except OSError: return ""
        n = " ".join(re.sub(r"[/\0-\x1f]", " ", title).split()).strip(". ")[:60] or "Pagina"; p = os.path.join(d, n + ".pdf"); i = 2
        while os.path.exists(p): p = os.path.join(d, f"{n} ({i}).pdf"); i += 1
        return p

    @Slot(str)
    def printFile(self, path):
        import subprocess
        subprocess.Popen(["orbita-stampa", path], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)

    # ── varie ──
    @Property(str, constant=True)
    def accent(self):
        name = read(os.path.join(HOME, ".config", "orbita", "accento")).strip()
        return ACCENTS.get(name, ACCENTS["blu"])

    @Property(bool, constant=True)
    def fermo(self): return os.path.exists(os.path.join(HOME, ".config", "orbita", "meno-movimento"))

    @Property(str, constant=True)
    def userName(self):
        n = read(os.path.join(HOME, ".config", "orbita", "nome")).strip()
        return n.split()[0] if n else ""

    @Property(str, constant=True)
    def downloads(self):
        d = QStandardPaths.writableLocation(QStandardPaths.StandardLocation.DownloadLocation)
        return d or os.path.join(HOME, "Scaricati")

    @Slot(str)
    def openFile(self, path):
        import subprocess
        subprocess.Popen(["xdg-open", path], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                         start_new_session=True)


def make_profile(browser, guard, private):
    p = QQuickWebEngineProfile()
    if not private:
        p.setStorageName("cometa")
        p.setOffTheRecord(False)
        p.setPersistentStoragePath(os.path.join(DATA, "profilo"))
        p.setCachePath(os.path.join(os.path.expanduser("~/.cache"), "cometa"))
        p.setPersistentCookiesPolicy(QQuickWebEngineProfile.PersistentCookiesPolicy.AllowPersistentCookies)
    p.setHttpUserAgent(UA)
    p.setHttpAcceptLanguage("en-US,en;q=0.5" if TOR else "it-IT,it;q=0.9,en;q=0.6")
    try:                          # stesse informazioni anche nelle intestazioni "Sec-CH-UA"
        h = p.clientHints()
        h.setFullVersion(ENGINE)
        h.setFullVersionList({"Chromium": ENGINE, "Not:A-Brand": "24.0.0.0"})
        h.setArch("x86")          # come nello user agent
        h.setAllClientHintsEnabled(not TOR)
    except AttributeError:
        pass
    p.setSpellCheckEnabled(False)
    p.setDownloadPath(browser.downloads)
    p.setUrlRequestInterceptor(guard)
    # cookie di terze parti bloccati
    p.cookieStore().setCookieFilter(lambda req: not req.thirdParty)
    return p


def sock_path():
    if TOR:
        return torlib.OPEN
    rt = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"
    return os.path.join(rt, "cometa-%d.sock" % os.getuid())


def hand_over(urls, private):
    """Se Cometa è già aperto, gli passa i link e ritorna True (una sola finestra, un solo profilo)."""
    try:
        with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as c:
            c.settimeout(1.5)
            c.connect(sock_path())
            c.sendall(json.dumps({"urls": urls, "privata": private}).encode())
        return True
    except OSError:
        return False


def listen(browser, app):
    server = QLocalServer(app)
    QLocalServer.removeServer(sock_path())
    server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
    if not server.listen(sock_path()):
        return None

    def incoming():
        conn = server.nextPendingConnection()
        buf = bytearray()

        def read():
            buf.extend(conn.readAll().data())

        def done():
            read()
            try:
                msg = json.loads(buf.decode() or "{}")
            except ValueError:
                return
            urls = [u for u in msg.get("urls", []) if isinstance(u, str)][:20]
            browser.openRequested.emit(urls, bool(msg.get("privata")))
            conn.deleteLater()
        conn.readyRead.connect(read)
        conn.disconnected.connect(done)
    server.newConnection.connect(incoming)
    return server


class Voce(QObject):
    """Gli ordini della voce di Orbita: una riga ["cosa", "dati"] → voce() della finestra, che risponde quando la pagina ha fatto (null: non si può).
    La cartella è solo di chi usa il computer (0700); con Tor non c'è."""

    def __init__(self, win):
        super().__init__()
        self.win = win
        self.attesa = {}
        self.n = 0
        d = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or "/nessuna", "orbita-ordini")
        self.path = os.path.join(d, "cometa.%d" % os.getpid())
        self.server = QLocalServer(self)
        try:
            os.makedirs(d, mode=0o700, exist_ok=True)
            if os.stat(d).st_uid != os.getuid():
                return
        except OSError:
            return
        QLocalServer.removeServer(self.path)
        self.server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self.server.newConnection.connect(self._arriva)
        self.server.listen(self.path)

    def _arriva(self):
        c = self.server.nextPendingConnection()
        buf = bytearray()

        def leggi():
            buf.extend(c.readAll().data())
            if not buf.endswith(b"\n") or len(buf) > 20000:
                return
            try:
                cosa, dati = json.loads(buf)
            except ValueError:
                c.abort()
                return
            buf.clear()
            self.n += 1
            self.attesa[self.n] = c
            self.win.voce(str(cosa), str(dati), self.n)
        c.readyRead.connect(leggi)
        c.disconnected.connect(lambda: self._via(c))

    def _via(self, c):
        self.attesa = {k: v for k, v in self.attesa.items() if v is not c}
        c.deleteLater()

    @Slot(int, str, bool)
    def rispondi(self, n, testo, fatto):
        c = self.attesa.pop(n, None)
        if c:
            c.write(json.dumps(testo if fatto else None).encode() + b"\n")
            c.flush()


def main():
    if "--tor" in sys.argv[1:]:
        import tor
        sys.exit(tor.guardian([a for a in sys.argv[1:] if not a.startswith("-")]))
    private_start = "--privata" in sys.argv or "--private" in sys.argv
    if len(sys.argv) > 2 and sys.argv[1] == "--cerca":   # dal launcher: è sempre una ricerca, mai un indirizzo
        start = ["? " + " ".join(sys.argv[2:])]
    else:
        start = [a for a in sys.argv[1:] if not a.startswith("-")]
    if not TOR and any(re.match(r"^(https?://)?[^/\s]+\.onion(/|:|$)", a) for a in start):
        import tor                # un indirizzo .onion esiste solo dentro Tor
        sys.exit(tor.guardian(start))
    if not TOR and hand_over(start, private_start):
        return
    if TOR:
        torlib.forward()
    QCoreApplication.setAttribute(Qt.ApplicationAttribute.AA_ShareOpenGLContexts)
    QLocale.setDefault(QLocale(QLocale.Language.Italian, QLocale.Country.Italy))
    QtWebEngineQuick.initialize()
    app = QGuiApplication(sys.argv)
    if TOR:
        QNetworkProxy.setApplicationProxy(QNetworkProxy(QNetworkProxy.ProxyType.Socks5Proxy, "127.0.0.1", torlib.PORT))
    app.setApplicationName("Cometa")
    try:
        app.styleHints().setColorScheme(Qt.ColorScheme.Light)   # siti in tema chiaro, come Orbita
    except AttributeError:
        pass
    app.setOrganizationName("Orbita")
    app.setDesktopFileName("cometa")
    app.setWindowIcon(QIcon.fromTheme("cometa", QIcon(os.path.join(HERE, "cometa.svg"))))

    # caratteri di Orbita fuori da Orbita (per provarlo su un altro sistema)
    fdir = os.environ.get("COMETA_FONTS", "")
    if fdir and os.path.isdir(fdir):
        from PySide6.QtGui import QFontDatabase
        for root, _, files in os.walk(fdir):
            for f in files:
                if f.lower().endswith((".ttf", ".otf")):
                    QFontDatabase.addApplicationFont(os.path.join(root, f))

    browser = Browser()
    guard = Guard(browser)
    private = make_profile(browser, guard, private=True)
    normal = private if TOR else make_profile(browser, guard, private=False)
    browser.profiles = (normal, private)
    tor_ = torlib.Tor() if TOR else None
    if TOR:
        browser._favorites = []

    engine = QQmlApplicationEngine()
    ctx = engine.rootContext()
    ctx.setContextProperty("cometa", browser)
    icons = QObject() if TOR else Icons()     # scarica le icone per conto suo: con Tor no
    ctx.setContextProperty("siteIcons", icons)
    ctx.setContextProperty("normalProfile", normal)
    ctx.setContextProperty("privateProfile", private)
    ctx.setContextProperty("startUrls", [browser.toUrl(a) if "://" not in a and not a.startswith("file:")
                                         else a for a in start])
    # su Linux la finestra non ha barra del titolo: i pulsanti li disegna Cometa
    ctx.setContextProperty("torMode", TOR)
    ctx.setContextProperty("tor", tor_)
    ctx.setContextProperty("torScript", torlib.SAME if TOR else "")
    ctx.setContextProperty("ownButtons", sys.platform.startswith("linux"))
    ctx.setContextProperty("demo", os.environ.get("COMETA_DEMO", ""))   # solo per le prove: shield, menu, tab=N
    ctx.setContextProperty("startPrivate", private_start)
    engine.load(QUrl.fromLocalFile(os.path.join(HERE, "qml", "Main.qml")))
    if not engine.rootObjects():
        sys.exit(1)
    server = listen(browser, app)  # noqa: F841 (resta vivo finché gira l'app)
    if not TOR:
        voce = Voce(engine.rootObjects()[0])
        engine.rootObjects()[0].setProperty("orecchio", voce)
    rc = app.exec()
    browser._flush()
    if TOR:                       # era tutto in memoria: basta uscire
        if rc == torlib.AGAIN:
            tor_.fresh()
        sys.stdout.flush()
        os._exit(rc)
    if browser.clearOnExit:
        normal.clearHttpCache()
        normal.cookieStore().deleteAllCookies()
        browser.clearHistory()
    # prima le pagine, poi il motore QML e solo alla fine i profili: al contrario Qt riassegna
    # il profilo a una pagina già distrutta e Cometa cade a ogni chiusura
    from PySide6.QtCore import QEvent
    import shiboken6
    for w in engine.rootObjects():
        shiboken6.delete(w)
    shiboken6.delete(engine)
    QCoreApplication.sendPostedEvents(None, QEvent.Type.DeferredDelete)
    shiboken6.delete(private)
    shiboken6.delete(normal)      # qui scrive su disco cookie e sessione
    sys.exit(rc)


if __name__ == "__main__":
    main()
