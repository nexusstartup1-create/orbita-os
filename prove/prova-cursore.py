"""Prove del cursore: cometa-venv/bin/python -I prove/prova-cursore.py"""
import os, struct, subprocess, tempfile
D = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/config/includes.chroot/"; I = D + "usr/share/icons/"; bad = 0
def ok(n, c, o=""):
    global bad; bad += not c; print("  BENE " if c else "  MALE ", n, "" if c else o)
# tutte le forme del protocollo cursor-shape di Wayland, più i nomi vecchi di X11
W = "default context-menu help pointer progress wait cell crosshair text vertical-text alias copy move no-drop not-allowed grab grabbing e-resize n-resize ne-resize nw-resize s-resize se-resize sw-resize w-resize ew-resize ns-resize nesw-resize nwse-resize col-resize row-resize all-scroll zoom-in zoom-out dnd-ask all-resize dnd-copy dnd-link dnd-no-drop up-arrow size_all size_hor size_ver split_h split_v openhand closedhand left_ptr xterm hand2 watch fleur top_left_corner".split()
for t in ("Orbita", "Orbita-notte", "Orbita-bianco"):
    ok(t + ": ci sono tutte le forme", not [w for w in W if not os.path.isfile(I + t + "/cursors/" + w)], [w for w in W if not os.path.isfile(I + t + "/cursors/" + w)])
    ok(t + ": non rimanda ad altri temi (Hyprland userebbe quelli)", "Inherits" not in open(I + t + "/index.theme").read()); e = []; storti = []; vuoti = []; salti = []; arancio = []
    for f in os.listdir(I + t + "/cursors"):
        b = open(I + t + "/cursors/" + f, "rb").read(); m, h, v, n = struct.unpack("<4sIII", b[:16])
        lati = {}
        for k in range(n):
            ty, s, off = struct.unpack("<III", b[16 + 12 * k: 28 + 12 * k]); _, _, s2, _, w, hh, x, y, _ = struct.unpack("<IIIIIIIII", b[off: off + 36]); p = b[off + 36: off + 36 + w * hh * 4]
            if m != b"Xcur" or s != s2 or len(p) != w * hh * 4 or x >= w or y >= hh or any(max(p[i: i + 3]) > p[i + 3] for i in range(0, len(p), 4 * 7)): e.append((f, k))
            if (w | hh) % 2 or s >= 48 and (w % 12 or hh % 12): storti.append((f, s, w, hh))       # sugli schermi a 2x e 3x il lato deve dividersi per la scala, se no certi programmi si chiudono
            if lati.setdefault(s, (w, hh, x, y)) != (w, hh, x, y): salti.append((f, s))
            if f in ("default", "pointer", "text", "copy", "zoom-in") and not any(p[(j * w + i) * 4 + 3] > 200 for j in range(max(0, y - 1), y + 2) for i in range(max(0, x - 1), x + 2)): vuoti.append((f, s))
            if k == 0 and any(p[i + 3] > 250 and p[i + 2] > 220 and 110 < p[i + 1] < 180 and p[i] < 80 for i in range(0, len(p), 4)): arancio.append((f, s))
    ok(t + ": file giusti", not e, e[:4]); ok(t + ": lati divisibili per la scala dello schermo", not storti, storti[:4]); ok(t + ": l'attesa non balla", not salti, salti[:4])
    ok(t + ": il punto attivo sta sul disegno", not vuoti, vuoti[:4]); ok(t + ": niente arancione", not arancio, arancio[:4])
H = tempfile.mkdtemp(); env = {"HOME": H, "PATH": "/usr/bin:/bin"}; c = lambda *a: subprocess.run(["sh", D + "usr/local/bin/orbita-cursore", *a], env=env, capture_output=True, text=True); st = lambda: open(H + "/.config/orbita/cursore").read().split()
c("notte"); ok("sceglie il colore", st() == ["notte", "24"]); c("48"); ok("la grandezza non cambia il colore", st() == ["notte", "48"]); r = c("rosso; rm -rf /"); ok("rifiuta il resto", r.returncode == 2 and st() == ["notte", "48"]); open(H + "/.config/orbita/cursore", "w").write("boh 999"); ok("file rovinato: niente errori", c().returncode == 0)
print(f"Risultato: {bad} male" if bad else "Risultato: tutto bene")
