# Il permesso del fuso orario apre solo il fuso, e solo a chi è davanti al computer.   python3 -B prove/prova-fuso.py   (serve PySide6)
import os, re, sys
from PySide6.QtCore import QCoreApplication
from PySide6.QtQml import QJSEngine
q = os.path.dirname(os.path.abspath(__file__)); f = q + "/../config/includes.chroot/usr/share/polkit-1/rules.d/60-orbita-fuso.rules"; a = QCoreApplication([]); e = QJSEngine(); male = 0
def v(t, x):
    global male; male += not x; print("  BENE " if x else "  MALE ", t)
r = e.evaluate('var regole = [], polkit = { Result: { YES: "si", NO: "no", AUTH_ADMIN: "password" }, addRule: function (f) { regole.push(f); } };\n' + open(f).read()); v("si legge", not r.isError())
def chiedi(i, l, s): return e.evaluate('regole.map(function (f) { return f({ id: "%s" }, { local: %s, active: %s, user: "x" }); }).join()' % (i, str(l).lower(), str(s).lower())).toString()
F = "org.freedesktop.timedate1.set-timezone"
v("fuso, davanti al computer: sì", chiedi(F, True, True) == "si")
for l, s in ((False, True), (True, False), (False, False)): v(f"fuso, qui={l} attivo={s}: decide Debian", chiedi(F, l, s) == "")
for i in ("org.freedesktop.timedate1.set-time", "org.freedesktop.timedate1.set-ntp", "org.freedesktop.timedate1.set-local-rtc", "org.freedesktop.policykit.exec", "org.orbita.cura", F + "x"): v(f"{i}: decide Debian", chiedi(i, True, True) == "")
print("tutto bene" if not male else f"{male} male"); sys.exit(male > 0)
