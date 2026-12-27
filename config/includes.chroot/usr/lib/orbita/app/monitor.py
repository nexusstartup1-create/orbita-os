"""Il Monitor: cosa sta facendo il computer. Tutto da /proc e /sys, un'occhiata al secondo solo mentre la finestra si vede."""
import collections, glob, os, pwd, re, shutil, signal, time
from PySide6.QtCore import Property, QObject, QTimer, Signal, Slot
from PySide6.QtGui import QIcon

TIC = os.sysconf("SC_CLK_TCK"); PAG = os.sysconf("SC_PAGE_SIZE"); QUANTI = 60; IO = os.getuid()


def read(p):
    try:
        with open(p, errors="replace") as f: return f.read()
    except OSError: return ""


def num(p):
    try: return int(read(p).split()[0])
    except (ValueError, IndexError): return None


def processore(t):
    """/proc/stat → [(occupato, totale)] per tutto e per ogni nucleo"""
    out = []
    for l in t.splitlines():
        if re.match(r"cpu\d* ", l): v = [int(x) for x in l.split()[1:9]]; f = v[3] + v[4]; out.append((sum(v) - f, sum(v)))
    return out


def quota(a, b): return max(0.0, min(1.0, (b[0] - a[0]) / (b[1] - a[1]))) if b[1] > a[1] else 0.0


def memoria(t):
    m = {k: int(v) * 1024 for k, v in re.findall(r"^(\w+):\s+(\d+)", t, re.M)}; return m.get("MemTotal", 0), m.get("MemTotal", 0) - m.get("MemAvailable", 0), m.get("SwapTotal", 0) - m.get("SwapFree", 0)


def rete(t): return [sum(x) for x in zip((0, 0), *[(int(l.split(":")[1].split()[0]), int(l.split(":")[1].split()[8])) for l in t.splitlines()[2:] if not re.match(r"\s*(lo|docker|br-|veth|virbr|tun|wg)", l)])]


def dischi(t): return [512 * sum(x) for x in zip((0, 0), *[(int(l.split()[5]), int(l.split()[9])) for l in t.splitlines() if re.fullmatch(r"sd[a-z]+|nvme\d+n\d+|vd[a-z]+|mmcblk\d+", l.split()[2])])]


def gradi():
    """la temperatura del processore e della scheda video"""
    r = {}
    for d in glob.glob("/sys/class/hwmon/hwmon*"):
        n = read(d + "/name").strip(); v = [x for x in map(num, glob.glob(d + "/temp*_input")) if x and 1000 < x < 130000]
        if v and n in ("coretemp", "k10temp", "zenpower", "cpu_thermal", "applesmc"): r.setdefault("cpu", 0); r["cpu"] = max(r["cpu"], max(v) / 1000) if n != "applesmc" or not r["cpu"] else r["cpu"]
        elif v and n in ("amdgpu", "nouveau", "radeon", "i915"): r["gpu"] = v[0] / 1000
    return r


def scheda():
    for d in sorted(glob.glob("/sys/class/drm/card?/device")):
        u = num(d + "/gpu_busy_percent")
        if u is not None: return {"uso": u / 100, "mem": num(d + "/mem_info_vram_used") or 0, "tot": num(d + "/mem_info_vram_total") or 0}
    return None


# i nomi veri dietro i comandi
CAPI = {"qs": ("Orbita", "orbita-logo"), "quickshell": ("Orbita", "orbita-logo"), "Hyprland": ("Finestre", "orbita-logo"), "hyprland": ("Finestre", "orbita-logo"), "kitty": ("Terminale", "orbita-terminale"), "foot": ("Terminale", "orbita-terminale"), "cometa": ("Cometa", "cometa"), "QtWebEngineProcess": ("Cometa", "cometa"),
        "pipewire": ("Audio", ""), "wireplumber": ("Audio", ""), "llama-server": ("Astro", "orbita-logo"), "orbita-astro": ("Astro", "orbita-logo"), "soffice.bin": ("Documenti", "orbita-scrivi")}
VITALI = {"Hyprland", "hyprland", "qs", "quickshell", "systemd", "dbus-daemon", "dbus-broker", "pipewire", "wireplumber"}


def chi(pid, comm):
    """→ (chiave, nome, icona) dell'app a cui appartiene un processo"""
    c = read(f"/proc/{pid}/cmdline").split("\0"); tutto = " ".join(c)
    m = re.search(r"orbita-app\.py\0?\s*(\w+)", tutto)
    if m: return ("orbita-" + m[1], m[1].capitalize(), "orbita-" + m[1])
    m = re.search(r"app-flatpak-([\w.-]+?)-\d+\.scope", read(f"/proc/{pid}/cgroup"))
    if m: return (m[1], m[1].split(".")[-1], m[1])
    b = os.path.basename(c[0]) if c and c[0] else comm
    if re.match(r"python3?|sh|bash|perl|node", b): b = next((os.path.basename(x) for x in c[1:] if x and not x.startswith("-")), b)
    for k in (comm, b):
        if k in CAPI: return (CAPI[k][0], *CAPI[k])
    return (b, b, b)


class Monitor(QObject):
    letto = Signal()

    def __init__(self):
        super().__init__(); self._d = {}; self._app = []; self._pr = {}; self._chi = {}; self._cpu = processore(read("/proc/stat")); self._net = rete(read("/proc/net/dev")); self._dis = dischi(read("/proc/diskstats")); self._t = time.monotonic(); self._ord = "cpu"
        self._st = {k: collections.deque([0.0] * QUANTI, QUANTI) for k in ("cpu", "mem", "gpu", "giu", "su", "leggi", "scrivi")}
        self._mod = (re.findall(r"model name\s*:\s*(.+)", read("/proc/cpuinfo")) or [""])[0]; self._mod = re.sub(r"\(R\)|\(TM\)|CPU|@.*|\d+-Core Processor|Processor", "", self._mod); self._mod = " ".join(self._mod.split())
        self._processi(1); self.timer = QTimer(self, interval=1000); self.timer.timeout.connect(self.leggi); self.timer.start()

    def _processi(self, dt):
        gr = {}; nuovi = {}; n = max(1, len(self._cpu) - 1)
        for p in os.listdir("/proc"):
            if not p.isdigit(): continue
            s = read(f"/proc/{p}/stat")
            if not s: continue
            comm = s[s.index("(") + 1:s.rindex(")")]; f = s[s.rindex(")") + 2:].split(); t = int(f[11]) + int(f[12]); nato = f[19]; res = int(f[21]) * PAG
            if not res: continue                                # un filo del nucleo
            k = (p, nato); nuovi[k] = t
            if k not in self._chi:
                try: u = os.stat("/proc/" + p).st_uid
                except OSError: continue
                c, nome, ic = chi(p, comm) if u == IO else ("Sistema", "Sistema", "orbita-logo")
                self._chi[k] = (c, nome, ic if ic and QIcon.hasThemeIcon(ic) else "", u, comm)
            c, nome, ic, u, comm = self._chi[k]; q = max(0, t - self._pr.get(k, t)) / TIC / max(.2, dt) / n
            g = gr.setdefault(c, {"id": c, "nome": nome, "icona": ic, "cpu": 0.0, "mem": 0, "quanti": 0, "pid": [], "mio": True}); g["cpu"] += q; g["mem"] += max(0, res - int((read(f"/proc/{p}/statm").split() + ["0"] * 3)[2]) * PAG); g["quanti"] += 1; g["pid"].append(f"{p}:{nato}")
            if u != IO or comm in VITALI: g["mio"] = False
        self._pr = nuovi; self._chi = {k: v for k, v in self._chi.items() if k in nuovi}
        self._app = list(gr.values())

    @Slot()
    def leggi(self):
        ora = time.monotonic(); dt = ora - self._t; self._t = ora; c = processore(read("/proc/stat")); usi = [quota(a, b) for a, b in zip(self._cpu, c)]; self._cpu = c
        tot, usata, scambio = memoria(read("/proc/meminfo")); n = rete(read("/proc/net/dev")); d = dischi(read("/proc/diskstats")); g = scheda()
        v = lambda a, b: max(0.0, (b - a) / max(.2, dt))
        x = {"giu": v(self._net[0], n[0]), "su": v(self._net[1], n[1]), "leggi": v(self._dis[0], d[0]), "scrivi": v(self._dis[1], d[1]), "cpu": usi[0] if usi else 0, "mem": usata / tot if tot else 0, "gpu": g["uso"] if g else 0}
        self._net, self._dis = n, d; [self._st[k].append(x[k]) for k in x]; self._processi(dt); du = shutil.disk_usage("/")
        self._d = {**x, "nuclei": usi[1:], "modello": self._mod, "memUsata": usata, "memTot": tot, "scambio": scambio, "scheda": g or {}, "gradi": gradi(), "disco": du.used, "discoTot": du.total, "acceso": int(float((read("/proc/uptime") or "0").split()[0]))}
        self.letto.emit()

    ora = Property("QVariantMap", lambda s: s._d, notify=letto)
    storia = Property("QVariantMap", lambda s: {k: list(v) for k, v in s._st.items()}, notify=letto)
    app = Property("QVariantList", lambda s: sorted(s._app, key=lambda a: (-round(a[s._ord], 3), -a["mem"]))[:40], notify=letto)

    @Slot(str)
    def ordina(self, k):
        if k in ("cpu", "mem"): self._ord = k; self.letto.emit()

    @Slot(bool)
    def guarda(self, si): self.timer.start() if si else self.timer.stop()

    @Slot(str, bool, result=bool)
    def termina(self, i, forte):
        """chiude un'app dell'utente; mai i pezzi che tengono in piedi la scrivania. Il numero vale solo se è ancora lo stesso processo"""
        a = next((x for x in self._app if x["id"] == i and x["mio"]), None)
        if not a: return False
        for x in a["pid"]:
            p, nato = x.split(":"); s = read(f"/proc/{p}/stat")
            if not s or s[s.rindex(")") + 2:].split()[19] != nato or int(p) == os.getpid() and not forte: continue
            try:
                if os.stat("/proc/" + p).st_uid == IO: os.kill(int(p), signal.SIGKILL if forte else signal.SIGTERM)
            except OSError: pass
        return True
