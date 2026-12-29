"""Agenda e documenti di Astro: niente doppioni, totali giusti, nomi di file scritti male.   python3 -B prove/prova-agenda.py"""
import os, sys, tempfile, time
d = tempfile.mkdtemp(); os.environ["HOME"] = d; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/astro"))
import agenda as G, carte as C
male = 0
def ok(v, n):
    global male
    if not v: male += 1; print("MALE", n)
q = time.time() + 9999; G.metti(q, "Chiamare Anna"); G.metti(q, "chiamare anna"); ok(len(G.impegni()) == 1, "stesso promemoria detto due volte"); G.metti(q + 60, "Chiamare Anna"); ok(len(G.impegni()) == 2, "a un'altra ora è un altro")
t = C.leggi(C.crea("P.xlsx|Voce|A (€)|B (€)|Totale (€)", "Rossi|45,00|15|=*SOMMA(B3:D3)\nBianchi|60|=0,00€|=SOMMA(E3:G3)\nTotale|||=SOMMA(H4:H5)", d)); ok("60.0\n" in t and "| 120.0" in t and "=" not in t, "totali di riga e di colonna: " + t)
print("tutto bene" if not male else f"{male} male"); sys.exit(bool(male))
