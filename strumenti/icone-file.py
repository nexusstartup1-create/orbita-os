"""Icone di cartelle e documenti per l'app File: opache, nei colori di Orbita. Scrive usr/lib/orbita/app/ui/file/*.svg
I segni sono gli stessi simboli del sistema (ui/Ui.qml, tabella i)."""
import os, re
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/app/ui"); O = A + "/file"; os.makedirs(O, exist_ok=True)
u = open(A + "/Ui.qml", encoding="utf-8").read(); I = dict(re.findall(r'^\s+(\w+): "([Mm][^"]+)"', u[u.index("readonly property var i:"):].split("})")[0], re.M))
def segno(n, x, y, k, c, w=2, o=1): return f'<g transform="translate({x} {y}) scale({k})" fill="none" stroke="{c}" stroke-opacity="{o}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"><path d="{I[n]}"/></g>'
def salva(n, s): open(f"{O}/{n}.svg", "w").write(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 96 96" width="96" height="96">{s}</svg>')
def cartella(g=None):
    return ('<defs><linearGradient id="d" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#2A78EE"/><stop offset="1" stop-color="#1A56CE"/></linearGradient>'
            '<linearGradient id="f" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#7CC0FF"/><stop offset="1" stop-color="#3F93FA"/></linearGradient></defs>'
            '<path d="M8 26a9 9 0 0 1 9-9h17.5a9 9 0 0 1 6.6 2.9l3.6 3.9a6 6 0 0 0 4.4 1.9H79a9 9 0 0 1 9 9V70H8z" fill="url(#d)"/>'
            '<rect x="15" y="30" width="66" height="30" rx="5" fill="#F4F9FF"/>'
            '<path d="M6 44.500a8 8 0 0 1 8-8h68a8 8 0 0 1 8 8V71a10 10 0 0 1-10 10H16A10 10 0 0 1 6 71z" fill="url(#f)"/>'
            '<path d="M14 37.300h68a7.200 7.200 0 0 1 7.200 7.200" fill="none" stroke="#fff" stroke-opacity=".45" stroke-width="1.400"/>' + (segno(g, 34.8, 45.6, 1.1, "#0F3FA8", 2.1, .62) if g else ""))
for n, g in (("cartella", None), ("cartella-home", "home"), ("cartella-desk", "desk"), ("cartella-doc", "doc"), ("cartella-down", "down"), ("cartella-img", "img"), ("cartella-music", "music"), ("cartella-video", "video"), ("cartella-pencil", "pencil")): salva(n, cartella(g))
TIPI = {"testo": ("list", "#5B7088"), "pdf": ("doc", "#E5484D"), "scritto": ("pencil", "#2468EE"), "tabella": ("grid", "#1E9E63"), "slide": ("desk", "#F08019"), "audio": ("music", "#7A5AF0"), "video": ("video", "#0E93A8"),
        "immagine": ("img", "#2B8FEA"), "archivio": ("folder", "#B07B34"), "codice": ("code", "#12245A"), "programma": ("app", "#2468EE"), "disco": ("disk", "#5B7088"), "altro": ("doc", "#8A99AE")}
manca = {g for g, _ in TIPI.values()} - set(I)
if manca: raise SystemExit(f"simboli che non ci sono: {manca}")
for n, (g, c) in TIPI.items():
    salva(n, '<path d="M18 17a9 9 0 0 1 9-9h29l22 22v49a9 9 0 0 1-9 9H27a9 9 0 0 1-9-9z" fill="#FFFFFF" stroke="#C5D3E6" stroke-width="1.500"/>'
             '<path d="M56 8l22 22H64a8 8 0 0 1-8-8z" fill="#DCE8F7" stroke="#C5D3E6" stroke-width="1.500" stroke-linejoin="round"/>'
             f'<rect x="29" y="35" width="38" height="38" rx="12" fill="{c}" fill-opacity=".13"/>' + segno(g, 35.4, 41.4, 1.05, c, 2))
