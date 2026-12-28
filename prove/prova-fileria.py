import os, sys, tempfile
os.environ["HOME"] = H = tempfile.mkdtemp(); sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/astro")); import fileria as f
for d in ("Scaricati", "Documenti", "Mare"): os.mkdir(f"{H}/{d}")
for n in ("a.jpg", "b.PNG", "c.pdf", ".x.jpg", "nota.txt"): open(f"{H}/Scaricati/{n}", "w").write(n)
open(f"{H}/Mare/a.jpg", "w").write("vecchia")
SI = ["sposta tutte le foto che sono in Scaricati dentro una cartella nuova che si chiama Mare", "Copia i pdf di Scaricati nella cartella Bollette", "move all the photos in Downloads into a new folder called Sea", "metti le foto di Scaricati in una cartella nuova che si chiama Gita al lago"]
NO = ["sposta le foto di Scaricati", "sposta le foto di Scaricati nella cartella Mare e poi mandale ad Ada", "sposta le foto del 2024 di Scaricati nella cartella Mare", "sposta le foto di Scaricati in una cartella nuova", "sposta le foto di Scaricati nella cartella ../../etc", "cancella le foto di Scaricati nella cartella Mare", "sposta le foto di Scaricati nella cartella Mare tranne quelle del mare"]
male = [t for t in SI if not f.capisci(t)] + [t for t in NO if f.capisci(t)]
p = f.capisci(SI[0]); n = f.fai(*p); male += [] if n == 2 and open(f"{H}/Mare/a.jpg").read() == "vecchia" and sorted(os.listdir(f"{H}/Mare")) == ["a (2).jpg", "a.jpg", "b.PNG"] and sorted(os.listdir(f"{H}/Scaricati")) == [".x.jpg", "c.pdf", "nota.txt"] else ["spostamento", os.listdir(f"{H}/Mare")]
print("tutto bene" if not male else male); sys.exit(bool(male))
