"""Quanto ci mettono le app di Orbita ad aprirsi e a cercare.   python3 -B prove/velocita.py [app…]   (in orbita-prove-agente)
Dice la mediana di 5 aperture a freddo, fino alla prima immagine. I limiti sono larghi circa il triplo di quello che si misura qui: servono a accorgersi di un peggioramento."""
import os, subprocess, sys, tempfile, time
Q = os.path.dirname(os.path.abspath(__file__)); R = Q + "/../config/includes.chroot"; H = tempfile.mkdtemp(); os.makedirs(H + "/run", 0o700); male = 0
E = {**os.environ, "HOME": H, "XDG_RUNTIME_DIR": H + "/run", "QT_QPA_PLATFORM": "offscreen", "QT_QUICK_BACKEND": "software"}
def misura(f, n=5):
    t = []
    for _ in range(n): a = time.perf_counter(); f(); t.append(time.perf_counter() - a)
    return sorted(t)[n // 2]
def dice(nome, s, limite):
    global male; male += s > limite; print(f"  {'BENE' if s <= limite else 'MALE'}  {nome:<24}{s:6.2f} s   (limite {limite})", flush=True)
for a in sys.argv[1:] or ["impostazioni", "monitor", "note", "calcolatrice", "negozio", "file", "scrivi", "fogli", "ritocca", "traccia", "impagina", "leggio", "onda", "monta", "immagini", "programmi", "giochi", "progetti", "stampa", "cerca"]:
    if a == "cerca":
        for i in range(20000): d = f"{H}/Documenti/{i // 200}"; (i % 200) or os.makedirs(d, exist_ok=True); open(f"{d}/foglio-{i}.txt", "w").close()
        dice("ricerca fra 20000 file", misura(lambda: subprocess.run(["python3", R + "/usr/local/bin/orbita-cerca", "foglio-1999"], env=E, stdout=subprocess.DEVNULL)), 1.0); continue
    f = H + "/f.png"
    def apre():
        if os.path.exists(f): os.remove(f)
        r = subprocess.run(["python3", "-I", R + "/usr/lib/orbita/app/orbita-app.py", a], env={**E, "ORBITA_FOTO": f, "ORBITA_ATTESA": "1"}, capture_output=True, text=True, timeout=30)
        if not os.path.exists(f) or os.path.getsize(f) < 3000: sys.exit(f"  MALE  {a}: la finestra non è comparsa\n{r.stderr[-600:]}")
    dice(a, misura(apre), 1.5)
sys.exit(bool(male))
