#!/usr/bin/env python3
"""Comanda la macchina virtuale di prova (QEMU) dal socket QMP.  Uso: vm.py SOCKET comando...
  foto FILE.png | tasti ctrl-alt-f2 ret ... | tieni TASTI | lascia TASTI | scrivi TESTO | vai X Y | clic X Y | trascina X1 Y1 X2 Y2 | aspetta S | spegni
Le coordinate vanno da 0 a 1 (frazione dello schermo)."""
import json, socket, subprocess, sys, time
s = socket.socket(socket.AF_UNIX); s.connect(sys.argv[1]); f = s.makefile("rw")
f.readline()
def q(cmd, **a):
    f.write(json.dumps({"execute": cmd, "arguments": a}) + "\n"); f.flush()
    while True:
        r = json.loads(f.readline())
        if "return" in r: return r["return"]
        if "error" in r: sys.exit(str(r["error"]))
q("qmp_capabilities")
def key(names, t=60): q("send-key", keys=[{"type": "qcode", "data": k} for k in names], **{"hold-time": t}); time.sleep(t / 1000 + .03)
def move(x, y): q("input-send-event", events=[{"type": "abs", "data": {"axis": a, "value": int(v * 32767)}} for a, v in (("x", x), ("y", y))]); time.sleep(.03)
def btn(d, b="left"): q("input-send-event", events=[{"type": "btn", "data": {"down": d, "button": b}}]); time.sleep(.06)
# tastiera italiana (il sistema usa kb_layout = it)
IT = {" ": "spc", "\n": "ret", ".": "dot", ",": "comma", "-": "slash", "'": "minus", "+": "bracket_right", "<": "less", "è": "bracket_left", "ù": "backslash", "\\": "grave_accent"}
SH = {":": "dot", ";": "comma", "_": "slash", "?": "minus", "*": "bracket_right", ">": "less", "!": "1", '"': "2", "$": "4", "%": "5", "&": "6", "/": "7", "(": "8", ")": "9", "=": "0", "|": "grave_accent"}
AG = {"@": "semicolon", "#": "apostrophe", "[": "bracket_left", "]": "bracket_right"}
def write(t):
    for c in t:
        if c in IT: key([IT[c]], 25)
        elif c in SH: key(["shift", SH[c]], 25)
        elif c in AG: key(["alt_r", AG[c]], 25)
        elif c.isupper(): key(["shift", c.lower()], 25)
        else: key([c], 25)
US = {" ": "spc", "\n": "ret", ".": "dot", ",": "comma", "-": "minus", "/": "slash", ";": "semicolon", "'": "apostrophe", "=": "equal"}
US_SH = {":": "semicolon", ">": "dot", "<": "comma", "|": "backslash", "&": "7", "_": "minus", "$": "4", '"': "apostrophe"}
def write_us(t):
    for c in t: key([US[c]] if c in US else ["shift", US_SH[c]] if c in US_SH else ["shift", c.lower()] if c.isupper() else [c], 25)
a = sys.argv[2:]
while a:
    c = a.pop(0)
    if c == "foto": p = a.pop(0); q("screendump", filename=p, format="png")
    elif c == "tasti": key(a.pop(0).split("-"))
    elif c in ("tieni", "lascia"):                                          # tieni meta_l-d … lascia meta_l-d
        k = a.pop(0).split("-")
        for x in k if c == "tieni" else k[::-1]: q("input-send-event", events=[{"type": "key", "data": {"down": c == "tieni", "key": {"type": "qcode", "data": x}}}]); time.sleep(.04)
    elif c == "scrivi": write(a.pop(0).replace("\\n", "\n"))
    elif c == "scrivi-us": write_us(a.pop(0).replace("\\n", "\n"))
    elif c == "vai": move(float(a.pop(0)), float(a.pop(0)))
    elif c == "rotella":                                                    # rotella N: giù se N > 0
        n = int(a.pop(0))
        for _ in range(abs(n)):
            for d in (True, False): q("input-send-event", events=[{"type": "btn", "data": {"button": "wheel-down" if n > 0 else "wheel-up", "down": d}}])
            time.sleep(.03)
    elif c == "clic": x, y = float(a.pop(0)), float(a.pop(0)); move(x - .002, y); move(x, y); time.sleep(.1); btn(True); btn(False)
    elif c == "destro": x, y = float(a.pop(0)), float(a.pop(0)); move(x - .002, y); move(x, y); time.sleep(.1); btn(True, "right"); btn(False, "right")
    elif c == "trascina":
        x, y, X, Y = (float(a.pop(0)) for _ in range(4)); move(x, y); time.sleep(.1); btn(True)
        time.sleep(.12)
        for i in range(1, 21): move(x + (X - x) * i / 20, y + (Y - y) * i / 20); time.sleep(.03)      # alla velocità di una mano: certe app devono ricevere il clic e chiedere lo spostamento
        time.sleep(.15); btn(False)
    elif c == "attacca":        # attacca FILE NOME: collega l'immagine come chiavetta USB (come disco esterno se il nome contiene "fisso")
        p, n = a.pop(0), a.pop(0); q("blockdev-add", **{"driver": "raw", "node-name": "b" + n, "file": {"driver": "file", "filename": p}}); q("device_add", driver="usb-storage", id=n, drive="b" + n, removable="fisso" not in n)
    elif c == "stacca": n = a.pop(0); q("device_del", id=n); time.sleep(1); q("blockdev-del", **{"node-name": "b" + n})
    elif c == "aspetta": time.sleep(float(a.pop(0)))
    elif c == "spegni": q("quit"); break
