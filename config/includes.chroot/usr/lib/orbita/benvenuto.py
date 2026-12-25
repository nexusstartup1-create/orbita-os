#!/usr/bin/python3 -I
"""Porta le novità del terminale nel .zshrc di chi ha già Orbita: cambia solo le righe di Orbita, il resto del file resta com'è."""
import os, re, sys
def swap(old, skel):
    """il testo nuovo, oppure None se non c'è niente da cambiare"""
    if "pianeta --saluto" in old: return None
    new = skel[skel.index("# benvenuto"):]
    m = re.search(r"^# benvenuto[^\n]*\nif [^\n]*ORBITA_GREETED[^\n]*\n(?:[ \t]+[^\n]*\n)+fi(?:\n|\Z)", old, re.M)
    return old[:m.start()] + new + old[m.end():] if m else None     # benvenuto tolto o riscritto dall'utente: non si tocca
COMP = "autoload -Uz compinit && compinit -d ~/.cache/zcompdump\n"
AVVIO = "source /usr/share/orbita/terminale/avvio.zsh\n"
RIGA = """# le aggiunte di Orbita: git nel prompt, tempi, z, p, Esc Esc (togli questa riga per farne a meno)
[ -r /usr/share/orbita/terminale/orbita.zsh ] && source /usr/share/orbita/terminale/orbita.zsh
"""
def aggiunte(t):
    """una volta sola: se poi l'utente toglie la riga, resta il segno e non si rimette"""
    if "terminale/orbita.zsh" in t or "# Orbita OS · zsh" not in t: return t
    t = t.replace(COMP, AVVIO, 1); i = t.find("# benvenuto")
    return t[:i] + RIGA + "\n" + t[i:] if i >= 0 else t.rstrip("\n") + "\n\n" + RIGA
def main(f, skel):
    segno = os.path.join(os.path.dirname(os.path.abspath(f)), ".config/orbita/terminale-aggiunto")
    try:
        with open(f, encoding="utf-8") as h: old = h.read()
        with open(skel, encoding="utf-8") as h: new = swap(old, h.read()) or old
    except (OSError, UnicodeDecodeError): return
    if not os.path.exists(segno):
        new = aggiunte(new); os.makedirs(os.path.dirname(segno), exist_ok=True); open(segno, "w").close()
    if new == old: return
    b = f + ".prima-del-pianeta"
    if os.path.exists(b): b = f + ".prima-del-terminale"
    if not os.path.exists(b):
        with open(b, "w", encoding="utf-8") as h: h.write(old)
    f = os.path.realpath(f); tmp = f + ".nuovo"
    with open(tmp, "w", encoding="utf-8") as h: h.write(new)
    os.chmod(tmp, os.stat(f).st_mode & 0o777); os.replace(tmp, f)
if __name__ == "__main__": main(*sys.argv[1:3])
