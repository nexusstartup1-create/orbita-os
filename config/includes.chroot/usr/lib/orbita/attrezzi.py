#!/usr/bin/python3 -I
"""Gli attrezzi del terminale di Orbita. Un solo file: il nome con cui lo si chiama decide cosa fa (collegamenti in /usr/local/bin).
Niente esce dal computer, niente si sovrascrive, e prima di togliere qualcosa si chiede."""
import collections, glob, json, math, os, re, select, shutil, signal, stat, subprocess, sys, tarfile, termios, time, zipfile

HOME = os.path.expanduser("~")
COLORI = not os.environ.get("NO_COLOR")
BLU, CIELO, ARA, VERDE, ROSSO, GRIGIO, CARTA, NOTTE, CUPO = (61, 134, 255), (143, 211, 240), (255, 158, 74), (143, 217, 168), (255, 107, 94), (125, 138, 168), (230, 236, 248), (11, 19, 48), (44, 60, 104)
mix = lambda a, b, k: tuple(round(x + (y - x) * max(0, min(1, k))) for x, y in zip(a, b))
def col(c, s, bold=False, bg=None):
    return f"\033[{'1;' if bold else ''}38;2;{c[0]};{c[1]};{c[2]}{f';48;2;{bg[0]};{bg[1]};{bg[2]}' if bg else ''}m{s}\033[0m" if COLORI else str(s)
largo = lambda s: len(re.sub(r"\033\[[0-9;]*m|\u200c", "", s))
pulito = lambda t: "".join(c if c.isprintable() else "?" for c in str(t))      # i nomi li sceglie chiunque: niente comandi nascosti per il terminale
corto = lambda s, n: s if len(s) <= n else s[:max(0, n - 1)] + "…"
breve = lambda p: "~" + p[len(HOME):] if p == HOME or p.startswith(HOME + "/") else p
def taglia(s, n):
    """accorcia una riga colorata a n caratteri"""
    out, k = "", 0
    for p in re.split(r"(\033\[[0-9;]*m)", s):
        if p.startswith("\033"): out += p
        else: out += p[:max(0, n - k)]; k += len(p)
    return out + "\033[0m"
def riempi(s, n): return s + " " * max(0, n - largo(s))
def peso(n):
    for u in ("B", "KB", "MB", "GB", "TB"):
        if n < 1000 or u == "TB": return f"{n:.0f} {u}" if u == "B" or n >= 10 else f"{n:.1f} {u}".replace(".", ",")
        n /= 1000
def leggi(p):
    try:
        with open(p, encoding="utf-8", errors="replace") as f: return f.read()
    except OSError: return ""
def muori(t): print(f"\n  {col(ROSSO, '■')} {pulito(t)}\n", file=sys.stderr); sys.exit(1)
def fatto(t, sotto=""): print(f"\n  {col(VERDE, '●')} {t}" + (f"\n    {col(GRIGIO, sotto)}" if sotto else "") + "\n")
def chiedi(t):
    if not sys.stdin.isatty(): return False
    try: return input(f"  {col(ARA, '?')} {t} {col(GRIGIO, '[s/N]')} ").strip().lower() in ("s", "si", "sì", "y")
    except EOFError: return False
def barra(q, n, a=BLU, b=CIELO):
    if q >= 0.85: a, b = (255, 122, 24), (255, 190, 96)
    k = max(0, min(n, round(q * n))); return "".join(col(mix(a, b, i / max(1, n)), "━") for i in range(k)) + col(CUPO, "━" * (n - k))


class Schermo:
    """tutto lo schermo del terminale, un tasto alla volta; alla fine rimette ogni cosa com'era"""
    def __enter__(self):
        self.fd = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY); self.old = termios.tcgetattr(self.fd); n = termios.tcgetattr(self.fd)
        n[3] &= ~(termios.ICANON | termios.ECHO | termios.ISIG); n[6][termios.VMIN] = 1; n[6][termios.VTIME] = 0; termios.tcsetattr(self.fd, termios.TCSADRAIN, n)
        self.scrivi("\033[?1049h\033[?25l"); self.prima = None; return self
    def __exit__(self, *_): self.scrivi("\033[0m\033[?25h\033[?1049l"); termios.tcsetattr(self.fd, termios.TCSADRAIN, self.old); os.close(self.fd)
    def scrivi(self, s):
        b = s.encode("utf-8", "replace")
        while b: b = b[os.write(self.fd, b):]
    def misura(self): return os.get_terminal_size(self.fd)
    def mostra(self, righe):
        c, r = m = self.misura(); righe = [l if largo(l) <= c else taglia(l, c) for l in righe[:r]]
        self.scrivi("\033[?2026h" + ("\033[2J" if m != self.prima else "") + "\033[H" + "\r\n".join(l + "\033[K" for l in righe) + "\033[J\033[?2026l"); self.prima = m
    def tasto(self, attesa):
        if not select.select([self.fd], [], [], attesa)[0]: return ""
        b = os.read(self.fd, 1)
        if b == b"\033":
            while select.select([self.fd], [], [], 0.03)[0] and len(b) < 16:
                b += os.read(self.fd, 1)
                if re.fullmatch(rb"\033(\[[0-9;?]*[A-Za-z~]|O.)", b): break
            return {b"\033": "esc", b"A": "su", b"B": "giu", b"C": "destra", b"D": "sinistra", b"H": "inizio", b"F": "fine"}.get(b if b == b"\033" else b[-1:], "?")
        if b[0] >= 0xC0:
            for _ in range(3 if b[0] >= 0xF0 else 2 if b[0] >= 0xE0 else 1): b += os.read(self.fd, 1)
        return {"\r": "invio", "\n": "invio", "\x7f": "indietro", "\x08": "indietro", "\x03": "esc", "\x04": "esc", "\t": "tab"}.get(s := b.decode("utf-8", "ignore"), s)


def scatola(titolo, righe, w, h, c=BLU, acceso=False):
    """un riquadro con gli angoli tondi: la luce viene dall'alto a sinistra, quindi il bordo sfuma"""
    a, b = (mix(c, (255, 255, 255), 0.25) if acceso else c), mix(c, NOTTE, 0.72); t = f" {titolo} " if titolo else ""; n = w - 3 - len(t)
    out = [col(a, "╭─") + col(CARTA, t, True) + "".join(col(mix(a, b, i / max(1, n)), "─") for i in range(n)) + col(b, "╮")]
    for i in range(h - 2):
        l = righe[i] if i < len(righe) else ""; out.append(col(mix(a, b, i / max(1, h - 2)), "│") + " " + riempi(l, w - 4) + " " + col(b, "│"))
    return out + [col(b, "╰" + "─" * (w - 2) + "╯")]
def affianca(*blocchi): return [" ".join(x) for x in zip(*blocchi)]


# ══════════════ cruscotto: come sta il computer, dal vivo ══════════════
def onda(v, w, h, tetto=None, a=BLU, b=CIELO):
    """un grafico pieno fatto di puntini (2×4 per carattere)"""
    v = list(v)[-w * 2:]; v = [0] * (w * 2 - len(v)) + v; tetto = tetto or max(max(v), 1e-9); alti = [min(h * 4, round(x / tetto * h * 4)) for x in v]; bit = ((0x40, 0x04, 0x02, 0x01), (0x80, 0x20, 0x10, 0x08)); out = []
    for y in range(h):
        s = ""; base = (h - 1 - y) * 4
        for x in range(w):
            n = 0
            for i in (0, 1):
                for j in range(max(0, min(4, alti[x * 2 + i] - base))): n |= bit[i][j]
            s += chr(0x2800 + n) if n else " "
        out.append(col(mix(b, a, y / max(1, h - 1)), s))
    return out
class Misure:
    def __init__(self): self.cpu = {}; self.proc = {}; self.rete = self.disco = None; self.t = time.monotonic(); self.storia = {k: collections.deque([0.0], 400) for k in ("cpu", "giu", "su", "leggi", "scrivi")}; self.nuclei = []; self.programmi = []; self.tic = os.sysconf("SC_CLK_TCK"); self.leggi()
    def leggi(self):
        t = time.monotonic(); dt = max(0.05, t - self.t); self.t = t; tot = 0.0; nuclei = []
        for l in leggi("/proc/stat").split("\n"):
            p = l.split()
            if p and p[0].startswith("cpu"):
                v = [int(x) for x in p[1:9]]; s, fermo = sum(v), v[3] + v[4]; a, b = self.cpu.get(p[0], (0, 0)); q = 1 - (fermo - b) / (s - a) if s > a else 0; self.cpu[p[0]] = (s, fermo)
                if p[0] == "cpu": tot = q
                else: nuclei.append(max(0, min(1, q)))
        self.nuclei = nuclei; self.storia["cpu"].append(max(0, min(1, tot)))
        g = s = 0
        for l in leggi("/proc/net/dev").split("\n")[2:]:
            n, _, v = l.partition(":"); v = v.split()
            if v and n.strip() != "lo" and not n.strip().startswith(("veth", "docker", "br-")): g += int(v[0]); s += int(v[8])
        if self.rete: self.storia["giu"].append(max(0, (g - self.rete[0]) / dt)); self.storia["su"].append(max(0, (s - self.rete[1]) / dt))
        self.rete = (g, s); a = b = 0
        for l in leggi("/proc/diskstats").split("\n"):
            p = l.split()
            if len(p) > 9 and re.fullmatch(r"sd[a-z]+|vd[a-z]+|nvme\d+n\d+|mmcblk\d+", p[2]): a += int(p[5]) * 512; b += int(p[9]) * 512
        if self.disco: self.storia["leggi"].append(max(0, (a - self.disco[0]) / dt)); self.storia["scrivi"].append(max(0, (b - self.disco[1]) / dt))
        self.disco = (a, b); nuovi, L, pag = {}, [], os.sysconf("SC_PAGE_SIZE")
        for d in os.listdir("/proc"):
            if not d.isdigit(): continue
            x = leggi(f"/proc/{d}/stat"); i = x.rfind(")")
            if i < 0: continue
            p = x[i + 2:].split(); u = int(p[11]) + int(p[12]); nuovi[d] = u
            L.append(((u - self.proc.get(d, u)) / self.tic / dt, int(p[21]) * pag, pulito(x[x.find("(") + 1:i]), int(d)))
        self.proc = nuovi; self.programmi = sorted(L, reverse=True)
        self.mem = {k: int(v) * 1024 for k, v in re.findall(r"(\w+):\s+(\d+) kB", leggi("/proc/meminfo"))}
def quadro(m, c, r, scelto, avviso=""):
    s = m.storia; ora = time.strftime("%H:%M"); up = int(float((leggi("/proc/uptime").split() or ["0"])[0])) // 60; acceso = f"acceso da {up // 1440} g {up % 1440 // 60} h" if up >= 1440 else f"acceso da {up // 60} h {up % 60} min"
    testa = " " + col(ARA, "●") + col(BLU, "━━ ") + col(CARTA, "Cruscotto", True) + col(GRIGIO, "  " + acceso); testa = riempi(testa, c - 7) + col(CARTA, ora)
    A = max(8, (r - 3) * 45 // 100); w1 = c * 58 // 100; w2 = c - w1 - 1; q = s["cpu"][-1]; nn = min(len(m.nuclei), 8); hg = A - 3 - (nn + 1) // 2 if w1 > 40 else A - 3
    cpu = [col(CARTA, f"{q * 100:3.0f}%", True) + col(GRIGIO, f"  carico {os.getloadavg()[0]:.2f}".replace(".", ","))] + onda(s["cpu"], w1 - 4, max(2, hg), 1.0, (40, 92, 220), CIELO if q < 0.85 else ARA)
    if hg != A - 3:
        k = (w1 - 6) // 2 - 7
        for i in range(0, nn, 2): cpu.append("  ".join(col(GRIGIO, f"{j + 1} ") + barra(m.nuclei[j], k) + col(CARTA, f"{m.nuclei[j] * 100:3.0f}%") for j in range(i, min(i + 2, nn))))
    M = m.mem; tot = M.get("MemTotal", 1); usata = tot - M.get("MemAvailable", 0); st = M.get("SwapTotal", 0); su = st - M.get("SwapFree", 0); d = shutil.disk_usage("/"); n = w2 - 4
    mem = [riempi(col(CARTA, "Memoria", True), n - 18) + col(GRIGIO, f"{peso(usata)} di {peso(tot)}".rjust(18)), barra(usata / tot, n)] + ([riempi(col(CARTA, "Scambio", True), n - 18) + col(GRIGIO, f"{peso(su)} di {peso(st)}".rjust(18)), barra(su / st, n)] if st else []) + [riempi(col(CARTA, "Disco", True), n - 18) + col(GRIGIO, f"{peso(d.free)} liberi".rjust(18)), barra(d.used / max(1, d.total), n)]
    if st and len(mem) < A - 2: mem = [x for i in range(0, 6, 2) for x in (mem[i], mem[i + 1], "")][:A - 2]
    B = r - 3 - A; w3 = c * 42 // 100; w4 = c - w3 - 1; k = w3 - 4; hr = max(1, (B - 4) // 2)
    v = lambda x: (peso(x) + "/s").rjust(10)
    rete = [col(CIELO, "↓") + col(CARTA, v(s["giu"][-1])) + col(ARA, "   ↑") + col(CARTA, v(s["su"][-1]))] + onda(s["giu"], k, hr, max(max(s["giu"]), 20000)) + [col(GRIGIO, "disco") + col(CIELO, "  legge") + col(CARTA, v(s["leggi"][-1])) + col(ARA, "  scrive") + col(CARTA, v(s["scrivi"][-1]))] + onda(s["scrivi"], k, max(1, B - 4 - hr), max(max(s["scrivi"]), 1e5), (150, 70, 20), ARA)
    righe = [col(GRIGIO, riempi("programma", w4 - 28) + "  cpu   memoria     n°")]
    for i, (cu, me, no, pid) in enumerate(m.programmi[:B - 3]):
        l = riempi(corto(no, w4 - 29), w4 - 28) + f"{cu * 100:4.0f}%{peso(me):>10}{pid:>7}"; l = riempi(l, w4 - 4); righe.append(col((255, 255, 255), l, True, (36, 88, 214)) if i == scelto else col(mix(GRIGIO, CARTA, min(1, 0.35 + cu * 2)), l))
    piede = avviso or col(GRIGIO, "  ↑ ↓  scegli      t  chiudi il programma scelto      q  esci")
    return [testa] + affianca(scatola("Processore", cpu, w1, A), scatola("Memoria e disco", mem, w2, A)) + affianca(scatola("Rete", rete, w3, B), scatola("Programmi", righe, w4, B)) + [piede]
def cruscotto(a):
    if not sys.platform.startswith("linux"): muori("il cruscotto funziona solo su Orbita")
    m = Misure(); time.sleep(0.25); m.leggi()
    if not sys.stdout.isatty():
        for cu, me, n, pid in m.programmi[:12]: print(f"{pid:>7} {cu * 100:5.1f}% {peso(me):>9}  {n}")
        return 0
    with Schermo() as s:
        scelto, chiudo, avviso, fino, prossimo = 0, None, "", 0, 0
        while True:
            t = time.monotonic(); c, r = s.misura()
            if t >= prossimo and not chiudo: m.leggi(); prossimo = t + 1
            if c < 70 or r < 20: s.mostra(["", "  La finestra è troppo piccola: allargala un po'.", "", "  q  esci"])
            else:
                if t > fino and not chiudo: avviso = ""
                s.mostra(quadro(m, c, r, scelto, avviso))
            k = s.tasto(max(0.02, min(1.0, prossimo - time.monotonic())) if not chiudo else 30)
            if chiudo:
                if k in ("s", "S"):
                    try: os.kill(chiudo[3], signal.SIGTERM); avviso = col(VERDE, f"  ● Ho chiesto a {chiudo[2]} di chiudersi.")
                    except ProcessLookupError: avviso = col(GRIGIO, "  Era già chiuso.")
                    except PermissionError: avviso = col(ROSSO, f"  ■ {chiudo[2]} è del sistema: non lo chiudo.")
                    fino = time.monotonic() + 4; chiudo = None
                elif k: chiudo = None; avviso = ""
            elif k in ("q", "esc"): return 0
            elif k in ("su", "giu"): scelto = max(0, min(scelto + (1 if k == "giu" else -1), len(m.programmi) - 1, max(1, r - 3 - max(8, (r - 3) * 45 // 100) - 3) - 1))
            elif k == "t" and m.programmi: chiudo = m.programmi[scelto]; avviso = col(ARA, f"  ? Chiudo {chiudo[2]} ({chiudo[3]})? Quello che non è salvato va perso.   s sì      un altro tasto no")


# ══════════════ spazio: cosa occupa il disco, a riquadri ══════════════
def pesa(cartella, su=lambda n: None):
    """quanto pesa ogni cosa dentro la cartella; non segue i collegamenti e resta sullo stesso disco"""
    disco = os.lstat(cartella).st_dev; visti = set(); conta = 0
    def sotto(p):
        nonlocal conta; tot = 0; pila = [p]
        while pila:
            try:
                with os.scandir(pila.pop()) as it:
                    for e in it:
                        try: st = e.stat(follow_symlinks=False)
                        except OSError: continue
                        if st.st_nlink > 1 and not stat.S_ISDIR(st.st_mode):
                            if (st.st_dev, st.st_ino) in visti: continue
                            visti.add((st.st_dev, st.st_ino))
                        tot += st.st_blocks * 512; conta += 1
                        if conta % 4000 == 0: su(conta)
                        if stat.S_ISDIR(st.st_mode) and st.st_dev == disco: pila.append(e.path)
            except OSError: continue
        return tot
    L = []
    with os.scandir(cartella) as it:
        for e in it:
            try: st = e.stat(follow_symlinks=False)
            except OSError: continue
            d = stat.S_ISDIR(st.st_mode); L.append((st.st_blocks * 512 + (sotto(e.path) if d and st.st_dev == disco else 0), pulito(e.name), d, e.path))
    return sorted(L, key=lambda x: (-x[0], x[1]))
def riquadri(pesi, x, y, w, h, alt=2.1):
    """dispone i pesi in rettangoli il più possibile quadrati (squarified treemap); ridà x, y, larghezza, altezza"""
    out = []; pesi = list(pesi); tot = sum(pesi) or 1
    while pesi and w >= 1 and h >= 1:
        lungo = w >= h * alt; lato = h * alt if lungo else w; area = w * h * alt; riga, somma, peggio = [], 0, 1e18
        for p in pesi:
            s = somma + p; sp = s / tot * area / lato or 1e-9; q = max(max(sp / (l := x_ / s * lato or 1e-9), l / sp) for x_ in riga + [p])
            if riga and q > peggio: break
            riga.append(p); somma, peggio = s, q
        k = somma / tot; pesi = pesi[len(riga):]; tot -= somma; z = 0.0
        if lungo:
            lw = w if not pesi else max(1, min(w, round(w * k)))
            for p in riga: a, b = round(z * h), round((z + p / somma) * h); z += p / somma; out.append((x, y + a, lw, b - a))
            x += lw; w -= lw
        else:
            lh = h if not pesi else max(1, min(h, round(h * k)))
            for p in riga: a, b = round(z * w), round((z + p / somma) * w); z += p / somma; out.append((x + a, y, b - a, lh))
            y += lh; h -= lh
    return out + [(0, 0, 0, 0)] * len(pesi)
TINTE = [(36, 88, 214), (24, 118, 190), (52, 72, 178), (190, 98, 34), (30, 132, 150), (76, 84, 168), (28, 100, 226), (92, 108, 146)]
def spazio(a):
    p = os.path.realpath(a[0] if a else "."); os.path.isdir(p) or muori(f"non è una cartella: {a[0] if a else '.'}")
    if not (sys.stdout.isatty() and sys.stdin.isatty()):
        L = pesa(p); tot = sum(x[0] for x in L) or 1; print(f"\n  {breve(p)}  {peso(tot)}\n")
        for n, nome, d, _ in L[:20]: print(f"  {peso(n):>8}  {barra(n / tot, 20, BLU, CIELO) if COLORI else ''} {nome}{'/' if d else ''}")
        print(); return 0
    with Schermo() as s:
        memoria, scelto = {}, 0
        while True:
            if p not in memoria:
                giro = lambda n: s.mostra(["", col(ARA, "  ● ") + col(CARTA, breve(pulito(p)), True), "", col(GRIGIO, f"    Guardo quanto pesa ogni cosa… {n} file")]); giro(0)
                try: memoria[p] = pesa(p, giro)
                except OSError: memoria[p] = []
            L = [x for x in memoria[p] if x[0] > 0]; tot = sum(x[0] for x in L) or 1; c, r = s.misura(); W, H = c, r - 3; mostra = L[:40]; resto = sum(x[0] for x in L[40:])
            if resto: mostra = mostra + [(resto, f"altre {len(L) - 40} cose", False, "")]
            R = riquadri([x[0] for x in mostra], 0, 0, W, H); vivi = [i for i, z in enumerate(R) if z[2] > 0 and z[3] > 0]; scelto = min(scelto, max(0, len(vivi) - 1)); qui = vivi[scelto] if vivi else -1
            tela = [[(" ", None, NOTTE)] * W for _ in range(H)]
            for i, ((n, nome, d, _), (x, y, w, h)) in enumerate(zip(mostra, R)):
                if w < 1 or h < 1: continue
                base = TINTE[i % len(TINTE)] if d else (58, 70, 104); su, giu = (mix(base, (255, 255, 255), 0.16), mix(base, NOTTE, 0.30))
                if i == qui: su, giu = (255, 164, 74), (232, 106, 20)
                for yy in range(h):
                    f = mix(su, giu, yy / max(1, h - 1))
                    for xx in range(w): tela[y + yy][x + xx] = (" ", None, f if xx < w - 1 or w < 3 else mix(f, NOTTE, 0.55))
                for j, t in enumerate((nome + ("/" if d else ""), f"{peso(n)}  {n / tot * 100:.0f}%")):
                    if h > j and w > 5:
                        for k, ch in enumerate(corto(t, w - 3)): tela[y + min(j + (h > 3), h - 1)][x + 1 + k] = (ch, (255, 255, 255) if j == 0 else (214, 228, 255) if i != qui else (255, 240, 224), tela[y + min(j + (h > 3), h - 1)][x + 1 + k][2])
            righe = []
            for riga in tela:
                o, f0, b0 = "", None, None
                for ch, f, b in riga:
                    if b != b0: o += f"\033[48;2;{b[0]};{b[1]};{b[2]}m"; b0 = b
                    if f and f != f0: o += f"\033[1;38;2;{f[0]};{f[1]};{f[2]}m"; f0 = f
                    o += ch
                righe.append(o + "\033[0m")
            x = mostra[qui] if qui >= 0 else None
            s.mostra([" " + col(ARA, "● ") + col(CARTA, corto(breve(pulito(p)), W - 24), True) + col(GRIGIO, f"   {peso(tot)}, {len(L)} cose"), ""] + righe + [col(GRIGIO, "  frecce  scegli    invio  entra    indietro  torna su    a  apri    q  esci") if x else col(GRIGIO, "  Qui non c'è niente.    indietro  torna su    q  esci")])
            k = s.tasto(3600)
            if k in ("q", "esc"): return 0
            if k == "indietro" and p != "/": prima = p; p = os.path.dirname(p); scelto = 0
            elif x and k == "invio" and x[2]: p = x[3]; scelto = 0
            elif x and k == "a" and x[3]: subprocess.Popen(["xdg-open", x[3] if x[2] else os.path.dirname(x[3])], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            elif x and k in ("su", "giu", "destra", "sinistra"):
                X, Y, w0, h0 = R[qui]; cx, cy = X + w0 / 2, (Y + h0 / 2) * 2.1; dx, dy = {"su": (0, -1), "giu": (0, 1), "destra": (1, 0), "sinistra": (-1, 0)}[k]; meglio = None
                for j, i in enumerate(vivi):
                    ex, ey = R[i][0] + R[i][2] / 2 - cx, (R[i][1] + R[i][3] / 2) * 2.1 - cy; av = ex * dx + ey * dy
                    if av > 0.4 and (meglio is None or av + 2.2 * abs(ex * dy + ey * dx) < meglio[0]): meglio = (av + 2.2 * abs(ex * dy + ey * dx), j)
                if meglio: scelto = meglio[1]


# ══════════════ luna: com'è stanotte ══════════════
def elongazione(t):
    """quanto la luna è lontana dal sole nel cielo, in gradi: 0 nuova, 180 piena (Meeus, cap. 48: sbaglia di circa un'ora)"""
    T = (t / 86400 + 2440587.5 - 2451545) / 36525; g = math.radians
    D = 297.8501921 + 445267.1114034 * T - 0.0018819 * T * T; M = 357.5291092 + 35999.0502909 * T; m = 134.9633964 + 477198.8675055 * T + 0.0087414 * T * T
    return (D + 6.289 * math.sin(g(m)) - 2.100 * math.sin(g(M)) + 1.274 * math.sin(g(2 * D - m)) + 0.658 * math.sin(g(2 * D)) + 0.214 * math.sin(g(2 * m)) + 0.110 * math.sin(g(D))) % 360
def prossima(t, gradi):
    f = lambda x: (elongazione(x) - gradi + 180) % 360 - 180; a = t; fa = f(a)
    while True:
        b = a + 21600; fb = f(b)
        if fa < 0 <= fb and fb - fa < 90: break
        a, fa = b, fb
    for _ in range(24): m = (a + b) / 2; (a, b) = (m, b) if f(m) < 0 else (a, m)
    return b
MARI = [(33, -16, 18, 18), (28, 18, 11, 11), (9, 31, 14, 13), (17, 59, 7, 8), (-7, 51, 13, 9), (-15, 35, 6, 6), (-20, -16, 10, 12), (-24, -39, 7, 7), (12, -55, 24, 17), (40, -52, 12, 14), (56, 0, 5, 34), (-9, -28, 9, 12), (13, 4, 5, 6), (44, -31, 5, 8)]
CRATERI = [(-43, -11, 3.2, 1), (10, -20, 3, 0.8), (8, -38, 2, 0.7), (24, -47, 2, 0.9), (-58, -14, 6, 0), (-49, -6, 4, 0), (51, -9, 3, -0.6), (-61, 40, 5, 0), (-9, -2, 4.4, 0), (-32, -40, 3, 0.3), (0, 71, 4, 0.2), (49, 40, 4, 0)]      # Tycho, Copernico, Keplero, Aristarco, Clavius…
def suolo(X, Y, Z):
    """quanto è chiara la superficie in un punto: i mari veri sono scuri, Tycho manda i suoi raggi"""
    la, lo = math.degrees(math.asin(max(-1, min(1, -Y)))), math.degrees(math.atan2(X, Z)); c = 0.86 + 0.05 * math.sin(la * 0.9 + 3 * math.sin(lo * 0.21)) * math.sin(lo * 0.8 + 2 * math.sin(la * 0.3))
    for a, o, ra, ro in MARI:
        d = math.hypot((la - a) / ra, (lo - o) * math.cos(math.radians(la)) / ro) + 0.13 * math.sin(la * 0.5 + o) * math.sin(lo * 0.43 + a)
        if d < 1.12: c = min(c, 0.45 + 0.35 * max(0, (d - 0.75) / 0.37))
    for a, o, r, raggi in CRATERI:
        dx, dy = (lo - o) * math.cos(math.radians(la)), la - a; d = math.hypot(dx, dy) / r
        if d < 1.35: c = c * 0.80 if d < 0.75 else min(1.0, c + 0.16)
        elif raggi > 0 and d < 13 * raggi and math.sin(math.atan2(dy, dx) * 9 + o) > 0.80: c = min(1.0, c + 0.20 * raggi * (1 - d / (13 * raggi)))
    return c
def disegna_luna(e, h, alta=2.0):
    """la luna in caratteri, alta h righe, con la luce di quell'angolo"""
    P = pianeta(); R = h / 2; w = int(h * alta) + 6; s, c = math.sin(math.radians(e)), -math.cos(math.radians(e)); out = []
    for y in range(h):
        l = ""
        for x in range(w):
            Q, tot, n = [], 0.0, 0
            for dx, dy in P.PUNTI:
                X, Y = (x + dx - (w - 1) / 2) / (R * alta), (y + dy - (h - 1) / 2) / R; d = X * X + Y * Y
                if d >= 1: Q.append(0); continue
                Z = math.sqrt(1 - d); luce = max(0, min(1, (X * s + Z * c) * 2.6 + 0.10)) ** 0.8; v = suolo(X, Y, Z) * (0.72 + 0.28 * Z) * (0.055 + 0.945 * luce); tot += v; n += 1; Q.append(max(1, min(9, int(1 + 8.6 * v ** 1.35))) if v > 0.09 else 0)
            if n: v = tot / n; b = mix((14, 22, 52), (188, 196, 214), v ** 1.25); l += col(mix((40, 52, 92), (255, 253, 244), v * 1.12), P.glifo(tuple(Q)), bg=mix(NOTTE, b, n / 6 * 0.92)) if COLORI else P.glifo(tuple(Q))
            else:
                z = P.caso(x * 97 + y * 131); l += col(mix(NOTTE, (190, 210, 255), 0.25 + z * 0.5), "." if z < 0.985 else "+") if z > 0.955 else " "
        out.append(re.sub(r"([-=*%:.])(?=((?:\033\[[0-9;]*m)*)\1)", "\\1\u200c", l) if "kitty" in os.environ.get("TERM", "") else l)      # il carattere del terminale unisce ===: un segno invisibile li stacca
    return out
def pianeta():
    import importlib.machinery, importlib.util
    sys.dont_write_bytecode = True; p = next((x for x in ("/usr/local/bin/pianeta", os.path.join(os.path.dirname(os.path.realpath(__file__)), "../../local/bin/pianeta")) if os.path.exists(x)), None) or muori("manca il comando pianeta")
    l = importlib.machinery.SourceFileLoader("pianeta", p); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("pianeta", l)); l.exec_module(m); globals()["pianeta"] = lambda: m; return m
GIORNI, MESI = ["lun", "mar", "mer", "gio", "ven", "sab", "dom"], ["gennaio", "febbraio", "marzo", "aprile", "maggio", "giugno", "luglio", "agosto", "settembre", "ottobre", "novembre", "dicembre"]
def quando(t): x = time.localtime(t); return f"{GIORNI[x.tm_wday]} {x.tm_mday} {MESI[x.tm_mon - 1]}, {x.tm_hour:02}:{x.tm_min:02}"
def fase(e): return ["Luna nuova", "Falce crescente", "Primo quarto", "Gibbosa crescente", "Luna piena", "Gibbosa calante", "Ultimo quarto", "Falce calante"][0 if e < 7 or e > 353 else 1 if e < 83 else 2 if e < 97 else 3 if e < 173 else 4 if e < 187 else 5 if e < 263 else 6 if e < 277 else 7]
def luna(a):
    t = time.time()
    if a:
        x = re.fullmatch(r"(\d{1,2})[/-](\d{1,2})(?:[/-](\d{4}))?", a[0]) or muori("scrivi una data così:  luna 24/12   oppure   luna 20/7/1969")
        try: t = time.mktime(time.strptime(f"{x[1]} {x[2]} {x[3] or time.localtime().tm_year} 22", "%d %m %Y %H"))
        except (ValueError, OverflowError): muori("questa data non esiste")
    c, r = shutil.get_terminal_size((90, 30)); e = elongazione(t); acc = (1 - math.cos(math.radians(e))) / 2; P = pianeta()
    if sys.stdout.isatty(): P.misura()
    h = max(9, min(21, r - 6, int((c - 38) / P.CELLA) if c >= 66 else int((c - 8) / P.CELLA))); L = disegna_luna(e, h, P.CELLA); piena, nuova = prossima(t, 180), prossima(t, 360 - 1e-6)
    dopo = sorted([(piena, "Luna piena"), (nuova, "Luna nuova")]); tra = lambda x: (lambda g: "oggi" if g < 1 else "domani" if g < 2 else f"fra {int(g)} giorni")((x - t) / 86400 + (time.localtime(t).tm_hour / 24))
    D = [col(CARTA, fase(e), True), col(GRIGIO, "stanotte" if not a else quando(t).split(",")[0]), "", barra(min(acc, 0.849), 24, (90, 110, 170), (255, 250, 230)), col(GRIGIO, f"illuminata al {acc * 100:.0f}%, {'cresce' if e < 180 else 'cala'}"), ""]
    for x, n in dopo: D += [col(CIELO, n) + col(GRIGIO, "  " + tra(x)), col(CARTA, quando(x)), ""]
    print()
    if c >= 66:
        su = max(0, (h - len(D)) // 2)
        for i in range(max(h, len(D))): print((L[i] if i < h else " " * largo(L[0])) + "   " + (D[i - su] if 0 <= i - su < len(D) else ""))
    else: print("\n".join(L + [""] + ["  " + x for x in D]))
    print(); return 0


# ══════════════ timer: conto alla rovescia, coi numeri grandi ══════════════
CIFRE = {"0": ["███", "█ █", "█ █", "█ █", "███"], "1": [" ██", "  █", "  █", "  █", "  █"], "2": ["███", "  █", "███", "█  ", "███"], "3": ["███", "  █", " ██", "  █", "███"], "4": ["█ █", "█ █", "███", "  █", "  █"], "5": ["███", "█  ", "███", "  █", "███"], "6": ["███", "█  ", "███", "█ █", "███"], "7": ["███", "  █", "  █", "  █", "  █"], "8": ["███", "█ █", "███", "█ █", "███"], "9": ["███", "█ █", "███", "  █", "███"], ":": [" ", "█", " ", "█", " "]}
def durata(s):
    """25 · 25m · 1h30m · 90s · 25:00 → secondi"""
    s = s.lower().strip()
    if re.fullmatch(r"\d+", s): return int(s) * 60
    if x := re.fullmatch(r"(?:(\d+):)?(\d+):(\d\d)", s): return int(x[1] or 0) * 3600 + int(x[2]) * 60 + int(x[3])
    x = re.fullmatch(r"(?:(\d+)h)?(?:(\d+)m(?:in)?)?(?:(\d+)s)?", s); return sum(int(v or 0) * k for v, k in zip(x.groups(), (3600, 60, 1))) if x and s else 0
def timer(a):
    if not a or a[0] in ("-h", "--help"): print(f"\n  {col(CIELO, 'timer 25')}  minuti     {col(CIELO, 'timer 1h30m')}     {col(CIELO, 'timer 90s la pasta')}\n"); return 2
    tot = durata(a[0]); 0 < tot <= 360000 or muori(f"non capisco «{a[0]}»: scrivi per esempio  timer 25   timer 1h30m   timer 90s"); nome = pulito(" ".join(a[1:])) or "Tempo scaduto"
    sys.stdout.isatty() and sys.stdin.isatty() or muori("il timer ha bisogno di un terminale"); fine = time.monotonic() + tot; fermo = 0.0
    with Schermo() as s:
        while True:
            ora = time.monotonic(); q = fermo or max(0, fine - ora); n = math.ceil(q); c, r = s.misura(); ore = n // 3600; t = (f"{ore}:" if ore else "") + f"{n % 3600 // 60:02}:{n % 60:02}"; k = 2 if c > 64 and r > 14 else 1; fatta = 1 - q / tot
            A, B = ((143, 211, 240), (61, 134, 255)) if n > 10 else ((255, 206, 120), (255, 110, 40)); num = []
            for y in range(5): num += ["  ".join("".join(ch * (2 * k) for ch in CIFRE[d][y]) for d in t)] * k
            W = max(map(len, num)); m = " " * max(0, (c - W) // 2); L = [m + col(mix(A, B, i / len(num)), x, True) for i, x in enumerate(num)]
            w = min(c - 8, 72); p = int((w - 1) * fatta); via = "".join(col(mix(CUPO, BLU, i / max(1, p)), "━") for i in range(p)) + col(ARA, "●") + col(CUPO, "╌" * (w - 1 - p)); z = " " * max(0, (c - w) // 2)
            tit = nome if a[1:] else ("In pausa" if fermo else "Manca"); piede = "spazio  " + ("riparti" if fermo else "pausa") + "      +  un minuto in più      q  esci"; meta = lambda x: " " * max(0, (c - largo(x)) // 2) + x
            corpo = [meta(col(GRIGIO, corto(tit, c - 4), True)), ""] + L + ["", "", z + via, "", meta(col(GRIGIO, piede))]; s.mostra([""] * max(0, (r - len(corpo)) // 2) + corpo)
            if q <= 0 and not fermo: break
            x = s.tasto(0.2 if fermo else max(0.02, min(0.25, q - math.floor(q) or 0.25)))
            if x in ("q", "esc"): return 1
            if x == " ": (fermo, fine) = (0.0, time.monotonic() + fermo) if fermo else (q, fine)
            if x == "+": tot += 60; fine += 60; fermo = fermo + 60 if fermo else 0.0
        for c in (["notify-send", "-a", "Timer", "-i", "orbita-terminale", nome, f"Sono passati {a[0] if not a[0].isdigit() else a[0] + ' minuti'}."], ["orbita-suono", "notifica"]):
            try: subprocess.Popen(c, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
            except OSError: pass
        s.scrivi("\a"); s.tasto(6)
    fatto(nome); return 0


# ══════════════ dafare: la stessa lista del widget sulla scrivania ══════════════
def dafare(a):
    p = os.path.join(os.environ.get("XDG_CONFIG_HOME") or HOME + "/.config", "orbita", "dafare.json")
    try: L = [{"testo": str(x.get("testo", "")), "fatto": bool(x.get("fatto"))} for x in json.loads(leggi(p) or "[]")]
    except (ValueError, AttributeError): muori(f"la lista è rovinata e non la tocco: {breve(p)}")
    def salva():
        os.makedirs(os.path.dirname(p), exist_ok=True)
        with open(p + "~", "w", encoding="utf-8") as f: json.dump(L, f, ensure_ascii=False, indent=1)
        os.replace(p + "~", p)
    if a[:1] and a[0] in ("fatto", "togli") and len(a) == 2 and a[1].isdigit():
        i = int(a[1]) - 1; 0 <= i < len(L) or muori(f"non c'è una cosa numero {a[1]}")
        if a[0] == "fatto": L[i]["fatto"] = not L[i]["fatto"]
        else: L.pop(i)
        salva()
    elif a == ["pulisci"]: L = [x for x in L if not x["fatto"]]; salva()
    elif a: L.insert(0, {"testo": " ".join(a)[:120], "fatto": False}); salva()
    n = sum(not x["fatto"] for x in L); print("\n  " + col(ARA, "●") + col(BLU, "━━ ") + col(CARTA, "Da fare", True) + col(GRIGIO, f"   {'niente, che vita' if not L else 'tutto finito' if not n else f'{n} di {len(L)}'}") + "\n")
    for i, x in enumerate(L, 1): print(f"  {col(GRIGIO, f'{i:>2}')}  " + (col(VERDE, "✓ ") + col(GRIGIO, pulito(x["testo"])) if x["fatto"] else col(CIELO, "○ ") + col(CARTA, pulito(x["testo"]))))
    print(("\n" if L else "") + col(GRIGIO, "  dafare compra il pane    dafare fatto 1    dafare togli 1    dafare pulisci") + "\n"); return 0


# ══════════════ estrai e comprimi: archivi senza ricordarsi le opzioni ══════════════
def libero(p, est=""):
    """un nome che non c'è ancora: niente si sovrascrive mai"""
    if not os.path.lexists(p + est): return p + est
    n = 2
    while os.path.lexists(f"{p} {n}{est}"): n += 1
    return f"{p} {n}{est}"
FINALI = (".tar.gz", ".tar.xz", ".tar.bz2", ".tar.zst", ".tgz", ".txz", ".tbz2", ".zip", ".7z", ".rar", ".tar", ".deb", ".iso", ".jar", ".gz", ".xz", ".bz2")
def estrai(a):
    if not a: print(f"\n  {col(CIELO, 'estrai archivio.zip')}   {col(GRIGIO, 'zip, tar, 7z, rar, iso, deb… in una cartella nuova qui accanto')}\n"); return 2
    for f in a:
        os.path.isfile(f) or muori(f"non trovo {f}"); nome = os.path.basename(f); est = next((x for x in FINALI if nome.lower().endswith(x)), ""); base = nome[:len(nome) - len(est)] if est else nome + " estratto"
        dove = libero(base or "archivio"); tmp = libero("." + dove + ".estrazione"); os.mkdir(tmp, 0o700)
        try:
            if tarfile.is_tarfile(f):
                with tarfile.open(f) as t: t.extractall(tmp, filter="data")                         # filter=data: niente file fuori dalla cartella né dispositivi
            elif zipfile.is_zipfile(f) and not any(i.flag_bits & 1 for i in zipfile.ZipFile(f).infolist()):
                with zipfile.ZipFile(f) as z: z.extractall(tmp)
            else:
                z7 = shutil.which("7z") or shutil.which("7zz") or muori("per questo archivio serve 7zip:  sudo apt install 7zip")
                if subprocess.run([z7, "x", "-y", "-bso0", "-bsp0", "-o" + tmp, "--", f]).returncode: raise OSError("l'archivio è rovinato o la password è sbagliata")
            cose = os.listdir(tmp)
            if len(cose) == 1 and os.path.isdir(os.path.join(tmp, cose[0])) and not os.path.islink(os.path.join(tmp, cose[0])): dove = libero(cose[0]); os.rename(os.path.join(tmp, cose[0]), dove); os.rmdir(tmp)      # una cartella sola: niente scatole cinesi
            else: os.chmod(tmp, 0o755); os.rename(tmp, dove)
        except (OSError, tarfile.TarError, zipfile.BadZipFile, EOFError, RuntimeError) as e: shutil.rmtree(tmp, ignore_errors=True); muori(f"{nome}: {e}")
        except (SystemExit, KeyboardInterrupt): shutil.rmtree(tmp, ignore_errors=True); raise
        n = sum(len(x[2]) for x in os.walk(dove)); fatto(f"{pulito(nome)} → {col(CIELO, pulito(dove) + '/')}", f"{n} file" if n != 1 else "un file")
    return 0
def comprimi(a):
    out = a[-1] if len(a) > 1 and a[-1].lower().endswith((".zip", ".tar.gz", ".tgz", ".tar.xz", ".7z")) and not os.path.exists(a[-1]) else None; cose = [x.rstrip("/") or "/" for x in (a[:-1] if out else a)]
    if not cose: print(f"\n  {col(CIELO, 'comprimi cartella')}   {col(GRIGIO, 'ne fa uno .zip; per un altro tipo:  comprimi cartella nome.tar.gz')}\n"); return 2
    for x in cose: os.path.lexists(x) or muori(f"non trovo {x}")
    if len({os.path.basename(os.path.abspath(x)) for x in cose}) < len(cose): muori("due cose hanno lo stesso nome: una coprirebbe l'altra")
    if not out: out = libero(os.path.basename(os.path.abspath(cose[0])) if len(cose) == 1 else "archivio", ".zip")
    tmp = libero(os.path.join(os.path.dirname(out) or ".", "." + os.path.basename(out) + ".parte")); prima = 0
    def file():
        for x in cose:
            su = os.path.dirname(os.path.abspath(x))
            if os.path.isdir(x) and not os.path.islink(x):
                for d, dd, ff in os.walk(x):
                    for f in ff + ([] if ff or dd else [""]): p = os.path.join(d, f); yield p, os.path.relpath(os.path.abspath(p), su)
            else: yield x, os.path.basename(x)
    try:
        if out.lower().endswith(".zip"):
            with zipfile.ZipFile(tmp, "w", zipfile.ZIP_DEFLATED, strict_timestamps=False) as z:
                for p, n in file():
                    if os.path.abspath(p) == os.path.abspath(tmp) or not (os.path.isfile(p) or os.path.isdir(p)): continue
                    prima += os.path.getsize(p) if os.path.isfile(p) else 0; z.write(p, n)
        elif out.lower().endswith(".7z"):
            z7 = shutil.which("7z") or shutil.which("7zz") or muori("serve 7zip:  sudo apt install 7zip")
            if subprocess.run([z7, "a", "-t7z", "-bso0", "-bsp0", "--", tmp, *cose]).returncode: raise OSError("7zip non ci è riuscito")
        else:
            with tarfile.open(tmp, "w:xz" if out.endswith("xz") else "w:gz") as t:
                for x in cose: t.add(x, os.path.basename(os.path.abspath(x)), filter=lambda i: None if i.name.endswith(os.path.basename(tmp)) else i)
        prima = prima or sum(os.path.getsize(p) for p, _ in file() if os.path.isfile(p)); os.link(tmp, out) if hasattr(os, "link") else os.rename(tmp, out); os.path.exists(tmp) and os.unlink(tmp)      # link: se il nome è comparso nel frattempo si ferma invece di coprirlo
    except (OSError, ValueError) as e:
        if os.path.exists(tmp): os.unlink(tmp)
        muori(e)
    except KeyboardInterrupt: os.path.exists(tmp) and os.unlink(tmp); raise
    n = os.path.getsize(out); fatto(f"{col(CIELO, pulito(out))}  {peso(n)}", f"da {peso(prima)}: {max(0, 1 - n / prima) * 100:.0f}% in meno" if prima > n else ""); return 0


# ══════════════ orbita: tutti i comandi, da scegliere ══════════════
MENU = [("Da guardare", ARA, [("pianeta", "", "il sistema solare a tutto schermo, da girare con le frecce"), ("luna", "", "la luna di stanotte, e quando sarà piena"), ("cruscotto", "", "processore, memoria, rete e programmi dal vivo"), ("spazio", "", "cosa occupa il disco, a riquadri")]),
        ("Ogni giorno", CIELO, [("timer", "25", "un conto alla rovescia con i numeri grandi"), ("dafare", "", "la lista del widget: leggi, aggiungi, spunta"), ("cerca", "parola", "trova una parola dentro ai file e aprili nel punto giusto"), ("estrai", "archivio.zip", "apre qualunque archivio, in una cartella nuova"), ("comprimi", "cartella", "ne fa un archivio"), ("installa", "nome", "installa un'app"), ("z", "cartella", "salta a una cartella dove vai spesso")]),
        ("Programmare", VERDE, [("p", "", "scegli un progetto ed entraci"), ("bottega", "", "il progetto in cui sei: avvia, prova, apri"), ("bottega nuovo", "web nome", "un progetto pronto da usare"), ("bottega porte", "", "chi ascolta sulle porte, e da quale cartella"), ("bottega attrezzi", "", "linguaggi e strumenti da installare"), ("lazygit", "", "git a tutto schermo (anche Ctrl+G)")])]
# il menu per chi non usa l'italiano
INGLESE = dict(l.split("|") for l in """Da guardare|To look at
Ogni giorno|Every day
Programmare|Coding
Sicurezza|Security
parola|word
archivio.zip|archive.zip
cartella|folder
nome|name
web nome|web name
il sistema solare a tutto schermo, da girare con le frecce|the solar system in full screen, travel with the arrow keys
la luna di stanotte, e quando sarà piena|tonight's moon, and when it will be full
processore, memoria, rete e programmi dal vivo|processor, memory, network and programs, live
cosa occupa il disco, a riquadri|what is filling the disk, as blocks
un conto alla rovescia con i numeri grandi|a countdown with big numbers
la lista del widget: leggi, aggiungi, spunta|the widget's to-do list: read, add, tick
trova una parola dentro ai file e aprili nel punto giusto|finds a word inside files and opens them at that point
apre qualunque archivio, in una cartella nuova|opens any archive, into a new folder
ne fa un archivio|makes an archive of it
installa un'app|installs an app
salta a una cartella dove vai spesso|jumps to a folder you use often
scegli un progetto ed entraci|choose a project and go into it
il progetto in cui sei: avvia, prova, apri|the project you are in: start, test, open
un progetto pronto da usare|a project ready to use
chi ascolta sulle porte, e da quale cartella|who is listening on the ports, and from which folder
linguaggi e strumenti da installare|languages and tools to install
git a tutto schermo (anche Ctrl+G)|git in full screen (also Ctrl+G)
come sta la sicurezza, con un voto e come sistemarla|how safe this computer is, with a score and what to fix
quali programmi stanno parlando con internet, e con chi|which programs are talking to the Internet, and to whom
il Wi-Fi è sicuro? il router è quello vero? chi altro c'è?|is the Wi-Fi safe? is the router the real one? who else is here?
un file o un link prima di aprirlo: virus, trucchi, siti finti|a file or a link before you open it: viruses, tricks, fake sites
prova un programma senza internet e senza i tuoi file|tries a program without Internet and without your files
ti dice se qualcosa è cambiato di nascosto nel sistema|tells you if something changed in the system behind your back
trova password e chiavi lasciate in chiaro nei tuoi file|finds passwords and keys left readable in your files
è forte? è già stata rubata? O te ne crea una nuova|is it strong? has it leaked? Or makes you a new one
chiude un file o una cartella con una password|locks a file or a folder with a password
lo riapre|opens it again
toglie da foto e documenti posizione, autore e date|removes location, author and dates from photos and documents
elimina un file per sempre, senza cestino|deletes a file for good, without the bin
stacca la rete, svuota gli appunti e blocca lo schermo|cuts the network, empties the clipboard and locks the screen
come è protetto un sito, con un voto e cosa sistemare|how well a website is protected, with a score and what to fix
quali porte ha aperte un tuo dispositivo in casa|which ports one of your own devices has open
i siti con cui parla il computer, mentre succede|the sites this computer talks to, as it happens
guarda dentro un file sospetto senza eseguirlo|looks inside a suspicious file without running it
programmi installati con falle conosciute|installed programs with known flaws
accessi, password sbagliate, blocchi, chiavette collegate|logins, wrong passwords, locks, USB sticks
scrivi per cercare|type to search
    Nessun comando così.|    No command like that.
  ↑ ↓  scegli      invio  lo prepara sulla riga di comando      esc  esci|  ↑ ↓  choose      enter  puts it on the command line      esc  quit""".split("\n"))
def _italiano():
    try:
        with open(os.path.join(os.environ.get("XDG_CONFIG_HOME") or os.path.expanduser("~/.config"), "orbita/lingua"), encoding="utf-8") as f: c = f.read().strip()
    except OSError: c = (os.environ.get("LANG") or "C").split(".")[0]
    return c.split("_")[0] in ("it", "C", "POSIX", "")
def T(x): return x if _it else INGLESE.get(x, x)
_it = _italiano()
def voci():
    M = [list(x) for x in MENU]; nomi = {"p", "z", "cerca"}
    try:
        f = next(x for x in ("/usr/lib/orbita/scudo/scudo.py", os.path.join(os.path.dirname(os.path.realpath(__file__)), "scudo/scudo.py")) if os.path.exists(x)); import ast
        for n in ast.parse(leggi(f)).body:
            if isinstance(n, ast.Assign) and getattr(n.targets[0], "id", "") == "CMDS": M.append(["Sicurezza", (195, 166, 255), [(e.elts[0].value, " ".join(e.elts[3].value.split(" · ")[0].split()[1:]) if isinstance(e.elts[3], ast.Constant) else "", e.elts[2].value) for e in n.value.elts if isinstance(e.elts[2], ast.Constant)]])
    except (StopIteration, SyntaxError, AttributeError, IndexError): pass
    return [(g, c, [v for v in L if v[0].split()[0] in nomi or not sys.platform.startswith("linux") or shutil.which(v[0].split()[0])]) for g, c, L in M]
def orbita(a):
    V = voci()
    if not (a == ["--scegli"] or not a and sys.stdout.isatty() and sys.stdin.isatty()):
        for g, c, L in V:
            print("\n  " + col(c, "●") + " " + col(CARTA, T(g), True))
            for n, e, d in L: print("    " + col(CIELO, riempi(n, 17)) + col(GRIGIO, T(d)))
        print(); return 0
    testo, scelto, su = "", 0, 0
    with Schermo() as s:
        while True:
            c, r = s.misura(); parole = testo.lower().split(); L = [(g, k, v) for g, k, x in V for v in x if all(p in f"{v[0]} {v[2]} {g} {T(v[2])} {T(g)}".lower() for p in parole)]; scelto = max(0, min(scelto, len(L) - 1)); righe, dove, prima = [], 0, None
            w = min(c - 4, 92)
            for i, (g, k, (n, e, d)) in enumerate(L):
                e, d = T(e), T(d)
                if g != prima: righe += ([""] if prima else []) + ["  " + col(k, "●") + " " + col(CARTA, T(g), True)]; prima = g
                if i == scelto: dove = len(righe); righe.append("  " + col((255, 255, 255), riempi("  ❯ " + riempi(corto(n + ("  " + e if e else ""), 26), 28) + corto(d, w - 34), w), True, (36, 88, 214)))
                else: righe.append("      " + col(CIELO, riempi(n, 17)) + col(mix(GRIGIO, NOTTE, 0.25), riempi(corto(e, 10), 11)) + col(GRIGIO, corto(d, w - 34)))
            H = r - 5; su = 0 if len(righe) <= H else max(0, min(len(righe) - H, su if su + 1 <= dove < su + H - 1 else dove - H // 2))
            s.mostra(["", "  " + col(ARA, "●") + col(BLU, "━━ ") + col(CARTA, "Orbita", True) + "   " + (col(CARTA, testo) if testo else col(mix(GRIGIO, NOTTE, 0.3), T("scrivi per cercare"))) + col(ARA, "▏"), ""] + (righe[su:su + H] or [col(GRIGIO, T("    Nessun comando così."))]) + [""] * max(0, H - len(righe[su:su + H]) - (not righe)) + [col(GRIGIO, T("  ↑ ↓  scegli      invio  lo prepara sulla riga di comando      esc  esci"))])
            k = s.tasto(3600)
            if k == "esc": return 1
            if k in ("su", "giu"): scelto = (scelto + (1 if k == "giu" else -1)) % max(1, len(L))
            elif k == "indietro": testo = testo[:-1]; scelto = 0
            elif k == "invio" and L: n, e, _ = L[scelto][2]; break
            elif len(k) == 1 and k.isprintable(): testo += k; scelto = 0
    print(n + (" " if e else "") if a else f"\n  {col(CIELO, (n + ' ' + e).strip())}\n"); return 0


AIUTO = {"cruscotto": "cruscotto   processore, memoria, rete e programmi dal vivo", "spazio": "spazio [cartella]   cosa occupa il disco, a riquadri", "luna": "luna [giorno/mese[/anno]]   la luna di stanotte, o di un altro giorno", "dafare": "dafare [cosa]   dafare fatto N   dafare togli N   dafare pulisci", "orbita": "orbita   tutti i comandi, da scegliere (anche Ctrl+O)"}
def main():
    n = os.path.basename(sys.argv[0]); a = sys.argv[1:]
    if n.startswith("attrezzi"): n = a.pop(0) if a else "orbita"
    if a[:1] in (["-h"], ["--help"]) and n in AIUTO: print(f"\n  {AIUTO[n]}\n"); return 0
    f = {"cruscotto": cruscotto, "spazio": spazio, "luna": luna, "timer": timer, "dafare": dafare, "estrai": estrai, "comprimi": comprimi, "orbita": orbita}.get(n) or muori(f"non conosco {n}")
    try: return f(a)
    except KeyboardInterrupt: return 130
    except BrokenPipeError: os.dup2(os.open(os.devnull, os.O_WRONLY), 1); return 0


if __name__ == "__main__": sys.exit(main())
