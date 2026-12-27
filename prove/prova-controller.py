"""Prova i controller di ogni marca con dispositivi finti creati nel kernel (uinput): stessi numeri e stessi codici dei driver veri.
   prove/prova-controller.sh   (serve un contenitore con i privilegi e libsdl3-0)"""
import fcntl, os, struct, sys, tempfile, time
os.environ["HOME"] = tempfile.mkdtemp(); os.makedirs("/run/host", exist_ok=True); open("/run/host/container-manager", "w").write("docker")      # senza udev SDL guarda la cartella
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/app")); sys.dont_write_bytecode = True
from PySide6.QtCore import QCoreApplication
import controller as c
app = QCoreApplication([]); male = 0
def ok(n, v, d=""):
    global male
    if not v: male += 1; print("  MALE ", n, d)
class Finto:
    def __init__(s, nome, bus, vid, pid, ver, tasti, assi):
        s.nome, s.assi = nome, assi; s.fd = os.open("/dev/uinput", os.O_WRONLY | os.O_NONBLOCK); io = lambda r, v: fcntl.ioctl(s.fd, r, v)
        io(0x40045564, 1); io(0x40045564, 3); io(0x40045564, 0)
        for b in tasti: io(0x40045565, b)
        for a, (lo, hi, fermo) in assi.items(): io(0x40045567, a); fcntl.ioctl(s.fd, 0x401c5504, struct.pack("<HxxiiiiiI", a, fermo, lo, hi, 0, 0, 0)[:28])
        fcntl.ioctl(s.fd, 0x405c5503, struct.pack("<HHHH80sI", bus, vid, pid, ver, nome.encode(), 0)); io(0x5501, 0); s.sync()
    def ev(s, t, k, v): os.write(s.fd, struct.pack("<qqHHi", 0, 0, t, k, v)); s.sync()
    def sync(s): os.write(s.fd, struct.pack("<qqHHi", 0, 0, 0, 0, 0))
    def via(s): fcntl.ioctl(s.fd, 0x5502); os.close(s.fd)
def gira(t, fino=None):
    k = time.time()
    while time.time() - k < t: 
        app.processEvents(); time.sleep(.003)
        if fino and fino(): return True
    return not fino
S16, U8, HAT = (-32768, 32767, 0), (0, 255, 128), (-1, 1, 0); G8 = (0, 255, 0)
BASE = {"a": 0x130, "b": 0x131, "l": 0x136, "r": 0x137, "indietro": 0x13a, "via": 0x13b, "casa": 0x13c, "ls": 0x13d, "rs": 0x13e}
XB = {**BASE, "x": 0x133, "y": 0x134}; PS = {**BASE, "x": 0x134, "y": 0x133}; CR = {"su": 0x220, "giu": 0x221, "sx": 0x222, "dx": 0x223}
AX = {0: S16, 1: S16, 3: S16, 4: S16, 2: G8, 5: G8, 16: HAT, 17: HAT}; AP = {0: U8, 1: U8, 3: U8, 4: U8, 2: G8, 5: G8, 16: HAT, 17: HAT}; AN = {0: (-32767, 32767, 0), 1: (-32767, 32767, 0), 3: (-32767, 32767, 0), 4: (-32767, 32767, 0), 16: HAT, 17: HAT}
XBT = {0: (0, 65535, 32768), 1: (0, 65535, 32768), 2: (0, 65535, 32768), 5: (0, 65535, 32768), 9: (0, 1023, 0), 10: (0, 1023, 0), 16: HAT, 17: HAT}
N = {"rx": 3, "ry": 4, "zl": 2, "zr": 5}; T2 = [0x138, 0x139]
# nome, bus, marca, modello, versione, tasti, altri tasti che ha, assi, dove stanno levetta destra e grilletti, scritte
VERI = [("Microsoft X-Box 360 pad", 3, 0x45e, 0x28e, 0x110, XB, [], AX, N, "ABXY"), ("Microsoft Xbox One S pad", 3, 0x45e, 0x2ea, 0x408, XB, [], AX, N, "ABXY"), ("Microsoft Xbox Series S|X Controller", 3, 0x45e, 0xb12, 0x50f, XB, [167], AX, N, "ABXY"),
    ("Xbox Wireless Controller", 5, 0x45e, 0xb13, 0x515, XB, [0x132, 0x135, 0x138, 0x139, 167], XBT, {"rx": 2, "ry": 5, "zl": 10, "zr": 9}, "ABXY"),
    ("Sony Interactive Entertainment DualSense Wireless Controller", 3, 0x54c, 0xce6, 0x8111, PS, T2, AP, N, "✕○□△"), ("DualSense Wireless Controller", 5, 0x54c, 0xce6, 0x8100, PS, T2, AP, N, "✕○□△"), ("Sony Interactive Entertainment DualSense Edge Wireless Controller", 3, 0x54c, 0xdf2, 0x8111, PS, T2, AP, N, "✕○□△"),
    ("Sony Interactive Entertainment Wireless Controller", 3, 0x54c, 0x9cc, 0x8111, PS, T2, AP, N, "✕○□△"), ("Sony PLAYSTATION(R)3 Controller", 3, 0x54c, 0x268, 0x8111, {**PS, **CR}, T2, {k: v for k, v in AP.items() if k < 16}, N, "✕○□△"),
    ("Nintendo Switch Pro Controller", 5, 0x57e, 0x2009, 0x8001, {**PS, "zl": 0x138, "zr": 0x139}, [0x135], AN, {"rx": 3, "ry": 4}, "BAYX"),
    ("Logitech Gamepad F310", 3, 0x46d, 0xc21d, 0x4014, XB, [], AX, N, "ABXY"), ("Google LLC Stadia Controller rev. A", 3, 0x18d1, 0x9400, 0x111, XB, [0x2c0, 0x2c1], {0: (1, 255, 128), 1: (1, 255, 128), 2: (1, 255, 128), 5: (1, 255, 128), 9: G8, 10: G8, 16: HAT, 17: HAT}, {"rx": 2, "ry": 5, "zl": 10, "zr": 9}, None),
    ("Marca Mai Vista Pad", 3, 0x1d57, 0xfa77, 0x100, XB, [], AX, N, None)]
def prova(f, u, tasti, assi, dove, p):
    def fatto(nome, v): return gira(.5, lambda: u.v.get(nome, 0) and (v is None or abs(u.v[nome] - v) < .1)) and [k for k in u.v] == [nome]
    for n, b in tasti.items(): f.ev(1, b, 1); ok(f.nome + " tasto " + n, fatto(n, None), u.v); f.ev(1, b, 0); gira(.5, lambda: not u.v)
    if 16 in assi:
        for n, a, v in (("su", 17, -1), ("giu", 17, 1), ("sx", 16, -1), ("dx", 16, 1)): f.ev(3, a, v); ok(f.nome + " croce " + n, fatto(n, None), u.v); f.ev(3, a, 0); gira(.5, lambda: not u.v)
    for n, a in {"lx": 0, "ly": 1, **dove}.items():
        lo, hi, fermo = assi[a]; f.ev(3, a, hi); ok(f.nome + " asse " + n, fatto(n, 1), u.v); f.ev(3, a, fermo); gira(.5, lambda: not u.v)
        if n[0] != "z": f.ev(3, a, lo); ok(f.nome + " asse " + n + " indietro", fatto(n, -1), u.v); f.ev(3, a, fermo); gira(.5, lambda: not u.v)
    print("  visto ", f"{u.nome[:46]:46}", " ".join(u.scritte), "" if u.noto else "(sconosciuto)")
G = c.Tutti(); assert G.L, "libSDL3 non c'è"; arr = []; G.premuti.connect(arr.append); G.attivo(True); ok("niente attaccato", G.elenco == [])
for q in VERI:
    nome, bus, vid, pid, ver, tasti, altri, assi, dove, scr = q; f = Finto(nome, bus, vid, pid, ver, sorted([*tasti.values(), *altri]), assi)
    if not gira(4, lambda: len(G.p) == 1): ok(nome + " si vede", False); f.via(); continue
    u = next(iter(G.p.values())); ok(nome + " si riconosce", u.noto); ok(nome + " scritte", scr is None or "".join(u.scritte) == scr, u.scritte); ok(nome + " cavo", G.elenco[0]["filo"] == (bus == 3)); prova(f, u, tasti, assi, dove, G); f.via(); ok(nome + " si stacca", gira(4, lambda: not G.p and G.elenco == []))
# due insieme: comanda l'ultimo toccato
a, b = (Finto(q[0], *q[1:5], sorted([*q[5].values(), *q[6]]), q[7]) for q in (VERI[0], VERI[4])); ok("due insieme", gira(4, lambda: len(G.p) == 2)); b.ev(1, 0x133, 1); ok("il secondo", gira(1, lambda: arr[-1] == {"y": 1.}), arr[-1]); b.ev(1, 0x133, 0); a.ev(1, 0x133, 1); ok("il primo", gira(1, lambda: arr[-1] == {"x": 1.}), arr[-1])
G.attivo(False); n = len(arr); a.ev(1, 0x130, 1); gira(1.6); ok("con un gioco davanti non ascolta", len(arr) == n and not arr[-1]); a.ev(1, 0x130, 0); a.ev(1, 0x133, 0); G.attivo(True); a.via(); b.via(); gira(4, lambda: not G.p)
# uno senza nome: tasti in disordine, grilletti che muovono anche un tasto, una levetta al contrario
T = dict(a=0x122, b=0x121, x=0x123, y=0x120, l=0x124, r=0x125, indietro=0x128, via=0x129, ls=0x12a, rs=0x12b); SC = {0: U8, 1: U8, 2: U8, 5: U8, 9: G8, 10: G8, 16: HAT, 17: HAT}; DV = {"rx": 5, "ry": 2, "zl": 10, "zr": 9}
f = Finto("Pad da due soldi", 3, 0x9999, 0x1234, 0x1, [*T.values(), 0x126, 0x127], SC); ok("lo sconosciuto si vede", gira(4, lambda: len(G.p) == 1)); u = next(iter(G.p.values())); ok("e si dice", not u.noto and G.elenco[0]["noto"] is False); G.insegna(u.i)
for k in c.PASSI:
    ok("chiede " + k, G.lezioneOra.get("tasto") == k, G.lezioneOra); gira(.05); m = G.passo["n"]
    if k == "casa": G.salta(); continue
    if k in T: e = [(1, T[k], 1, 0)]
    elif k in ("zl", "zr"): e = [(1, 0x126 if k == "zl" else 0x127, 1, 0), (3, DV[k], 255, 0)]
    elif k in ("su", "giu", "sx", "dx"): e = [(3, 17 if k in ("su", "giu") else 16, 1 if k in ("giu", "dx") else -1, 0)]
    else: a_ = {"lx": 0, "ly": 1, **DV}[k]; e = [(3, a_, 0 if k == "ry" else 255, 128)]
    for t, n_, v, _ in e: f.ev(t, n_, v); gira(.04)
    ok("aspetta che lasci " + k, G.passo and G.passo["n"] == m)
    for t, n_, _, z in e: f.ev(t, n_, z); gira(.04)
gira(.3); u = next(iter(G.p.values())); print("  imparato", c.leggi(c.MIEI).strip()); ok("ha imparato", u.noto and G.elenco[0]["mio"] and not G.lezioneOra)
f.ev(3, 2, 0); ok("levetta al contrario", gira(.5, lambda: u.v.get("ry", 0) > .9), u.v); f.ev(3, 2, 128); gira(.1)
prova(f, u, T, SC, {k: v for k, v in DV.items() if k != "ry"}, G); ok("vale nei giochi", "Pad da due soldi" in c.ambiente({})["SDL_GAMECONTROLLERCONFIG"])
f.via(); gira(4, lambda: not G.p); f = Finto("Pad da due soldi", 3, 0x9999, 0x1234, 0x1, [*T.values(), 0x126, 0x127], SC); ok("riattaccato si ricorda", gira(4, lambda: len(G.p) == 1 and next(iter(G.p.values())).noto)); G.dimentica(next(iter(G.p))); ok("si dimentica", not next(iter(G.p.values())).noto and not c.righe())
G.insegna(next(iter(G.p))); f.via(); ok("staccato a metà lezione", gira(4, lambda: not G.p) and not G.lezioneOra)
print("RISULTATO controller veri", "tutto bene" if not male else f"{male} da sistemare"); os._exit(bool(male))
