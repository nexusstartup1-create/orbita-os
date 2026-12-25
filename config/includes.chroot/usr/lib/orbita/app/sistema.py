"""Quello che serve all'app Impostazioni: legge e cambia rete, Bluetooth, audio, schermi, tastiera, utente e ora.
Le letture e i cambi girano in sottofondo; il QML riceve loaded(pagina, dati) e done(pagina, messaggio)."""
import json, os, pty, re, select, shutil, signal, subprocess, threading, time
try: from lingua import T
except ImportError: T = lambda k, *a: k

from PySide6.QtCore import QFileSystemWatcher, QObject, Signal, Slot

HOME = os.path.expanduser("~")
CONF = os.path.join(HOME, ".config", "orbita")
STORE = os.path.join(CONF, "impostazioni.json")                      # scelte di schermi, tastiera e mouse
HYPR = os.path.join(HOME, ".config", "hypr", "impostazioni.conf")    # le stesse, per Hyprland (lo scrive write_hypr)
ENV = dict(os.environ, LC_ALL="C.UTF-8")


def sh(*cmd, t=15, inp=None):
    """(esito, uscita, errori): non solleva mai"""
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=t, env=ENV, input=inp, stdin=None if inp is not None else subprocess.DEVNULL)
        return r.returncode, r.stdout, r.stderr
    except subprocess.TimeoutExpired:
        return 124, "", "tempo scaduto"
    except OSError as x:
        return 127, "", str(x)


def js(text, d):
    try: return json.loads(text)
    except ValueError: return d


def read(p, d=""):
    try:
        with open(p, encoding="utf-8", errors="replace") as f: return f.read().strip("\0\n ")
    except OSError: return d


def write(p, t):
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + ".nuovo", "w", encoding="utf-8") as f: f.write(t)
    os.replace(p + ".nuovo", p)


# ── rete ──
def fields(line):
    """riga di nmcli -t: i due punti dentro i nomi sono scritti \\:"""
    return [re.sub(r"\\(.)", r"\1", x) for x in re.findall(r"((?:\\.|[^:\\])*):", line + ":")]


def wifi_list(text, saved):
    best = {}
    for l in text.splitlines():
        f = fields(l)
        if len(f) < 4 or not f[1]: continue
        n = {"ssid": f[1], "signal": int(f[2] or 0), "secure": f[3] not in ("", "--"), "firm": "802.1X" in f[3], "active": f[0] == "*", "saved": f[1] in saved}
        o = best.get(f[1])
        if not o or (n["active"], n["signal"]) > (o["active"], o["signal"]): best[f[1]] = n
    return sorted(best.values(), key=lambda n: (not n["active"], -n["signal"]))


def saved_wifi():
    out = {}
    for l in sh("nmcli", "-t", "-f", "NAME,UUID,TYPE", "con", "show")[1].splitlines():
        f = fields(l)
        if len(f) == 3 and f[2] == "802-11-wireless":
            out[sh("nmcli", "-g", "802-11-wireless.ssid", "con", "show", f[1])[1].strip().replace("\\:", ":") or f[0]] = f[1]
    return out


def p_lingua(): return {}


def a_lingua(what, *a):
    if what == "scegli" and re.fullmatch(r"[a-z]{2,3}(_[A-Za-z]+)?", str(a[0])):
        c, _, e = sh("orbita-lingua", a[0]); return "" if c == 0 else e.strip()[:200] or T("Non è riuscito")


def p_rete(scan=False):
    dev = [fields(l) for l in sh("nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "dev")[1].splitlines()]
    wired = next((d for d in dev if len(d) > 3 and d[1] == "ethernet" and d[2] == "connected"), None)
    on = "enabled" in sh("nmcli", "radio", "wifi")[1]
    r = {"wifi": any(len(d) > 1 and d[1] == "wifi" for d in dev), "on": on, "wired": wired[3] if wired else "", "nets": [], "ip": ""}
    if r["wifi"] and on:
        r["nets"] = wifi_list(sh("nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list", "--rescan", "yes" if scan else "no", t=25)[1], saved_wifi())
    m = re.search(r"\bsrc (\S+)", sh("ip", "-4", "route", "get", "1.1.1.1")[1]); r["ip"] = m[1] if m else ""
    return r


def a_rete(what, *a):
    if what == "radio": sh("nmcli", "radio", "wifi", "on" if a[0] else "off"); time.sleep(1.5 if a[0] else .3)
    elif what == "scan": pass
    elif what == "connect":
        ssid, pw = a; had = saved_wifi()
        if ssid in had and not pw: c, _, e = sh("nmcli", "con", "up", "uuid", had[ssid], t=45)
        else: c, _, e = sh("nmcli", "dev", "wifi", "connect", ssid, *(["password", pw] if pw else []), t=45)
        if c:
            if ssid not in had and (u := saved_wifi().get(ssid)): sh("nmcli", "con", "delete", "uuid", u)    # niente reti salvate con la password sbagliata
            return "La password non è giusta, riprova." if re.search("ecret|assword|802-11-wireless-security", e) else T("Non riesco a collegarmi a «%1». Prova ad avvicinarti e riprova.", ssid)
    elif what == "off": sh("nmcli", "con", "down", "uuid", saved_wifi().get(a[0], ""), t=20)
    elif what == "forget": sh("nmcli", "con", "delete", "uuid", saved_wifi().get(a[0], ""), t=20)


# ── Bluetooth ──
MAC = re.compile(r"^(?:[0-9A-F]{2}:){5}[0-9A-F]{2}$")


def bt_list(text): return dict(m.groups() for m in re.finditer(r"^Device ((?:[0-9A-F]{2}:){5}[0-9A-F]{2}) (.+)$", text, re.M))


def p_bluetooth(*_):
    show = sh("bluetoothctl", "show", t=6)[1]
    r = {"has": "Powered:" in show, "on": "Powered: yes" in show, "mine": [], "near": []}
    if not r["on"]: return r
    paired, live = bt_list(sh("bluetoothctl", "devices", "Paired", t=6)[1]), bt_list(sh("bluetoothctl", "devices", "Connected", t=6)[1])
    for m, n in paired.items():
        i = sh("bluetoothctl", "info", m, t=6)[1]; b = re.search(r"Battery Percentage: \S+ \((\d+)\)", i); k = re.search(r"Icon: (\S+)", i)
        r["mine"].append({"mac": m, "name": n, "live": m in live, "battery": int(b[1]) if b else -1, "icon": k[1] if k else ""})
    for m, n in bt_list(sh("bluetoothctl", "devices", t=6)[1]).items():
        if m not in paired and n.replace("-", ":").upper() != m: r["near"].append({"mac": m, "name": n})
    r["mine"].sort(key=lambda d: (not d["live"], d["name"].lower())); r["near"] = r["near"][:14]
    return r


def a_bluetooth(what, *a):
    if what == "power":
        if a[0]: sh("rfkill", "unblock", "bluetooth")
        c, o, e = sh("bluetoothctl", "power", "on" if a[0] else "off", t=8); time.sleep(.6)
        return "Il Bluetooth non si accende." if c and a[0] else ""
    if what == "scan": sh("bluetoothctl", "--timeout", "9", "scan", "on", t=14); return
    m = a[0]
    if not MAC.match(m): return
    if what == "pair":
        c, o, e = sh("bluetoothctl", "--agent", "NoInputNoOutput", "--timeout", "25", "pair", m, t=32)
        if "Paired: yes" not in sh("bluetoothctl", "info", m, t=6)[1]: return "Non riesco ad abbinarlo. Mettilo in modalità abbinamento e riprova; se chiede un codice usa «Altri modi»."
        sh("bluetoothctl", "trust", m, t=6); what = "connect"
    if what == "connect":
        sh("bluetoothctl", "connect", m, t=20)
        if "Connected: yes" not in sh("bluetoothctl", "info", m, t=6)[1]: return "Non risponde. Controlla che sia acceso e vicino."
    elif what == "disconnect": sh("bluetoothctl", "disconnect", m, t=12)
    elif what == "remove": sh("bluetoothctl", "remove", m, t=8)


# ── audio (PipeWire) ──
def audio(dump):
    """uscite e ingressi da pw-dump"""
    name, out = {}, {"out": [], "in": []}
    for o in dump:
        if o.get("type") == "PipeWire:Interface:Metadata" and (o.get("props") or {}).get("metadata.name") == "default":
            for m in o.get("metadata") or []:
                if m.get("key") in ("default.audio.sink", "default.audio.source") and isinstance(m.get("value"), dict): name[m["key"][14:]] = m["value"].get("name")
    for o in dump:
        i = o.get("info") or {}; p = i.get("props") or {}; k = {"Audio/Sink": "out", "Audio/Source": "in"}.get(p.get("media.class"))
        if not k: continue
        v = next((x for x in (i.get("params") or {}).get("Props") or [] if "channelVolumes" in x or "volume" in x), {}); ch = v.get("channelVolumes") or [v.get("volume", 1)]
        out[k].append({"id": o["id"], "name": p.get("node.description") or p.get("node.nick") or p.get("node.name", ""), "on": p.get("node.name") == name.get("sink" if k == "out" else "source"),
                       "vol": round(max(ch, default=0) ** (1 / 3), 2), "mute": bool(v.get("mute"))})
    return out


def p_audio(*_): return audio(js(sh("pw-dump", t=8)[1], []))


def a_audio(what, *a):
    i = str(int(a[0]))
    if what == "use": sh("wpctl", "set-default", i); time.sleep(.3)
    elif what == "vol": sh("wpctl", "set-volume", i, f"{min(1, max(0, float(a[1]))):.2f}"); return None
    elif what == "mute": sh("wpctl", "set-mute", i, "1" if a[1] else "0")


# ── schermi, tastiera e mouse ──
def scales(w, h):
    """ingrandimenti che dividono lo schermo in un numero intero di punti (gli altri Hyprland li rifiuta)"""
    out = []
    for s in (1, 1.2, 1.25, 1.333333, 1.5, 1.6, 1.666667, 1.875, 2, 2.5, 3):
        a, b = w / s, h / s
        if min(a, b) >= 600 and max(abs(a - round(a)), abs(b - round(b))) < .002: out.append(s)
    return out or [1]


def modes(l):
    """["1920x1080@60.00Hz"…] → [{w, h, hz:[…]}] dal più grande"""
    d = {}
    for m in l:
        x = re.match(r"(\d+)x(\d+)@([\d.]+)", m)
        if x: d.setdefault((int(x[1]), int(x[2])), set()).add(round(float(x[3]), 2))
    return [{"w": w, "h": h, "hz": sorted(z, reverse=True), "scales": scales(w, h)} for (w, h), z in sorted(d.items(), key=lambda k: (-k[0][0] * k[0][1], -k[0][0]))]


def p_schermo(*_):
    out = []
    for m in js(sh("hyprctl", "-j", "monitors", t=5)[1], []):
        ms = modes(m.get("availableModes") or []); w, h = m["width"], m["height"]
        if not any((x["w"], x["h"]) == (w, h) for x in ms): ms.insert(0, {"w": w, "h": h, "hz": [round(m["refreshRate"], 2)], "scales": scales(w, h)})
        out.append({"id": m["name"], "name": " ".join(f"{m.get('make', '')} {m.get('model', '')}".split()) or m["name"], "w": w, "h": h, "hz": round(m["refreshRate"], 2), "scale": round(m["scale"], 6),
                    "turn": m.get("transform", 0), "modes": ms[:14]})
    b = sh("brightnessctl", "-m", "-c", "backlight", t=4)[1].split("\n")[0].split(",")
    return {"screens": out, "light": int(b[3].strip("%")) / 100 if len(b) > 3 and b[3].strip("%").isdigit() else -1}


def rule(i, m): return f"{i},{int(m['w'])}x{int(m['h'])}@{m['hz']:g},auto,{m['scale']:g}" + (f",transform,{int(m['turn'])}" if m.get("turn") else "")


KEYS = {"kb_layout": "it", "kb_variant": "", "kb_options": "", "sensitivity": 0, "left_handed": 0, "natural_scroll": 0, "accel_profile": "", "touchpad:natural_scroll": 1, "touchpad:tap-to-click": 1, "repeat_delay": 600, "repeat_rate": 25}


def hypr_text(st):
    """impostazioni.conf dalle scelte salvate"""
    out = ["# Lo scrive l'app Impostazioni: le modifiche a mano si perdono. Le tue vanno in personale.conf, che vale di più."]
    out += ["monitor = " + rule(i, m) for i, m in (st.get("schermi") or {}).items()]
    out += [f"input:{k} = {v}" for k, v in (st.get("input") or {}).items() if k in KEYS]
    return "\n".join(out) + "\n"


def store(): return js(read(STORE), {})


def save_store(st): write(STORE, json.dumps(st, ensure_ascii=False, indent=1)); write(HYPR, hypr_text(st))


def a_schermo(what, *a):
    if what == "light": sh("brightnessctl", "-c", "backlight", "s", f"{max(1, round(a[0] * 100))}%"); return None
    if what in ("try", "back"):
        c, o, _ = sh("hyprctl", "keyword", "monitor", rule(a[0], a[1])); time.sleep(.8)
        return "Lo schermo non accetta questa scelta." if "ok" not in o else ""
    if what == "keep": st = store(); st.setdefault("schermi", {})[a[0]] = a[1]; save_store(st)


def p_tastiera(*_):
    r = {}
    for k, d in KEYS.items():
        o = js(sh("hyprctl", "-j", "getoption", "input:" + k, t=4)[1], {}); v = next((o[t] for t in ("float", "int", "bool", "str") if t in o), d)
        r[k] = "" if v == "[[EMPTY]]" else v if isinstance(d, str) else round(float(v), 2)
    r["touchpad"] = any("touchpad" in m.get("name", "") or "trackpad" in m.get("name", "") for m in js(sh("hyprctl", "-j", "devices", t=4)[1], {}).get("mice", []))
    return r


def a_tastiera(what, *a):
    st = store(); ch = {"kb_layout": a[0], "kb_variant": a[1]} if what == "layout" else {what: a[0]}
    for k, v in ch.items():
        if k not in KEYS or not re.fullmatch(r"[\w.,:-]*", str(v)): return
        v = v if isinstance(KEYS[k], str) else f"{float(v):g}"
        st.setdefault("input", {})[k] = v
    # la variante prima della lingua: così la combinazione di mezzo esiste sempre
    if what == "layout": sh("hyprctl", "--batch", f"keyword input:kb_variant {a[1]} ; keyword input:kb_layout {a[0]}")
    else: sh("hyprctl", "keyword", "input:" + what, str(st["input"][what]))
    save_store(st)


# ── aspetto e modalità: le fa la shell ──
def ipc(*a): return sh("qs", "-c", "orbita", "ipc", "call", "orbita", *map(str, a), t=6)


def p_aspetto(*_):
    cur = (read(os.path.join(CONF, "cursore"), "").split() + ["", ""])[:2]
    return {"cursore": cur[0] or "blu", "misura": cur[1] or "24", "tema": read(os.path.join(CONF, "tema"), "auto") or "auto", "accento": read(os.path.join(CONF, "accento"), "blu") or "blu", "sfondo": read(os.path.join(CONF, "sfondo"), "orbita").strip() or "orbita", "suoni": not os.path.exists(os.path.join(CONF, "suoni-spenti")), "riapri": not os.path.exists(os.path.join(CONF, "non-riaprire"))}


def a_aspetto(what, *a):
    if what == "foto":                                   # una copia: resta anche se sposti l'originale. Il nome cambia, così la scrivania la ricarica
        ext = os.path.splitext(a[0])[1].lower()
        if ext not in (".jpg", ".jpeg", ".png", ".webp") or not os.path.isfile(a[0]): return "Questa immagine non va bene: serve un file JPG, PNG o WebP."
        new = os.path.join(CONF, f"foto-{int(time.time())}{ext}"); os.makedirs(CONF, exist_ok=True)
        try: shutil.copyfile(a[0], new)
        except OSError: return "Non riesco a leggere questa immagine."
        if ipc("sfondo", "mia:" + new)[0]: os.remove(new); return "La scrivania non risponde."
        for f in os.listdir(CONF):
            if re.fullmatch(r"foto-\d+\.\w+", f) and os.path.join(CONF, f) != new: os.remove(os.path.join(CONF, f))
        time.sleep(.4); return ""
    if what in ("tema", "accento", "suoni", "sfondo"): c = ipc(what, "true" if a[0] is True else "false" if a[0] is False else a[0])[0]; time.sleep(.4); return "La scrivania non risponde." if c else ""
    if what in ("cursore", "misura"): return "Il cursore non si è potuto cambiare." if sh("orbita-cursore", str(a[0]), t=8)[0] else ""
    if what in ("widgets", "setup", "dockScegli"): ipc(what)
    if what == "riapri":
        f = os.path.join(CONF, "non-riaprire")
        if a[0] is True: os.path.exists(f) and os.remove(f)
        else: open(f, "w").close()


def p_modi(*_):
    s = js(ipc("stato")[1], {})
    return {"modo": s.get("modo", ""), "img": os.path.join(HOME, ".config/quickshell/orbita/img/modi")}


def a_modi(what, *a): ipc("modi") if what == "panel" else ipc("modo", a[0] or "normale"); time.sleep(.3)


# ── utente ──
def p_utente(*_):
    import pwd
    u = pwd.getpwuid(os.getuid()); g = sh("id", "-nG")[1].split()
    return {"user": u.pw_name, "name": read(os.path.join(CONF, "nome")) or u.pw_gecos.split(",")[0] or u.pw_name, "admin": "sudo" in g, "home": u.pw_dir}


def passwd(old, new, cmd=("passwd",)):
    """cambia la password con passwd, rispondendo alle sue domande su un terminale finto: non passa da nessun file né da altri processi"""
    pid, fd = pty.fork()
    if pid == 0:
        try: os.execvpe(cmd[0], cmd, dict(ENV, LC_ALL="C"))
        finally: os._exit(127)
    out, ask, answers, end, code = "", "", [old, new, new], time.monotonic() + 25, None
    try:
        while time.monotonic() < end:
            if not select.select([fd], [], [], .5)[0]: continue
            try: b = os.read(fd, 1024)
            except OSError: break
            if not b: break
            t = b.decode(errors="replace"); out += t; ask += t
            if not answers and re.search(r"password:\s*$", ask, re.I): out += " BAD"; os.kill(pid, signal.SIGKILL); break     # la richiede: quella nuova non gli va
            if answers and re.search(r"password:\s*$", ask, re.I): ask = ""; time.sleep(.15); os.write(fd, (answers.pop(0) + "\n").encode())
        else: os.kill(pid, signal.SIGKILL)
    finally:
        os.close(fd); code = os.waitstatus_to_exitcode(os.waitpid(pid, 0)[1])
    if code == 0: return ""
    if len(answers) >= 2: return "La password attuale non è giusta."
    return "La password nuova è troppo semplice: provane una più lunga." if re.search("BAD|short|longer|simple|weak|similar|unchanged", out) else "La password non è cambiata."


def a_utente(what, *a):
    if what == "name":
        n = " ".join(a[0].split())[:40]
        if n: write(os.path.join(CONF, "nome"), n + "\n"); ipc("nome", n)
    elif what == "password": return passwd(a[0], a[1]) or "ok:Password cambiata."


# ── data e ora ──
def p_ora(*_):
    kv = dict(l.split("=", 1) for l in sh("timedatectl", "show")[1].splitlines() if "=" in l)
    z = sh("timedatectl", "list-timezones")[1].split()
    return {"zone": kv.get("Timezone") or os.path.realpath("/etc/localtime").partition("zoneinfo/")[2], "ntp": kv.get("NTP") == "yes", "can": kv.get("CanNTP") == "yes", "zones": z}


def a_ora(what, *a):
    c, _, e = sh("timedatectl", "set-timezone", a[0], t=120) if what == "zone" else sh("timedatectl", "set-ntp", "true" if a[0] else "false", t=120)
    if c: return "" if re.search("cancel|dismiss|denied|authoriz", e, re.I) else "Non sono riuscito a cambiarlo."


# ── questo computer ──
def p_computer(*_):
    mem = re.search(r"MemTotal:\s+(\d+)", read("/proc/meminfo")); cpu = re.search(r"model name\s*: (.+)", read("/proc/cpuinfo"))
    d = shutil.disk_usage("/"); g = re.search(r"(?:VGA|3D|Display)[^:]*: (.+)", sh("lspci")[1]); os_ = dict(l.split("=", 1) for l in read("/etc/os-release").splitlines() if "=" in l)
    up = float((read("/proc/uptime") or "0").split()[0]); gb = lambda n: f"{n / 1e9:.0f} GB"
    model = " ".join(f"{read('/sys/class/dmi/id/sys_vendor')} {read('/sys/class/dmi/id/product_name')}".split())
    gpu = (re.search(r"\[(Radeon[^\]]*|GeForce[^\]]*)\]", g[1]) or re.match(r"(.*?)(?: \(rev.*)?$", g[1]))[1] if g else ""
    rows = [["Computer", model], ["Processore", re.sub(r"\((R|TM)\)| CPU|\s+@.*", "", cpu[1]) if cpu else ""], ["Memoria", f"{round(int(mem[1]) / 1048576)} GB" if mem else ""], ["Scheda grafica", gpu],
            ["Disco", T("%1 liberi su %2", gb(d.free), gb(d.total))], ["Nome in rete", os.uname().nodename], ["Basato su", os_.get("PRETTY_NAME", "").strip('"')], ["Kernel", os.uname().release],
            ["Acceso da", f"{int(up // 86400)} g {int(up % 86400 // 3600)} h" if up >= 86400 else f"{int(up // 3600)} h {int(up % 3600 // 60)} min"]]
    return {"version": read("/etc/orbita/versione", "0.5"), "rows": [r for r in rows if r[1]], "disk": 1 - d.free / d.total}


def a_computer(what, *a):
    if what in ("aggiornamenti", "backup"): ipc(what)


PAGES = {k[2:]: v for k, v in list(globals().items()) if k.startswith("p_")}
ACTS = {k[2:]: v for k, v in list(globals().items()) if k.startswith("a_")}


class Impostazioni(QObject):
    loaded = Signal(str, "QVariantMap")
    done = Signal(str, str, str)             # pagina, azione, messaggio ("" = bene)
    asked = Signal(str)                      # orbita-impostazioni PAGINA con la finestra già aperta
    _emit = Signal(object)

    def __init__(self):
        super().__init__(); self._emit.connect(lambda f: f()); self._locks = {k: threading.Lock() for k in PAGES}
        f = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "orbita-impostazioni")
        try: write(f, ""); self._w = QFileSystemWatcher([f], self); self._w.fileChanged.connect(lambda _: self.asked.emit(read(f)) if read(f) else None)
        except OSError: pass

    def _go(self, f): threading.Thread(target=f, daemon=True).start()

    def _read(self, page, *a):
        try: d = PAGES[page](*a)
        except Exception as x: print(f"impostazioni: {page}: {x!r}", flush=True); return     # noqa: resta quello che c'era sullo schermo
        self._emit.emit(lambda: self.loaded.emit(page, d))

    @Slot(str)
    def load(self, page):
        if page in PAGES: self._go(lambda: self._read(page))

    @Slot(str, str, "QVariantList")
    def act(self, page, what, args):
        def go():
            with self._locks[page]:
                try: msg = ACTS[page](what, *args)
                except Exception as x: print(f"impostazioni: {page} {what}: {x!r}", flush=True); msg = "Qualcosa non ha funzionato."
                if what in ("vol", "light"): return
                self._emit.emit(lambda: self.done.emit(page, what, "ok:" + T(msg[3:]) if (msg or "").startswith("ok:") else T(msg or "")))
                self._read(page, *([True] if page == "rete" and what in ("scan", "radio") else []))
        self._go(go)
