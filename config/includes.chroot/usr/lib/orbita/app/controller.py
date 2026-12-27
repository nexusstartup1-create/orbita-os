"""I controller di tutte le marche. Li legge SDL, la libreria aperta usata dalla maggior parte dei giochi: ha il catalogo dei modelli e sa dove sta ogni tasto.
Un controller che SDL non conosce si insegna premendo i tasti uno per volta: quello che impara resta in ~/.config/orbita/controller.txt e vale anche nei giochi.
I nomi dei tasti sono posizioni, non lettere: «a» è sempre quello in basso, qualunque cosa ci sia scritto sopra."""
import ctypes as C, ctypes.util, glob, os, re, time
from PySide6.QtCore import QObject, QTimer, Signal

MIEI = os.path.expanduser("~/.config/orbita/controller.txt")
TASTI = ("a", "b", "x", "y", "indietro", "casa", "via", "ls", "rs", "l", "r", "su", "giu", "sx", "dx"); ASSI = ("lx", "ly", "rx", "ry", "zl", "zr")
SDL = dict(a="a", b="b", x="x", y="y", indietro="back", casa="guide", via="start", ls="leftstick", rs="rightstick", l="leftshoulder", r="rightshoulder", su="dpup", giu="dpdown", sx="dpleft", dx="dpright", lx="leftx", ly="lefty", rx="rightx", ry="righty", zl="lefttrigger", zr="righttrigger")
PASSI = ("a", "b", "x", "y", "su", "giu", "sx", "dx", "l", "r", "zl", "zr", "indietro", "via", "casa", "ls", "rs", "lx", "ly", "rx", "ry")
SCRITTE = {1: "A", 2: "B", 3: "X", 4: "Y", 5: "✕", 6: "○", 7: "□", 8: "△"}
class Guid(C.Structure): _fields_ = [("d", C.c_uint8 * 16)]

def apri_sdl():
    for n in ("libSDL3.so.0", ctypes.util.find_library("SDL3")):
        if not n: continue
        try: L = C.CDLL(n)
        except OSError: continue
        P, I, U, B, S = C.c_void_p, C.c_int, C.c_uint32, C.c_bool, C.c_char_p
        for f, r, a in (("Init", B, [U]), ("SetHint", B, [S, S]), ("GetJoysticks", P, [P]), ("free", None, [P]), ("IsGamepad", B, [U]), ("OpenGamepad", P, [U]), ("CloseGamepad", None, [P]), ("GetGamepadJoystick", P, [P]), ("OpenJoystick", P, [U]), ("CloseJoystick", None, [P]),
                        ("UpdateJoysticks", None, []), ("UpdateGamepads", None, []), ("GetGamepadButton", B, [P, I]), ("GetGamepadAxis", C.c_int16, [P, I]), ("GetGamepadButtonLabel", I, [P, I]), ("GamepadHasButton", B, [P, I]), ("GetGamepadNameForID", S, [U]), ("GetJoystickNameForID", S, [U]), ("GetJoystickPathForID", S, [U]),
                        ("GetJoystickGUIDForID", Guid, [U]), ("GUIDToString", None, [Guid, S, I]), ("GetNumJoystickAxes", I, [P]), ("GetNumJoystickButtons", I, [P]), ("GetNumJoystickHats", I, [P]), ("GetJoystickAxis", C.c_int16, [P, I]), ("GetJoystickButton", B, [P, I]), ("GetJoystickHat", C.c_uint8, [P, I]),
                        ("AddGamepadMapping", I, [S]), ("ReloadGamepadMappings", B, [])):
            g = getattr(L, "SDL_" + f); g.restype, g.argtypes = r, a
        # la tastiera e la scrivania restano a Qt; i controller passano dai driver del kernel, che non disturbano un gioco aperto (solo l'adattatore per GameCube non ne ha uno)
        for k, v in (("NO_SIGNAL_HANDLERS", "1"), ("JOYSTICK_ALLOW_BACKGROUND_EVENTS", "1"), ("JOYSTICK_HIDAPI", "0"), ("JOYSTICK_HIDAPI_GAMECUBE", "1")): L.SDL_SetHint(("SDL_" + k).encode(), v.encode())
        if L.SDL_Init(0x2000): return L
    return None

def leggi(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as f: return f.read()
    except OSError: return ""
def righe(): return [r for r in leggi(MIEI).split("\n") if re.match(r"[0-9a-f]{32},", r)]
def ambiente(e):
    """i controller insegnati valgono anche nei giochi: quasi tutti leggono questa variabile"""
    if righe(): e["SDL_GAMECONTROLLERCONFIG"] = "\n".join([x for x in (e.get("SDL_GAMECONTROLLERCONFIG", ""),) if x] + righe())
    return e
def corrente(ev):
    """batteria e collegamento, dal kernel: (percentuale o -1, in carica, con il cavo)"""
    d = os.path.realpath("/sys/class/input/" + os.path.basename(ev) + "/device"); carica, stato = -1, ""
    for g in (d, os.path.dirname(os.path.dirname(d))):
        for b in glob.glob(glob.escape(g) + "/power_supply/*") + glob.glob(glob.escape(g) + "/device/power_supply/*"):
            c = leggi(b + "/capacity").strip(); carica = int(c) if c.isdigit() else {"Full": 100, "High": 80, "Normal": 60, "Low": 20, "Critical": 5}.get(leggi(b + "/capacity_level").strip(), -1); stato = leggi(b + "/status").strip()
        if carica >= 0: break
    return carica, stato == "Charging", leggi(d + "/id/bustype").strip() != "0005"
def pulito(n): return re.sub(r"^(Sony Interactive Entertainment|Sony Computer Entertainment|Microsoft|Nintendo Co\., Ltd\.)\s+", "", re.sub(r"[\x00-\x1f,]+", " ", n)).strip()[:60] or "Controller"


class Uno:
    """un controller collegato"""
    def __init__(s, L, i):
        s.L, s.i = L, i; b = C.create_string_buffer(33); L.SDL_GUIDToString(L.SDL_GetJoystickGUIDForID(i), b, 33); s.guid = b.value.decode()
        s.noto = L.SDL_IsGamepad(i); s.gp = L.SDL_OpenGamepad(i) if s.noto else None; s.noto = bool(s.gp); s.joy = L.SDL_GetGamepadJoystick(s.gp) if s.gp else L.SDL_OpenJoystick(i)
        s.nome = pulito(((L.SDL_GetGamepadNameForID(i) if s.noto else None) or L.SDL_GetJoystickNameForID(i) or b"").decode("utf-8", "replace")); s.dove = (L.SDL_GetJoystickPathForID(i) or b"").decode()
        s.scritte = [SCRITTE.get(L.SDL_GetGamepadButtonLabel(s.gp, k), "") for k in range(4)] if s.noto else [""] * 4; s.v = {}; s.fermo = None
    def stato(s):
        if not s.noto: return {}
        v = {n: 1. for k, n in enumerate(TASTI) if s.L.SDL_GetGamepadButton(s.gp, k)}
        for k, n in enumerate(ASSI):
            x = max(-1., s.L.SDL_GetGamepadAxis(s.gp, k) / 32767)
            if abs(x) > (.04 if n[0] == "z" else .12): v[n] = round(x, 3)
        return v
    def grezzo(s):
        L, j = s.L, s.joy; v = {("b", k): int(L.SDL_GetJoystickButton(j, k)) for k in range(L.SDL_GetNumJoystickButtons(j))}
        v.update({("a", k): L.SDL_GetJoystickAxis(j, k) / 32767 for k in range(L.SDL_GetNumJoystickAxes(j))})
        for k in range(L.SDL_GetNumJoystickHats(j)): h = L.SDL_GetJoystickHat(j, k); v.update({("h", k, m): int(bool(h & m)) for m in (1, 2, 4, 8)})
        return v
    def chiudi(s):
        if s.gp: s.L.SDL_CloseGamepad(s.gp)
        elif s.joy: s.L.SDL_CloseJoystick(s.joy)
        s.gp = s.joy = None


class Tutti(QObject):
    cambiati = Signal(); premuti = Signal(dict); lezione = Signal()
    def __init__(s, padre=None):
        super().__init__(padre); s.L = apri_sdl(); s.p, s.elenco, s.ultimo, s.passo = {}, [], None, None; s.sveglio = True; s.quando = 0
        if not s.L: return
        for r in righe(): s.L.SDL_AddGamepadMapping(r.encode())
        s.t = QTimer(s); s.t.timeout.connect(s.giro); s.t.start(16); s.giro()
    def attivo(s, si):
        """con la finestra dietro (di solito un gioco) non si ascolta: si guarda solo chi va e chi viene"""
        s.sveglio = si
        if s.L: s.t.setInterval(16 if si and s.p else 700)
        if not si and s.L: s.smetti(); s.premuti.emit({})
    def giro(s):
        L = s.L; L.SDL_UpdateGamepads(); n = C.c_int(0); q = L.SDL_GetJoysticks(C.byref(n)); ids = list(C.cast(q, C.POINTER(C.c_uint32))[:n.value]) if q else []; L.SDL_free(q)
        nuovi = set(ids) != set(s.p)
        for i in [i for i in s.p if i not in ids]:
            if s.passo and s.passo["i"] == i: s.smetti()
            s.p.pop(i).chiudi(); s.ultimo = None if s.ultimo == i else s.ultimo; s.premuti.emit({})
        for i in ids:
            if i not in s.p: s.p[i] = Uno(L, i)
        if nuovi or time.time() - s.quando > 10: s.racconta()
        if nuovi: s.t.setInterval(16 if s.sveglio and s.p else 700)
        if not s.sveglio: return
        if s.passo: return s.impara()
        for i, u in s.p.items():
            v = u.stato()
            if v == u.v: continue
            u.v = v
            if v and s.ultimo != i: s.ultimo = i; s.racconta()
            if s.ultimo == i: s.premuti.emit(dict(v))      # chi lascia un tasto non spegne quello che preme l'altro
    def racconta(s):
        s.quando = time.time(); mie = {r[:32] for r in righe()}; e = []
        for i, u in s.p.items(): c, inc, filo = corrente(u.dove); e.append({"id": i, "nome": u.nome, "noto": u.noto, "mio": u.guid in mie, "scritte": u.scritte, "carica": c, "incarica": inc, "filo": filo, "inUso": i == s.ultimo})
        if e != s.elenco: s.elenco = e; s.cambiati.emit()

    # ── insegnare i tasti ──
    def insegna(s, i):
        u = s.p.get(i)
        if not u or not u.joy: return False
        s.passo = {"i": i, "n": 0, "fermo": u.grezzo(), "visti": {}, "presi": {}, "usati": set()}; s.premuti.emit({}); s.lezione.emit(); return True
    def smetti(s):
        if s.passo: s.passo = None; s.lezione.emit()
    def salta(s):
        if s.passo: s.passo["visti"] = {}; s.avanti()
    def avanti(s):
        p = s.passo; p["n"] += 1; p["visti"] = {}
        if p["n"] >= len(PASSI): return s.fatto()
        s.lezione.emit()
    def impara(s):
        """si guarda che cosa si muove da quando è fermo, e si decide quando torna fermo: chi preme un grilletto muove spesso anche un tasto"""
        p = s.passo; u = s.p[p["i"]]; k = PASSI[p["n"]]; ora = u.grezzo(); mosso = False
        for c, x in ora.items():
            f = p["fermo"].get(c, 0); d = x - f
            if c[0] == "a":
                # un grilletto che si presenta a zero e poi riposa in fondo: il suo zero vero è quello in fondo
                if f > -.5 and x < -.95 and k not in ("lx", "ly", "rx", "ry", "sx", "su", "giu", "dx") and c not in p["visti"]: p["fermo"][c] = x; continue
                if abs(d) > .3: mosso = True
                if abs(d) > .6 and abs(d) > abs(p["visti"].get(c, 0)): p["visti"][c] = d
            elif d > 0: mosso = True; p["visti"][c] = 1
        if mosso or not p["visti"]: return
        def scritto(c, d):
            if c[0] == "b": return f"b{c[1]}"
            if c[0] == "h": return f"h{c[1]}.{c[2]}"
            if k in ("lx", "ly", "rx", "ry"): return f"a{c[1]}" + ("" if d > 0 else "~")
            return f"a{c[1]}" if p["fermo"].get(c, 0) < -.5 else f"{'+' if d > 0 else '-'}a{c[1]}"
        leve = k in ("lx", "ly", "rx", "ry"); buoni = [(c, d) for c, d in p["visti"].items() if (c[0] == "a" or not leve) and scritto(c, d) not in p["usati"]]
        buoni.sort(key=lambda q: (q[0][0] != "a" if k in ("zl", "zr") else q[0][0] == "a", -abs(q[1]))); p["visti"] = {}
        if not buoni: return
        t = scritto(*buoni[0]); p["presi"][k] = t; p["usati"].add(t); s.avanti()
    def fatto(s):
        p, s.passo = s.passo, None; u = s.p.get(p["i"])
        if u and p["presi"]:
            r = f"{u.guid},{u.nome}," + ",".join(f"{SDL[k]}:{v}" for k, v in p["presi"].items()) + ",platform:Linux,"; s.scrivi([x for x in righe() if x[:32] != u.guid] + [r]); s.L.SDL_AddGamepadMapping(r.encode()); s.riapri()
        s.lezione.emit()
    def dimentica(s, i):
        u = s.p.get(i)
        if u: s.scrivi([x for x in righe() if x[:32] != u.guid]); s.L.SDL_ReloadGamepadMappings(); [s.L.SDL_AddGamepadMapping(r.encode()) for r in righe()]; s.riapri()
    def scrivi(s, r):
        try:
            os.makedirs(os.path.dirname(MIEI), exist_ok=True); t = f"{MIEI}.{os.getpid()}"
            with open(t, "w", encoding="utf-8") as f: f.write("".join(x + "\n" for x in r))
            os.replace(t, MIEI)
        except OSError: pass
    def riapri(s):
        for u in s.p.values(): u.chiudi()
        s.p = {i: Uno(s.L, i) for i in s.p}; s.racconta()
    lezioneOra = property(lambda s: {"id": s.passo["i"], "tasto": PASSI[s.passo["n"]], "n": s.passo["n"] + 1, "di": len(PASSI)} if s.passo else {})
