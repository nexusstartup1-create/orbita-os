"""Quello che Astro vede e tocca, in qualsiasi finestra. Tre strade, dalla più sicura alla più grezza:
  1. le app di Orbita e le pagine di Cometa rispondono da sé (orbita-ordini): si sa il nome di ogni pulsante
  2. le altre app lo dicono al servizio per l'accessibilità (AT-SPI), lo stesso dei lettori di schermo
  3. un puntatore virtuale, per chi non dice niente: serve qualcuno che guardi la fotografia dello schermo
Niente programmi in più: il puntatore parla da solo con il compositore."""
import array, base64, json, os, socket, struct, subprocess, tempfile, time

RUN = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"


def esce(*c, tempo=5, testo=True):
    try: r = subprocess.run(c, capture_output=True, text=testo, timeout=tempo, stdin=subprocess.DEVNULL); return r.stdout if r.returncode == 0 else ("" if testo else b"")
    except (OSError, subprocess.TimeoutExpired, UnicodeDecodeError): return "" if testo else b""


def _hypr(x):
    try: return json.loads(esce("hyprctl", x, "-j") or "null")
    except ValueError: return None


def finestre():
    """[{classe, titolo, pid, id, x, y, w, h, davanti}] da quella usata per ultima"""
    v = _hypr("clients") or []; a = (_hypr("activewindow") or {}).get("address")
    return [{"classe": c.get("class", ""), "titolo": c.get("title", "")[:80], "pid": c.get("pid", 0), "id": c["address"], "x": c["at"][0], "y": c["at"][1], "w": c["size"][0], "h": c["size"][1], "davanti": c["address"] == a}
            for c in sorted(v, key=lambda c: c.get("focusHistoryID", 99)) if c.get("mapped", True) and c.get("class")]


def schermo():
    """(x, y, larghezza, altezza, scala) dello schermo che si sta usando"""
    m = next((m for m in _hypr("monitors") or [] if m.get("focused")), None)
    return (m["x"], m["y"], round(m["width"] / m["scale"]), round(m["height"] / m["scale"]), m["scale"]) if m else (0, 0, 1440, 900, 1)


def davanti(f):
    subprocess.run(["hyprctl", "dispatch", "focuswindow", "address:" + f["id"]], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=5); time.sleep(.25)


# ── 1. le app che rispondono da sé ──
def _presa(f):
    n = "cometa" if "cometa" in f["classe"].lower() else f["classe"]; p = os.path.join(RUN, "orbita-ordini", f"{n}.{f['pid']}")
    return p if os.path.exists(p) else ""


def chiedi(f, cosa, dati="", tempo=8):
    p = _presa(f)
    if not p: return None
    try:
        with socket.socket(socket.AF_UNIX) as c:
            c.settimeout(tempo); c.connect(p); c.sendall(json.dumps([cosa, dati]).encode() + b"\n"); b = b""
            while not b.endswith(b"\n") and (k := c.recv(65536)): b += k
            return json.loads(b)
    except (OSError, ValueError): return None


# ── 2. le altre: AT-SPI ──
RUOLI = {"push button": "pulsante", "toggle button": "pulsante", "button": "pulsante", "check box": "casella", "radio button": "casella", "menu item": "pulsante", "check menu item": "casella", "menu": "pulsante", "page tab": "pulsante", "link": "link", "entry": "campo", "text": "campo", "text box": "campo", "search box": "campo", "editbar": "campo",
         "password text": "password", "combo box": "pulsante", "list item": "pulsante", "table cell": "pulsante", "icon": "pulsante", "switch": "casella", "label": "testo", "heading": "testo", "paragraph": "testo", "static": "testo"}
_bus = None


def _atspi():
    global _bus
    if _bus is None:
        try:
            from gi.repository import Gio, GLib
            s = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            try: s.call_sync("org.a11y.Bus", "/org/a11y/bus", "org.freedesktop.DBus.Properties", "Set", GLib.Variant("(ssv)", ("org.a11y.Status", "IsEnabled", GLib.Variant("b", True))), None, 0, 2000, None)
            except GLib.Error: pass
            u = s.call_sync("org.a11y.Bus", "/org/a11y/bus", "org.a11y.Bus", "GetAddress", None, None, 0, 3000, None).unpack()[0]
            F = Gio.DBusConnectionFlags; c = Gio.DBusConnection.new_for_address_sync(u, F.AUTHENTICATION_CLIENT | F.MESSAGE_BUS_CONNECTION, None, None); _bus = (c, GLib)
        except Exception: _bus = False              # noqa: senza accessibilità restano le altre strade
    return _bus


def _di(o, faccia, metodo, dati=None, tempo=700):
    c, G = _bus
    try: return c.call_sync(o[0], o[1], faccia, metodo, dati, None, 0, tempo, None).unpack()
    except G.Error: return None


def _ha(o, faccia, k):
    c, G = _bus; r = _di(o, "org.freedesktop.DBus.Properties", "Get", G.Variant("(ss)", (faccia, k))); return r[0] if r else None


A = "org.a11y.atspi."


def _app_atspi(f):
    if not _atspi(): return None
    c, G = _bus; v = _di(("org.a11y.atspi.Registry", "/org/a11y/atspi/accessible/root"), A + "Accessible", "GetChildren", tempo=2000)
    for o in (v or [[]])[0]:
        r = _di(("org.freedesktop.DBus", "/org/freedesktop/DBus"), "org.freedesktop.DBus", "GetConnectionUnixProcessID", G.Variant("(s)", (o[0],)))
        if r and r[0] == f["pid"]: return o
    return None


def _guarda_atspi(f):
    a = _app_atspi(f)
    if not a: return [], {}
    G = _bus[1]; esce_, presi = [], {}; fine = time.monotonic() + 3.5; coda = [a]; visti = 0
    while coda and visti < 500 and time.monotonic() < fine and len(esce_) < 160:
        o = coda.pop(0); visti += 1; st = _di(o, A + "Accessible", "GetState"); st = st[0] if st else [0, 0]; b = st[0] | (st[1] << 32 if len(st) > 1 else 0)
        if o is not a and visti > 2 and not b >> 25 & 1 and not b >> 30 & 1: continue            # né mostrato né visibile
        ruolo = (_di(o, A + "Accessible", "GetRoleName") or [""])[0]; k = RUOLI.get(ruolo)
        if k:
            n = str(_ha(o, A + "Accessible", "Name") or "").strip(); r = (_di(o, A + "Component", "GetExtents", G.Variant("(u)", (1,))) or [(0, 0, 0, 0)])[0]; v = ""
            if k == "campo":
                q = _ha(o, A + "Text", "CharacterCount") or 0; v = (_di(o, A + "Text", "GetText", G.Variant("(ii)", (0, min(q, 160)))) or [""])[0]
                if not b >> 7 & 1: k = "testo"; n = n or v; v = ""                             # si legge e basta
            if k == "casella": v = "attivo" if b >> 4 & 1 else "spento"
            if (n or k in ("campo", "password")) and r[2] > 2 and r[3] > 2 and r[0] > -9999:
                i = len(esce_) + 1; presi[i] = o; esce_.append({"i": i, "t": k, "n": n[:120], "v": v, "x": r[0] + r[2] // 2, "y": r[1] + r[3] // 2})
        figli = _di(o, A + "Accessible", "GetChildren"); coda = (figli[0] if figli else [])[:80] + coda
    return esce_, presi


# ── 3. il puntatore: wlr-virtual-pointer, detto a mano ──
class Puntatore:
    """un secondo mouse: va, clicca, trascina, gira la rotella; poi si stacca"""
    def __init__(s):
        d = os.environ.get("WAYLAND_DISPLAY", "wayland-0"); s.s = socket.socket(socket.AF_UNIX); s.s.settimeout(3); s.s.connect(d if d.startswith("/") else os.path.join(RUN, d))
        s.b = b""; s._m(1, 1, struct.pack("=I", 2)); s._m(1, 0, struct.pack("=I", 3)); n = None              # get_registry → 2, sync → 3
        while True:
            o, c, x = s._leggi()
            if o == 2 and c == 0:
                k, l = struct.unpack("=II", x[:8]); nome = x[8:8 + l - 1].decode()
                if nome == "zwlr_virtual_pointer_manager_v1": n = k
            if o == 3: break
        if n is None: s.s.close(); raise OSError("il compositore non lo permette")
        t = b"zwlr_virtual_pointer_manager_v1\0"; t += b"\0" * (-len(t) % 4)
        s._m(2, 0, struct.pack("=II", n, 32) + t + struct.pack("=II", 1, 4)); s._m(4, 0, struct.pack("=II", 0, 5))

    def _m(s, o, c, x=b""): s.s.sendall(struct.pack("=II", o, (8 + len(x)) << 16 | c) + x)
    def _leggi(s):
        def fino(n):
            while len(s.b) < n:
                k = s.s.recv(65536)
                if not k: raise OSError("chiuso")
                s.b += k
        fino(8); o, w = struct.unpack("=II", s.b[:8]); n = w >> 16; fino(n); x, s.b = s.b[8:n], s.b[n:]; return o, w & 0xffff, x

    def _ora(s): return int(time.monotonic() * 1000) & 0xffffffff
    def vai(s, x, y, W, H): s._m(5, 1, struct.pack("=IIIII", s._ora(), max(0, int(x)), max(0, int(y)), int(W), int(H))); s._m(5, 4); time.sleep(.03)
    def tasto(s, giu): s._m(5, 2, struct.pack("=III", s._ora(), 0x110, 1 if giu else 0)); s._m(5, 4); time.sleep(.04)
    def rotella(s, d): s._m(5, 5, struct.pack("=I", 0)); s._m(5, 3, struct.pack("=IIi", s._ora(), 0, int(d * 256))); s._m(5, 4); time.sleep(.03)
    def fine(s):
        s._m(1, 0, struct.pack("=I", 6))
        try:
            while s._leggi()[0] != 6: pass
        except OSError: pass
        s.s.close()


def col_puntatore(f):
    """prende il puntatore, fa f(p, W, H) e rimette il mouse dov'era"""
    prima = _hypr("cursorpos"); mm = _hypr("monitors") or []
    W = max([round(m["x"] + m["width"] / m["scale"]) for m in mm] or [1440]); H = max([round(m["y"] + m["height"] / m["scale"]) for m in mm] or [900])
    try: p = Puntatore()
    except (OSError, struct.error): return False
    try:
        f(p, W, H)
        if prima: p.vai(prima["x"], prima["y"], W, H)
        p.fine(); return True
    except OSError: return False


# ── tutto insieme ──
class Mani:
    def __init__(s): s.f = None; s.via = ""; s.presi = {}; s.cose = []; s.pagina = {}

    def guarda(s):
        """→ (finestre, cose da toccare nella finestra davanti, pagina)"""
        ff = finestre(); s.f = next((f for f in ff if f["davanti"]), ff[0] if ff else None); s.via = ""; s.presi = {}; s.cose = []; s.pagina = {}
        if not s.f: return ff, [], {}
        r = chiedi(s.f, "vedi")
        if r is not None:
            try: v = json.loads(r)
            except ValueError: v = []
            s.via = "orbita"
            if isinstance(v, dict): s.pagina = {k: v.get(k) for k in ("titolo", "indirizzo", "testo", "sotto", "carica")}; v = v.get("cose") or []
            s.cose = v
        else: s.cose, s.presi = _guarda_atspi(s.f); s.via = "atspi" if s.cose else ""
        return ff, s.cose, s.pagina

    def cosa(s, i): return next((c for c in s.cose if c["i"] == i and c["t"] != "testo"), None)

    def dove(s, c):
        """il punto sullo schermo"""
        return s.f["x"] + c["x"], s.f["y"] + c["y"]

    def premi(s, c, due=False):
        if s.via == "orbita": return chiedi(s.f, "doppio" if due else "premi", str(c["i"])) is not None or (due and chiedi(s.f, "premi", str(c["i"])) is not None)
        o = s.presi.get(c["i"]); G = _bus[1]
        if o and not due and (_di(o, A + "Action", "DoAction", G.Variant("(i)", (0,)), 3000) or [False])[0]: return True
        return s.punta(*s.dove(c), due)

    def riempi(s, c, t):
        if c["t"] == "password": return False
        if s.via == "orbita": return chiedi(s.f, "riempi", json.dumps([c["i"], t])) is not None
        o = s.presi.get(c["i"]); G = _bus[1]
        if not o: return False
        _di(o, A + "Component", "GrabFocus"); return bool((_di(o, A + "EditableText", "SetTextContents", G.Variant("(s)", (t,)), 3000) or [False])[0])

    def fuoco(s):
        """dov'è il cursore nella pagina: ok | niente | manda | password | "" se non si sa"""
        return (chiedi(s.f, "fuoco") if s.f else "") or ""

    def scorri(s, su):
        if s.via == "orbita": return chiedi(s.f, "scorri", "su" if su else "giu") is not None
        f = s.f
        def gira(p, W, H):
            p.vai(f["x"] + f["w"] // 2, f["y"] + f["h"] // 2, W, H)
            for _ in range(5): p.rotella(-60 if su else 60)
        return bool(f) and col_puntatore(gira)

    def punta(s, x, y, due=False):
        def clic(p, W, H):
            p.vai(x - 1, y, W, H); p.vai(x, y, W, H)
            for _ in range(2 if due else 1): p.tasto(True); p.tasto(False)
            time.sleep(.05)
        return col_puntatore(clic)

    def fotografa(s):
        """la finestra davanti, in piccolo (PNG) → (dati in base64, quanto è stata rimpicciolita); esce dal computer solo con il cervello online"""
        f = s.f
        if not f or f["w"] < 20: return None
        k = min(1.0, 1280 / max(f["w"], f["h"]))
        b = esce("grim", "-s", f"{k:.4f}", "-g", f"{f['x']},{f['y']} {f['w']}x{f['h']}", "-t", "png", "-l", "6", "-", tempo=8, testo=False)
        return (base64.b64encode(b).decode(), k) if len(b) > 800 else None
