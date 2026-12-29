"""Quello che serve all'app Impostazioni: legge e cambia rete, Bluetooth, audio, schermi, tastiera, utente e ora.
Le letture e i cambi girano in sottofondo; il QML riceve loaded(pagina, dati) e done(pagina, messaggio)."""
import ipaddress, json, os, pty, re, select, shutil, signal, subprocess, threading, time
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


CAMPI = ("connection.autoconnect", "ipv4.method", "ipv4.addresses", "ipv4.gateway", "ipv4.dns")


def dettagli(uuid, nome):
    """com'è fatta una connessione: automatica, oppure con indirizzo e DNS scritti a mano"""
    v = (sh("nmcli", "-g", ",".join(CAMPI), "con", "show", uuid)[1].split("\n") + [""] * 5)[:5]
    return {"uuid": uuid, "name": nome, "auto": v[1].strip() != "manual", "ip": v[2].split(",")[0].strip(), "gw": v[3].strip().strip("-"), "dns": " ".join(v[4].replace(",", " ").split())}


def indirizzi(auto, ip, gw, dns):
    """→ (campi per nmcli, errore)"""
    try: d = [str(ipaddress.IPv4Address(x)) for x in re.split(r"[\s,;]+", dns.strip()) if x]
    except ValueError: return None, "I DNS non vanno bene: servono numeri come 1.1.1.1."
    if auto: return ["ipv4.method", "auto", "ipv4.gateway", "", "ipv4.addresses", "", "ipv4.dns", " ".join(d), "ipv4.ignore-auto-dns", "yes" if d else "no"], ""
    try: n = ipaddress.IPv4Interface(ip.strip() if "/" in ip else ip.strip() + "/24"); g = str(ipaddress.IPv4Address(gw.strip())) if gw.strip() else ""
    except ValueError: return None, "L'indirizzo non va bene: serve qualcosa come 192.168.1.20."
    if g and ipaddress.IPv4Address(g) not in n.network: return None, "Il router deve stare nella stessa rete dell'indirizzo."
    return ["ipv4.addresses", str(n), "ipv4.gateway", g, "ipv4.dns", " ".join(d), "ipv4.ignore-auto-dns", "no", "ipv4.method", "manual"], ""


def p_rete(scan=False):
    dev = [fields(l) for l in sh("nmcli", "-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "dev")[1].splitlines()]
    wired = next((d for d in dev if len(d) > 3 and d[1] == "ethernet" and d[2] == "connected"), None)
    on = "enabled" in sh("nmcli", "radio", "wifi")[1]
    r = {"wifi": any(len(d) > 1 and d[1] == "wifi" for d in dev), "on": on, "wired": wired[3] if wired else "", "nets": [], "ip": ""}
    if r["wifi"] and on:
        r["nets"] = wifi_list(sh("nmcli", "-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "dev", "wifi", "list", "--rescan", "yes" if scan else "no", t=25)[1], saved_wifi())
    con = [fields(l) for l in sh("nmcli", "-t", "-f", "UUID,TYPE,ACTIVE,NAME", "con", "show")[1].splitlines()]; con = [c for c in con if len(c) == 4]
    r["vpn"] = [{"uuid": c[0], "name": c[3], "on": c[2] == "yes"} for c in con if c[1] in ("vpn", "wireguard")]
    att = next((c for k in ("802-3-ethernet", "802-11-wireless") for c in con if c[1] == k and c[2] == "yes"), None); r["con"] = dettagli(att[0], att[3]) if att else {}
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
    elif what == "indirizzo":
        uuid, auto, ip, gw, dns = a; nuovo, e = indirizzi(auto, ip, gw, dns)
        if e: return e
        prima = dettagli(uuid, ""); vecchio, _ = indirizzi(prima["auto"], prima["ip"], prima["gw"], prima["dns"])
        if sh("nmcli", "con", "mod", uuid, *nuovo)[0]: return "Non è riuscito"
        if sh("nmcli", "con", "up", "uuid", uuid, t=45)[0]:
            if vecchio: sh("nmcli", "con", "mod", uuid, *vecchio); sh("nmcli", "con", "up", "uuid", uuid, t=45)
            return "Così la rete non funziona: ho rimesso com'era prima."
        return "ok:Fatto: la rete usa le scelte nuove."
    elif what == "vpn": return "La VPN non risponde." if sh("nmcli", "con", "up" if a[1] else "down", "uuid", a[0], t=45)[0] and a[1] else ""
    elif what == "vpn-via": sh("nmcli", "con", "delete", "uuid", a[0], t=20)
    elif what == "vpn-file":
        c, o, e = sh("nmcli", "con", "import", "type", "wireguard" if a[0].lower().endswith(".conf") else "openvpn", "file", a[0], t=20)
        if c: return "Questo file non va bene: serve quello che ti ha dato la tua VPN, .conf o .ovpn."
        m = re.search(r"[0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12}", o)
        if m: sh("nmcli", "con", "mod", m[0], "connection.autoconnect", "no")
        return "ok:VPN aggiunta: accendila quando vuoi."
    elif what == "nascosta":
        c, _, e = sh("nmcli", "dev", "wifi", "connect", a[0], *(["password", a[1]] if a[1] else []), "hidden", "yes", t=45)
        if c: return T("Non riesco a collegarmi a «%1». Prova ad avvicinarti e riprova.", a[0])
    elif what == "azienda":
        ssid, chi, pw = a; had = saved_wifi()
        c = sh("nmcli", "con", "add", "type", "wifi", "con-name", ssid, "ssid", ssid, "wifi-sec.key-mgmt", "wpa-eap", "802-1x.eap", "peap", "802-1x.phase2-auth", "mschapv2", "802-1x.identity", chi, "802-1x.password", pw)[0]
        u = next((u for s, u in saved_wifi().items() if s == ssid and u not in had.values()), "")
        if c or not u or sh("nmcli", "con", "up", "uuid", u, t=45)[0]:
            if u: sh("nmcli", "con", "delete", "uuid", u)
            return "Nome o password non sono giusti, oppure questa rete vuole altro: chiedi a chi la gestisce."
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
        abbina(m, codice.chiede, codice.aspetta); codice.chiede("", "")
        if "Paired: yes" not in sh("bluetoothctl", "info", m, t=6)[1]: return "Non riesco ad abbinarlo. Mettilo in modalità abbinamento e riprova."
        sh("bluetoothctl", "trust", m, t=6); what = "connect"
    if what == "connect":
        sh("bluetoothctl", "connect", m, t=20)
        if "Connected: yes" not in sh("bluetoothctl", "info", m, t=6)[1]: return "Non risponde. Controlla che sia acceso e vicino."
    elif what == "disconnect": sh("bluetoothctl", "disconnect", m, t=12)
    elif what == "remove": sh("bluetoothctl", "remove", m, t=8)


class Codice:
    """il codice da confrontare o da scrivere: va alla finestra, e da lì torna la risposta"""
    def __init__(s): s.chiede = lambda tipo, n: None; s._q = threading.Event(); s._r = ""
    def rispondi(s, r): s._r = r; s._q.set()
    def aspetta(s): s._q.clear(); s._r = ""; s._q.wait(45); return s._r


codice = Codice()
COLORI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|[\x01\x02]")


def abbina(mac, chiede, risposta, cmd=("bluetoothctl", "--agent", "KeyboardDisplay"), t=60):
    """abbina parlando con bluetoothctl come farebbe una persona. Se serve un codice: chiede(tipo, codice); se tocca all'utente aspetta risposta().  → riuscito?"""
    pid, fd = pty.fork()
    if pid == 0:
        try: os.execvpe(cmd[0], cmd, dict(ENV, TERM="dumb"))
        finally: os._exit(127)
    buf, partito, fine = "", False, time.monotonic() + t; via = lambda s: os.write(fd, (s + "\n").encode()); esito = False
    try:
        while time.monotonic() < fine:
            if select.select([fd], [], [], .3)[0]:
                try: b = os.read(fd, 4096)
                except OSError: break
                if not b: break
                buf = (buf + COLORI.sub("", b.decode(errors="replace")))[-3000:]
            if not partito:
                if "Agent registered" in buf or re.search(r"[#>] ?$", buf): partito = True; buf = ""; via("pair " + mac)
                continue
            if re.search(r"Pairing successful|AlreadyExists|Paired: yes", buf): esito = True; break
            if re.search(r"Failed to pair|not available|AuthenticationFailed|AuthenticationCanceled", buf): break
            if m := re.search(r"Confirm passkey (\d+) \(yes/no\):", buf): buf = ""; chiede("uguale", m[1]); via("yes" if risposta() else "no")
            elif re.search(r"Enter (?:PIN code|passkey)[^:]*:", buf): buf = ""; chiede("scrivi", ""); via(re.sub(r"\W", "", risposta() or "")[:16] or "0000")
            elif re.search(r"\(yes/no\):", buf): buf = ""; via("yes")
            elif m := re.search(r"(?:Passkey|PIN code): (\w+)\s", buf + " "): buf = buf[m.end():]; chiede("mostra", m[1])
        try: via("quit")
        except OSError: pass
    finally:
        os.close(fd)
        try: os.kill(pid, signal.SIGTERM)
        except OSError: pass
        os.waitpid(pid, 0)
    return esito


# ── audio (PipeWire) ──
def audio(dump):
    """uscite e ingressi da pw-dump"""
    name, out = {}, {"out": [], "in": [], "app": [], "schede": []}
    for o in dump:
        if o.get("type") == "PipeWire:Interface:Metadata" and (o.get("props") or {}).get("metadata.name") == "default":
            for m in o.get("metadata") or []:
                if m.get("key") in ("default.audio.sink", "default.audio.source") and isinstance(m.get("value"), dict): name[m["key"][14:]] = m["value"].get("name")
    for o in dump:
        i = o.get("info") or {}; p = i.get("props") or {}; k = {"Audio/Sink": "out", "Audio/Source": "in"}.get(p.get("media.class"))
        if p.get("media.class") == "Audio/Device":                   # come lavora una scheda: casse, cuffie, HDMI…
            q = i.get("params") or {}; ora = next((x.get("index") for x in q.get("Profile") or []), -1); m = [[x["index"], x.get("description") or x.get("name", "")] for x in q.get("EnumProfile") or [] if x.get("available") != "no" or x.get("index") == ora]
            if len(m) > 2: out["schede"].append({"id": o["id"], "name": p.get("device.description") or p.get("device.nick") or p.get("device.name", ""), "ora": ora, "modi": m})
        if p.get("media.class") == "Stream/Output/Audio": k = "app"
        if not k: continue
        v = next((x for x in (i.get("params") or {}).get("Props") or [] if "channelVolumes" in x or "volume" in x), {}); ch = v.get("channelVolumes") or [v.get("volume", 1)]
        out[k].append({"id": o["id"], "name": (p.get("application.name") or p.get("media.name") or p.get("node.name", "")) if k == "app" else p.get("node.description") or p.get("node.nick") or p.get("node.name", ""), "on": p.get("node.name") == name.get("sink" if k == "out" else "source"),
                       "vol": round(max(ch, default=0) ** (1 / 3), 2), "mute": bool(v.get("mute"))})
    return out


def p_audio(*_): return audio(js(sh("pw-dump", t=8)[1], []))


def a_audio(what, *a):
    i = str(int(a[0]))
    if what == "use": sh("wpctl", "set-default", i); time.sleep(.3)
    elif what == "modo": sh("wpctl", "set-profile", i, str(int(a[1]))); time.sleep(.6)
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
    if os.path.exists(os.path.join(CONF, "meno-movimento")): out.append("animations:enabled = false")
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
    return {"cursore": cur[0] or "blu", "misura": cur[1] or "24", "tema": read(os.path.join(CONF, "tema"), "auto") or "auto", "accento": read(os.path.join(CONF, "accento"), "blu") or "blu", "sfondo": next((x for x in [read(os.path.join(CONF, "sfondo"), "").strip()] if x in ("orizzonti", "incontro", "lama") or x.startswith("mia:")), "orizzonti"), "suoni": not os.path.exists(os.path.join(CONF, "suoni-spenti")), "riapri": not os.path.exists(os.path.join(CONF, "non-riaprire"))}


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


# ── schermata di blocco ── (~/.config/orbita/blocco; le stesse regole sono in Blocco.js della shell, che non si fida lo stesso)
BLOCCO = {"ora": 1, "posto": "centro", "cifre": "piene", "colore": "blu", "sfondo": "pianeta", "data": True, "luna": True, "musica": True, "batteria": True}
BLOCCO_TRA = {"posto": ("sinistra", "centro", "destra"), "cifre": ("piene", "sottili", "alte"), "colore": ("blu", "bianco", "arancio", "verde", "rosa")}
BLOCCO_FOTO = r"blocco-foto-[0-9]{1,20}\.jpg"
_blocco_n = 0


def blocco_pulisci(o):
    r = dict(BLOCCO)
    if not isinstance(o, dict): return r
    v = o.get("ora")
    if isinstance(v, (int, float)) and not isinstance(v, bool) and .4 <= v <= 4: r["ora"] = v
    for k, tra in BLOCCO_TRA.items():
        if isinstance(o.get(k), str) and o[k] in tra: r[k] = o[k]
    s = o.get("sfondo")
    if s == "scrivania" or isinstance(s, str) and re.fullmatch("mia:" + BLOCCO_FOTO, s): r["sfondo"] = s
    for k in ("data", "luna", "musica", "batteria"):
        if isinstance(o.get(k), bool): r[k] = o[k]
    return r


def blocco_ora():
    t = read(os.path.join(CONF, "blocco")); s = blocco_pulisci(js(t, None) if len(t) <= 4000 else None)
    if s["sfondo"].startswith("mia:") and not os.path.isfile(os.path.join(CONF, s["sfondo"][4:])): s["sfondo"] = "pianeta"      # la foto non c'è più: anche la schermata torna al pianetino
    return s


def blocco_scrivi(s):
    write(os.path.join(CONF, "blocco"), json.dumps(s) + "\n")
    for f in os.listdir(CONF):                            # delle foto si tiene solo quella che si vede
        if re.fullmatch(BLOCCO_FOTO, f) and s["sfondo"] != "mia:" + f: os.remove(os.path.join(CONF, f))


def p_blocco(*_):
    u = p_utente(); bat = "/sys/class/power_supply"
    return {"scelte": blocco_ora(), "nome": u["name"], "scrivania": p_aspetto()["sfondo"], "conf": CONF, "tasti": (read(os.path.join(CONF, "tastiera")).split(",")[0] or "it").upper(),
            "batteria": os.path.isdir(bat) and any(read(f"{bat}/{x}/type") == "Battery" and read(f"{bat}/{x}/scope") != "Device" for x in os.listdir(bat)), "shell": os.path.join(HOME, ".config/quickshell/orbita")}


def a_blocco(what, *a):
    global _blocco_n
    if what == "salva":                                  # tutte le scelte insieme; se due cambi si sorpassano vince l'ultimo fatto
        if a[1] <= _blocco_n: return
        _blocco_n = a[1]; s = blocco_pulisci(js(a[0], None))
        if s["sfondo"].startswith("mia:") and not os.path.isfile(os.path.join(CONF, s["sfondo"][4:])): s["sfondo"] = blocco_ora()["sfondo"]
        blocco_scrivi(s)
    elif what == "foto":                                 # una copia già dritta e della misura di uno schermo: bloccando si apre subito, e l'originale si può spostare
        from PySide6.QtCore import QSize, Qt
        from PySide6.QtGui import QImageReader
        male = "Questa immagine non va bene: serve un file JPG, PNG o WebP."
        if not os.path.isfile(a[0]): return male
        q = QImageReader(a[0]); q.setDecideFormatFromContent(True); q.setAutoTransform(True); m = q.size()
        if bytes(q.format().data()) not in (b"jpeg", b"jpg", b"png", b"webp") or not m.isValid() or min(m.width(), m.height()) < 1: return male
        if max(m.width(), m.height()) > 3840: q.setScaledSize(m.scaled(QSize(3840, 3840), Qt.AspectRatioMode.KeepAspectRatio).expandedTo(QSize(1, 1)))
        i = q.read()
        if i.isNull(): return male
        os.makedirs(CONF, exist_ok=True); f = f"blocco-foto-{time.time_ns() // 1000000}.jpg"
        if not i.save(os.path.join(CONF, f + ".nuovo"), "JPG", 92): return "Non riesco a leggere questa immagine."
        os.replace(os.path.join(CONF, f + ".nuovo"), os.path.join(CONF, f)); s = blocco_ora(); s["sfondo"] = "mia:" + f; blocco_scrivi(s)
    elif what == "prova": return "La scrivania non risponde." if ipc("lock")[0] else ""


def segno(nome, si):
    f = os.path.join(CONF, nome)
    if si: os.makedirs(CONF, exist_ok=True); open(f, "w").close()
    elif os.path.exists(f): os.remove(f)


def p_accesso(*_):
    z = js(sh("hyprctl", "-j", "getoption", "cursor:zoom_factor", t=4)[1], {}).get("float", 1)
    return {"contrasto": read(os.path.join(CONF, "contrasto"), "").strip() == "si", "fermo": os.path.exists(os.path.join(CONF, "meno-movimento")), "lente": round(float(z or 1), 2),
            "lettore": sh("orbita-lettore", "stato", t=4)[0] == 0, "lettore_ci": bool(shutil.which("orca")), "misura": (read(os.path.join(CONF, "cursore"), "").split() + ["", ""])[1] or "24"}


def a_accesso(what, *a):
    if what == "contrasto": write(os.path.join(CONF, "contrasto"), "si" if a[0] is True else "no")
    elif what == "fermo": segno("meno-movimento", a[0] is True); save_store(store()); sh("hyprctl", "keyword", "animations:enabled", "false" if a[0] is True else "true")
    elif what == "lente" and a[0] in ("piu", "meno", "via"): sh("orbita-lente", a[0], t=4)
    elif what == "misura": return a_aspetto("misura", *a)
    elif what == "lettore" and sh("orbita-lettore", "acceso" if a[0] is True else "spento", t=900)[0]: return T("Il lettore di schermo non si è installato: controlla la connessione e riprova.")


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
    return {"version": read("/etc/orbita/versione", "0.5"), "rows": [r for r in rows if r[1]], "disk": 1 - d.free / d.total, "punti": punti_ora()}


def punti_ora():
    """i punti di ripristino, come li racconta orbita-punto"""
    p = js(read("/var/lib/orbita/punti.json"), None)
    if not isinstance(p, dict): return {"perche": T("Il primo punto si crea da solo alla fine del prossimo aggiornamento."), "punti": []}
    return {"perche": T(p.get("perche") or ""), "punti": [{"id": x["id"], "quando": x["quando"], "motivo": T(x["motivo"]), "versione": x["versione"]} for x in p.get("punti", [])]}


def a_computer(what, *a):
    if what in ("aggiornamenti", "backup"): ipc(what)
    if what in ("puntoCrea", "puntoTogli", "puntoTorna"):
        c, _, e = sh("pkexec", "/usr/local/sbin/orbita-punto", what[5:].lower(), *map(str, a), t=900)
        if c in (126, 127): return ""                    # password non data: non è un errore
        return T(e.strip().splitlines()[-1]) if c and e.strip() else T("Non ci sono riuscito.") if c else ""


# ── qualcosa non va ──
def accanto(nome):
    """un pezzo di Orbita che sta una cartella più su"""
    import importlib.util
    s = importlib.util.spec_from_file_location(nome, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", nome + ".py")); n = importlib.util.module_from_spec(s); s.loader.exec_module(n); return n


def p_cura(*_): return {"voci": accanto("cura").controlla()}


def a_cura(what, *a):
    C = accanto("cura")
    if what == "rapporto": return sh("wl-copy", "--", C.rapporto(), t=60)[0] and T("Non ci sono riuscito.") or "ok:" + T("Rapporto copiato: incollalo dove vuoi. Non contiene nomi, reti o indirizzi.")
    if what != "ripara": return
    r = C.ripara([str(x) for x in a]); v = list(r.values())
    if v and all(x is None for x in v): return ""            # password non data: non è un errore
    if any(x is False for x in v): return T("Ho provato, ma non è bastato. Riavvia il computer; se succede ancora, copia il rapporto e chiedi aiuto.")
    return "" if set(r) & {"lento", "disco", "porta", "scrivania"} else "ok:" + T("Fatto.")


# ── stampa ──
def p_stampa(*_): return accanto("stampa").stato()


def a_stampa(what, *a):
    S = accanto("stampa")
    if what == "installa": r = accanto("cura").ripara(["stampa"])["stampa"]; return "" if r is None else "ok:" + T("Fatto: se la stampante è accesa, compare qui da sola.") if r else T("Non si è installato: controlla la connessione e riprova.")
    if what == "scegli": return "" if S.scegli(a[0]) else T("Non ci sono riuscito.")
    if what == "annulla": S.annulla(a[0]); time.sleep(.5); return ""
    if what == "riparti": r = accanto("cura").ripara(["stampaferma"])["stampaferma"]; return "" if r or r is None else T("Non ci sono riuscito.")
    if what == "prova":
        import tempfile
        with tempfile.NamedTemporaryFile("w", suffix=".txt", prefix="orbita-", encoding="utf-8") as f: f.write("\n\n      Orbita\n\n      " + T("La stampante funziona.") + "\n"); f.flush(); e = S.stampa(f.name, a[0])
        return T(e) if e else "ok:" + T("Foglio di prova mandato.")


# ── sicurezza ──
def p_sicurezza(*_): return js(sh("scudo", "json", t=70)[1], {"voto": -1, "cose": []})


def a_sicurezza(what, *a):
    if what == "cartella": os.chmod(os.path.expanduser("~"), os.stat(os.path.expanduser("~")).st_mode & ~0o007); return ""
    if what == "guardia": sh("sentinella", t=60); sh("sentinella", "ogni-giorno", t=30); return ""
    if what == "sentinella": sh("sentinella", "ok", t=60); return ""
    if what == "riavvio": sh("systemctl", "reboot"); return ""
    pulita = sh("sentinella", "pulita", t=60)[0] == 0        # se prima era tutto in ordine, quello che cambia adesso l'hai chiesto tu
    c, _, e = sh("pkexec", "/usr/local/sbin/orbita-sicurezza-root", what, t=1800)
    if c == 0 and pulita: sh("sentinella", "ok", t=60)
    if c in (126, 127): return ""                        # password non data: non è un errore
    return T("Non ci sono riuscito.") if c else "ok:" + T("Fatto.")


# ── Astro ──
def p_voce(*_):
    if os.path.isdir(os.path.expanduser("~/.local/share/orbita/voce")) or os.path.isdir(os.path.expanduser("~/.local/share/orbita/ai")): sh("orbita-astro", "trasloca")
    st = js(read(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "orbita-astro.json")), {}); pronta = os.path.exists(os.path.expanduser("~/.local/share/orbita/astro/voce/pronta"))
    va = "quanto" in st and os.path.exists(f"/proc/{st.get('pid', 0)}")
    try: mela = os.uname().machine == "aarch64" or "apple" in read("/sys/class/dmi/id/sys_vendor").lower()
    except OSError: mela = False
    ai = js(read(os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "orbita-astro-ai.json")), {}); ai_pronta = os.path.exists(os.path.expanduser("~/.local/share/orbita/astro/ai/pronta")); ai_va = "quanto" in ai and os.path.exists(f"/proc/{ai.get('pid', 0)}")
    return {"mestiere": mestiere_ora(), "online": online_ora(), "memoria": ricordi_ora(), "ai": {"pronta": ai_pronta, "quanto": ai["quanto"] if ai_va and not ai_pronta else -1, "errore": "" if ai_pronta or ai_va else T(ai["errore"]) if ai.get("errore") else ""},
            "tasto": "Cmd" if mela else "Win", "pronta": pronta, "quanto": st["quanto"] if va and not pronta else -1, "errore": "" if pronta or va else T(st["errore"]) if st.get("errore") else ""}


ONLINE = os.path.expanduser("~/.config/orbita/astro.json"); RICORDI = os.path.expanduser("~/.local/share/orbita/astro/memoria.db"); SENZA_RICORDI = os.path.expanduser("~/.config/orbita/astro-senza-memoria"); LEGGE_MENTE = os.path.expanduser("~/.config/orbita/astro-legge-mente")


def mestiere_ora():
    M = di_astro("mestiere"); chi, testo = M.leggi(); return {"chi": chi, "testo": testo, "voci": [[k, T(v[0][0])] for k, v in M.MESTIERI.items()]}


def di_astro(nome):
    import importlib.util
    s = importlib.util.spec_from_file_location(nome, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "astro", nome + ".py")); n = importlib.util.module_from_spec(s); s.loader.exec_module(n); return n


def online_ora():
    """quello che si può far vedere: le chiavi no, solo quali ci sono"""
    x = di_astro("nuvola").leggi(ONLINE); return {"acceso": x["acceso"], "ci": list(x["servizi"])}


def online_scrivi(x):
    os.makedirs(os.path.dirname(ONLINE), exist_ok=True); t = f"{ONLINE}.{os.getpid()}"; d = os.open(t, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(d, "w") as f: json.dump(x, f)
    os.replace(t, ONLINE)


def online_chiave(chi, chiave):
    """prova la chiave con una domanda da niente: si salva solo se il servizio la riconosce"""
    n = di_astro("nuvola"); k = chiave.strip()
    if chi not in n.SERVIZI or not k: return T("La chiave di %1 non è valida", chi)
    if not re.fullmatch(r"[\x21-\x7e]{8,400}", k): return T("La chiave di %1 non è valida", n.SERVIZI[chi][0])
    q = n.Squadra({"acceso": True, "servizi": {chi: {"chiave": k}}})
    try: q.chiedi("Rispondi in JSON.", "Scrivi ok.", {"type": "object", "properties": {"ok": {"type": "boolean"}}, "required": ["ok"], "additionalProperties": False}, None, lambda: False, 300)
    except n.Male as x:
        if getattr(x, "rete", False) or x.args[0].startswith("La chiave"): return T(*x.args) if x.args[1] else T(x.args[0])
        nota = T(*x.args) if x.args[1] else T(x.args[0])      # la chiave è buona ma adesso non risponde: si tiene, e lo si dice
    else: nota = ""
    c = n.leggi(ONLINE); c["servizi"][chi] = {"chiave": k}; c["acceso"] = True; online_scrivi(c); return "ok:" + (nota or T("%1 è collegato", n.SERVIZI[chi][0]))


def ricordi_ora():
    """legge soltanto: guardare le Impostazioni non deve creare niente"""
    x = {"acceso": not os.path.exists(SENZA_RICORDI), "pagine": os.path.exists(LEGGE_MENTE), "fatti": [], "quante": 0}
    if os.path.exists(RICORDI):
        try: m = di_astro("ricordi").Memoria(RICORDI); x["fatti"] = m.fatti()[:60]; x["quante"] = m.quante(); m.d.close()
        except Exception as e: print("memoria:", repr(e), flush=True)      # noqa
    return x


def a_voce(what, *a):
    if what == "installa": subprocess.Popen(["orbita-astro", "scarica"], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL); time.sleep(.8)
    elif what == "togli": sh("orbita-astro", "togli")
    elif what == "installa-ai": subprocess.Popen(["orbita-astro", "scarica-ai"], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL); time.sleep(.8)
    elif what == "togli-ai": sh("orbita-astro", "togli-ai")
    elif what == "online": c = di_astro("nuvola").leggi(ONLINE); c["acceso"] = bool(a[0]) and bool(c["servizi"]); online_scrivi(c)
    elif what == "online-chiave": return online_chiave(a[0], a[1])
    elif what == "online-orbita":
        n = di_astro("nuvola"); c = n.leggi(ONLINE)
        if a[0]:
            if not n.orbita_accesa(): return T("Il cervello di Orbita adesso è spento")
            import secrets
            c["servizi"]["orbita"] = {"chiave": secrets.token_hex(16)}; c["acceso"] = True      # un numero a caso: serve solo a contare le richieste
        else: c["servizi"].pop("orbita", None); c["acceso"] = c["acceso"] and bool(c["servizi"])
        if c["servizi"]: online_scrivi(c)
        elif os.path.exists(ONLINE): os.unlink(ONLINE)
    elif what == "online-via":
        c = di_astro("nuvola").leggi(ONLINE); c["servizi"].pop(a[0], None); c["acceso"] = c["acceso"] and bool(c["servizi"])
        if c["servizi"]: online_scrivi(c)
        elif os.path.exists(ONLINE): os.unlink(ONLINE)
    elif what == "online-sito":
        u = di_astro("nuvola").SERVIZI.get(a[0])
        if u: subprocess.Popen(["cometa", u[2]], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif what == "memoria":
        if a[0]:
            if os.path.exists(SENZA_RICORDI): os.unlink(SENZA_RICORDI)
        else: write(SENZA_RICORDI, "no")
    elif what == "cervello": subprocess.Popen(["orbita-mente", "cervello"], start_new_session=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    elif what == "mente":
        if a[0]: write(LEGGE_MENTE, "")
        elif os.path.exists(LEGGE_MENTE): os.unlink(LEGGE_MENTE)
    elif what == "mestiere":
        t = " ".join(str(a[1] if len(a) > 1 else "").split())[:80]; write(os.path.expanduser("~/.config/orbita/mestiere"), str(a[0]) + (":" + t if a[0] == "altro" else "") + "\n")
    elif what in ("ricorda", "dimentica", "dimentica-tutto"):
        R = di_astro("ricordi"); m = R.Memoria(RICORDI)
        try:
            if what == "dimentica": m.togli(a[0])
            elif what == "dimentica-tutto": m.svuota()
            elif not m.fatto(a[0]): return T("Password, codici e carte Astro non li tiene a mente")
        finally: m.d.close()
    elif what == "prova": sh("qs", "-c", "orbita", "ipc", "call", "orbita", "voce", a[0]); time.sleep(.1); sh("qs", "-c", "orbita", "ipc", "call", "orbita", "voce", "lascia")


def p_crediti(*_): return {}
def a_crediti(what, *a): pass


PAGES = {k[2:]: v for k, v in list(globals().items()) if k.startswith("p_")}
ACTS = {k[2:]: v for k, v in list(globals().items()) if k.startswith("a_")}


class Impostazioni(QObject):
    loaded = Signal(str, "QVariantMap")
    done = Signal(str, str, str)             # pagina, azione, messaggio ("" = bene)
    asked = Signal(str)                      # orbita-impostazioni PAGINA con la finestra già aperta
    codice = Signal(str, str)                # abbinando: "uguale"/"scrivi"/"mostra"/"" e il numero
    _emit = Signal(object)

    def __init__(self):
        super().__init__(); self._emit.connect(lambda f: f()); globals()["codice"].chiede = lambda t, n: self._emit.emit(lambda: self.codice.emit(t, n)); self._locks = {k: threading.Lock() for k in PAGES}
        f = os.path.join(os.environ.get("XDG_RUNTIME_DIR", "/tmp"), "orbita-impostazioni")
        try: write(f, ""); self._w = QFileSystemWatcher([f], self); self._w.fileChanged.connect(lambda _: self.asked.emit(read(f)) if read(f) else None)
        except OSError: pass

    @Slot(str)
    def rispondi(self, r): codice.rispondi(r)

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
