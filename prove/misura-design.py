"""Quante misure diverse ci sono nel disegno di Orbita, e quante sono fuori dalle regole (REGOLE-DESIGN.md).
   python3 -B prove/misura-design.py [RADICE] [elenco]      elenco: dice file e riga di quello che è fuori.  Esce con 1 se le misure delle tre raccolte non sono uguali."""
import collections, glob, os, re, sys
ARG = [a for a in sys.argv[1:] if a != "elenco"]; W = ARG[0] if ARG else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
R = W + "/config/includes.chroot"; G = {"app": (R + "/usr/lib/orbita/app", "Ui"), "scrivania": (R + "/etc/skel/.config/quickshell/orbita", "Theme"), "Cometa": (R + "/usr/lib/cometa/qml", "P")}
N = r"(\d+(?:\.\d+)?)\b(?! *[*/?])"; TOK = r"(?:Ui|Theme|P)\.(\w+)"
MISURE = {"raggi": (r"\bradius: ", "r"), "testo": (r"pixelSize: ", "t"), "durate": (r"(?<!PauseAnimation \{ )\bduration: ", ""), "altezze": (r"\b(?:Btn|IconBtn|Field|Pick) \{[^{}\n]*?\b(?:implicitH|h)eight: ", "h")}
CURVE = {"OutCubic", "InCubic", "InOutCubic", "OutBack", "InOutSine"}
RACCOLTE = {"Ui.qml", "Theme.qml", "P.qml", "Icons.qml"}
# personalità dichiarata: disegni, scene e animazioni raccontate. Hanno le loro misure, non quelle dell'interfaccia
SCENE = {"Calcolatrice.qml", "Disegnino.qml", "Proiezione.qml", "Quadro.qml", "Tela.qml", "Truck.qml", "Genie.qml", "Volo.qml", "Background.qml", "BeamBorder.qml", "Cursore.qml", "ModeScene.qml", "ModeWave.qml", "ModePlace.qml", "MeteoIcona.qml",
         "Mondo.qml", "WavyProgress.qml", "AppIcon.qml", "Mappamondo.qml", "OraBlocco.qml", "Stelle.qml", "Stato.qml", "TorBridge.qml", "Trash.qml", "Glyph.qml", "Ic.qml", "OrbitaMark.qml"}
def raccolta(f): return dict(re.findall(r"readonly property int (r(?:Xs|S|M|L|Xl|Finestra)|t[A-Z]\w+|h[A-Z]\w+|rapido|breve|medio|lungo): (?:fermo \? 0 : )?(\d+)", open(f).read()))
if __name__ == "__main__":
    CASA = raccolta(os.path.dirname(os.path.abspath(__file__)) + "/../config/includes.chroot/usr/lib/orbita/app/ui/Ui.qml"); male = 0; reg = {g: raccolta(d + ("/ui/" if u == "Ui" else "/") + u + ".qml") for g, (d, u) in G.items()}; comuni = set.intersection(*(set(x) for x in reg.values())) if all(reg.values()) else set()
    for k in sorted(comuni):
        if len({x[k] for x in reg.values()}) > 1: male += 1; print("DIVERSE", k, {g: x[k] for g, x in reg.items()})
    print(f"{'':10} {'':8} {'tutte':>7} {'interfaccia':>12} {'scritte a mano fuori scala':>28}")
    for g, (d, u) in G.items():
        val = reg[g] or CASA; tutte = collections.defaultdict(set); inter = collections.defaultdict(set); fuori = collections.Counter()
        for f in sorted(glob.glob(d + "/**/*.qml", recursive=True)):
            b = os.path.basename(f)
            if b in RACCOLTE or b == "Ritocca.qml": continue
            for n, r in enumerate(open(f), 1):
                T = [(m, x) for m, (e, _) in MISURE.items() for x in re.findall(e + f"(?:{N}|{TOK})", r)] + [("curve", (c, "")) for c in re.findall(r"Easing\.(\w+)", r) if c != "Type"]
                T += [("pesi", (p, "")) for p in re.findall(r"weight: Font\.(\w+)", r)] + [("colori", (c.upper(), "")) for c in re.findall(r"\"(#[0-9A-Fa-f]{6,8})\"", r)]
                for m, (num, tok) in T:
                    v = num or val.get(tok)
                    if not v: continue
                    tutte[m].add(v)
                    if b in SCENE or m == "durate" and num and float(num) > 500: continue        # oltre il mezzo secondo è una scena, non una risposta
                    inter[m].add(v); scala = {val[k] for k in val if MISURE.get(m) and (k.startswith(MISURE[m][1]) if MISURE[m][1] else k in ("rapido", "breve", "medio", "lungo")) and (MISURE[m][1] != "r" or k != "rapido")}
                    if m == "curve" and v not in CURVE or m in MISURE and num and v not in scala and not (m == "raggi" and float(v) <= 5) and not (m == "testo" and float(v) >= 32):
                        fuori[m] += 1; "elenco" in sys.argv and print(f"  {m} {v}  {os.path.relpath(f, d)}:{n}")
        for m in ("raggi", "testo", "altezze", "pesi", "durate", "curve", "colori"): print(f"{g:10} {m:8} {len(tutte[m]):7} {len(inter[m]):12} {fuori[m] if m not in ('pesi', 'colori') else '':>28}")
    sys.exit(bool(male))
