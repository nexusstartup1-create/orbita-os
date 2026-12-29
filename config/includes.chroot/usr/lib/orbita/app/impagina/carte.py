"""I documenti di Impagina: come sono fatti, come si leggono da un file (che può essere rotto o fatto apposta) e come si salvano.
Un .impagina è uno zip: progetto.json, le foto del documento com'erano, la miniatura della prima pagina."""
import hashlib, json, os, re, shutil, time, zipfile
FMT = {"A4": (210, 297), "A5": (148, 210), "A3": (297, 420), "A6": (105, 148), "biglietto": (85, 55), "quadrato": (210, 210), "cartolina": (148, 105), "dl": (99, 210)}
EST = ("png", "jpg", "jpeg", "webp", "bmp", "gif", "tif", "tiff", "svg", "heic", "avif"); NOMEFOTO = re.compile(r"[0-9a-f]{20}\.(?:%s)" % "|".join(EST))
COL = re.compile(r"#[0-9A-Fa-f]{6}"); IDC = re.compile(r"[a-z]\w{0,15}")
# campo: (minimo, massimo, valore di partenza)
NUM = {"x": (-2000, 4000, 0), "y": (-2000, 4000, 0), "w": (.1, 4000, 50), "h": (0, 4000, 50), "rot": (-360, 360, 0), "op": (0, 100, 100), "col": (1, 8, 1), "gut": (0, 100, 5), "pad": (0, 100, 0), "bs": (0, 100, 0), "rag": (0, 500, 0),
       "z": (1, 20, 1), "px": (-1, 1, 0), "py": (-1, 1, 0), "punte": (3, 40, 5), "dentro": (5, 95, 45)}
SCELTE = {"va": ("a", "c", "b"), "ad": ("riempi", "dentro"), "forma": ("rett", "cerchio"), "tr": ("", "linee", "punti")}
STN = {"t": (2, 800, 11), "p": (100, 900, 400), "h": (50, 400, 135), "pr": (0, 300, 0), "do": (0, 300, 0), "ri": (-50, 100, 0), "sp": (-20, 100, 0), "cap": (0, 12, 0)}; STB = ("i", "u", "sil", "mai", "gu")
CAR = ("f", "t", "p", "i", "u", "c")


def num(v, lim):
    try: v = float(v)
    except (TypeError, ValueError): return lim[2]
    if v != v: return lim[2]
    v = max(lim[0], min(lim[1], v)); return int(v) if v == int(v) else round(v, 4)


def tinta(c, vuota=True): return c if isinstance(c, str) and (COL.fullmatch(c) or IDC.fullmatch(c) or vuota and c == "") else ("" if vuota else "#131A26")


def testata(x, solo=None):
    """gli attributi di un testo: si tengono solo quelli conosciuti"""
    out = {}
    for k, v in (x.items() if isinstance(x, dict) else ()):
        if solo and k not in solo: continue
        if k in STN: out[k] = num(v, STN[k])
        elif k in STB: out[k] = bool(v)
        elif k == "al" and v in ("s", "c", "d", "g"): out[k] = v
        elif k == "c": out[k] = tinta(v, False)
        elif k == "f": out[k] = str(v)[:80]
    return out


def vuoto(w=210, h=297, marg=(15, 15, 15, 15), col=1, fronte=False, lin="it"):
    return {"v": 1, "n": 10, "w": w, "h": h, "fronte": fronte, "marg": list(marg), "colonne": col, "gut": 5, "abb": 3, "lin": lin, "pri": 1,
            "colori": [{"id": "c1", "n": "Inchiostro", "c": "#131A26"}, {"id": "c2", "n": "Blu", "c": "#1F6BF0"}, {"id": "c3", "n": "Arancio", "c": "#FF8A1E"}, {"id": "c4", "n": "Carta", "c": "#FFFFFF"}],
            "stili": [{"id": "s1", "n": "Titolo", "f": "Space Grotesk", "t": 32, "p": 700, "h": 108, "c": "c1", "do": 6}, {"id": "s2", "n": "Sottotitolo", "f": "Manrope", "t": 15, "p": 600, "h": 130, "c": "c1", "do": 6},
                      {"id": "s3", "n": "Testo", "f": "Manrope", "t": 10.5, "p": 400, "h": 145, "c": "c1", "do": 4, "sil": True}, {"id": "s4", "n": "Didascalia", "f": "Manrope", "t": 8, "p": 500, "h": 135, "c": "c1"}],
            "pagine": [{"id": "p1", "og": [], "m": True, "gv": [], "go": []}], "mastro": [], "storie": {}}


class Rotto(Exception): pass


def sano(d, spezza=lambda t: t):
    """rifà il documento pezzo per pezzo con quello che si riconosce: un file strano non può rompere l'app"""
    if not isinstance(d, dict) or not isinstance(d.get("pagine"), list) or not d["pagine"]: raise Rotto("forma")
    v = vuoto(); o = {"v": 1, "n": 10, "w": num(d.get("w"), (10, 2000, 210)), "h": num(d.get("h"), (10, 2000, 297)), "fronte": bool(d.get("fronte")), "colonne": int(num(d.get("colonne"), (1, 12, 1))), "gut": num(d.get("gut"), (0, 100, 5)),
                      "abb": num(d.get("abb"), (0, 30, 3)), "lin": str(d.get("lin", "it"))[:8], "pri": int(num(d.get("pri"), (0, 9999, 1)))}
    m = d.get("marg"); o["marg"] = [num(x, (0, 500, 15)) for x in m] if isinstance(m, list) and len(m) == 4 else v["marg"]
    L = lambda k, n: [x for x in d.get(k, []) if isinstance(x, dict)][:n] if isinstance(d.get(k), list) else []
    o["colori"] = [{"id": x["id"], "n": str(x.get("n", ""))[:60], "c": x["c"].upper()} for x in L("colori", 200) if IDC.fullmatch(str(x.get("id"))) and COL.fullmatch(str(x.get("c")))] or v["colori"]
    o["stili"] = [{"id": x["id"], "n": str(x.get("n", ""))[:60], **testata(x)} for x in L("stili", 200) if IDC.fullmatch(str(x.get("id")))] or v["stili"]
    ST = d.get("storie") if isinstance(d.get("storie"), dict) else {}; storie = {}; visti = set(); mx = 10
    for k, s in list(ST.items())[:3000]:
        if not IDC.fullmatch(str(k)) or not isinstance(s, dict): continue
        t = spezza(str(s.get("t", ""))[:2_000_000].replace("\r\n", "\n").replace("\r", "\n").replace("\u2029", "\n").replace("\x00", "")); np = t.count("\n") + 1; P = [{"s": str(p.get("s", ""))[:16], "o": testata(p.get("o", {}))} for p in s.get("p", []) if isinstance(p, dict)][:np] if isinstance(s.get("p"), list) else []
        P += [json.loads(json.dumps(P[-1] if P else {"s": o["stili"][0]["id"], "o": {}})) for _ in range(np - len(P))]
        R = []
        for r in (s.get("r") if isinstance(s.get("r"), list) else [])[:20000]:
            if isinstance(r, list) and len(r) == 3 and all(isinstance(x, int) for x in r[:2]) and 0 <= r[0] < r[1] <= len(t) and (not R or r[0] >= R[-1][1]) and (a := testata(r[2], CAR)): R.append([r[0], r[1], a])
        storie[k] = {"t": t, "p": P, "r": R, "c": [str(x) for x in s.get("c", [])][:5000] if isinstance(s.get("c"), list) else []}
    def pezzo(x):
        if not isinstance(x, dict) or x.get("k") not in ("testo", "foto", "rett", "cerchio", "triangolo", "stella", "linea"): return None
        i = str(x.get("id")); k = x["k"]
        if not IDC.fullmatch(i) or i in visti: return None
        q = {"id": i, "k": k, **{n: num(x[n], NUM[n]) for n in NUM if n in x}}; [q.setdefault(n, NUM[n][2]) for n in ("x", "y", "w", "h")]
        for n, s in SCELTE.items():
            if n in x and x[n] in s: q[n] = x[n]
        for n in ("c", "bc"):
            if n in x: q[n] = tinta(x[n])
        if x.get("bl"): q["bl"] = True
        if x.get("su"): q["su"] = True
        if x.get("gira") is not None: q["gira"] = num(x["gira"], (0, 200, 3))
        if k == "foto":
            q["img"] = str(x.get("img") or ""); q["img"] = q["img"] if NOMEFOTO.fullmatch(q["img"]) else ""
        if k == "testo":
            if x.get("st") not in storie or i not in storie[x["st"]]["c"]: return None
            q["st"] = x["st"]
        visti.add(i); return q
    LG = lambda x: [z for z in (pezzo(y) for y in (x if isinstance(x, list) else [])[:5000]) if z]
    G = lambda x: [num(y, (-2000, 4000, 0)) for y in (x if isinstance(x, list) else [])[:200]]
    o["pagine"] = [{"id": f"p{i + 1}", "og": LG(p.get("og")), "m": p.get("m", True) is not False, "gv": G(p.get("gv")), "go": G(p.get("go"))} for i, p in enumerate([p for p in d["pagine"] if isinstance(p, dict)][:2000])]
    if not o["pagine"]: raise Rotto("forma")
    o["mastro"] = LG(d.get("mastro")); di = {x["id"]: x["st"] for L_ in [p["og"] for p in o["pagine"]] + [o["mastro"]] for x in L_ if x["k"] == "testo"}
    for k in list(storie):
        s = storie[k]; s["c"] = [x for j, x in enumerate(s["c"]) if di.get(x) == k and x not in s["c"][:j]]
        if not s["c"]: del storie[k]
    o["storie"] = storie
    for i in [*visti, *storie, *(x["id"] for x in o["colori"]), *(x["id"] for x in o["stili"])]:
        if z := re.search(r"\d+$", i[:12]): mx = max(mx, int(z[0]))
    o["n"] = mx + 1; o["pid"] = len(o["pagine"]) + 1; return o


def scrivi(p, b):
    t = f"{p}.{os.getpid()}.tmp"
    with open(t, "wb") as f: f.write(b); f.flush(); os.fsync(f.fileno())
    os.replace(t, p)


def usate(d): return sorted({x["img"] for L in [p["og"] for p in d["pagine"]] + [d["mastro"]] for x in L if x.get("img")})


def salva(p, testo, d, foto, mini=b""):
    """tutto in un file a parte, poi lo scambio: se manca la corrente resta quello di prima"""
    p = os.path.realpath(p); os.makedirs(os.path.dirname(p), exist_ok=True); t = os.path.join(os.path.dirname(p), f".{os.path.basename(p)}.{os.getpid()}.tmp")
    try:
        with zipfile.ZipFile(t, "w") as z:
            z.writestr("progetto.json", testo, zipfile.ZIP_DEFLATED)
            if mini: z.writestr("anteprima.png", mini)
            for n in usate(d):
                f = os.path.join(foto, n)
                if os.path.exists(f): z.write(f, "immagini/" + n, zipfile.ZIP_STORED)
        with open(t, "rb+") as f: os.fsync(f.fileno())
        if os.path.exists(p): shutil.copymode(p, t)
        os.replace(t, p)
    except BaseException:
        try: os.remove(t)
        except OSError: pass
        raise


def leggi(p, foto, spezza=lambda t: t):
    """apre un .impagina: le foto vanno nella cartella di lavoro, solo con nomi e misure sensati"""
    try:
        with zipfile.ZipFile(p) as z:
            I = {i.filename: i for i in z.infolist()[:5000]}; j = I.get("progetto.json")
            if not j or j.file_size > 40e6: raise Rotto("forma")
            d = sano(json.loads(z.read(j)), spezza); tot = 0
            for n in usate(d):
                i = I.get("immagini/" + n)
                if not i or i.file_size > 120e6 or tot > 2e9: continue
                tot += i.file_size
                with z.open(i) as a, open(os.path.join(foto, n), "wb") as b: shutil.copyfileobj(a, b)
            return d
    except (zipfile.BadZipFile, ValueError, KeyError, TypeError, RecursionError, NotImplementedError, RuntimeError, EOFError) as x: raise Rotto(str(x))


def miniatura(p):
    try:
        with zipfile.ZipFile(p) as z:
            i = z.getinfo("anteprima.png"); return z.read(i) if i.file_size < 4e6 else b""
    except (OSError, KeyError, zipfile.BadZipFile, RuntimeError): return b""


def metti_foto(da, foto):
    """una foto entra nel documento: copia identica, con un nome che dipende da quello che c'è dentro"""
    e = os.path.splitext(da)[1].lower().lstrip(".")
    if e not in EST or os.path.getsize(da) > 120e6: return ""
    with open(da, "rb") as f: b = f.read()
    n = hashlib.sha256(b).hexdigest()[:20] + "." + e; q = os.path.join(foto, n)
    if not os.path.exists(q): scrivi(q, b)
    return n


def vivo(pid):
    try: os.kill(int(pid), 0); return True
    except (ValueError, OSError): return False
