"""Il montaggio come dati: tracce, pezzi e quello che si può fargli. Qui niente Qt e niente ffmpeg.
Il tempo si conta in fotogrammi interi del progetto: un taglio cade sempre su un fotogramma. Solo «da» (dove comincia
il pezzo dentro al suo file, sempre in fotogrammi del progetto) può avere la virgola, per colpa della velocità."""
import copy, json, math, os, uuid

FORME = {"16:9": (16, 9), "9:16": (9, 16), "1:1": (1, 1), "4:5": (4, 5), "4:3": (4, 3)}
RITMI = ((24000, 1001), (24, 1), (25, 1), (30000, 1001), (30, 1), (50, 1), (60000, 1001), (60, 1))
PASSAGGI = ("", "dissolvi", "nero", "scorre"); STILI = ("grande", "etichetta", "sottotitolo", "due-righe", "macchina")
# nome: (com'è di solito, minimo, massimo) — vale anche per ripulire un progetto arrivato da chissà dove
NUMERI = {"vel": (1., .1, 10.), "vol": (1., 0., 4.), "fin": (0, 0, 9000), "fout": (0, 0, 9000), "zoom": (1., .1, 8.), "x": (0., -2., 2.), "y": (0., -2., 2.), "rot": (0., -360., 360.),
          "rl": (0., 0., .9), "rt": (0., 0., .9), "rr": (0., 0., .9), "rb": (0., 0., .9), "luce": (0., -1., 1.), "contr": (0., -1., 1.), "sat": (0., -1., 1.), "caldo": (0., -1., 1.), "op": (1., 0., 1.), "pasn": (0, 0, 600)}
SINO = {"muto": False, "spec": False, "sotto": False, "riempi": False}
TITOLO = {"testo": "", "stile": "grande", "colore": "#FFFFFF", "dove": "centro", "misura": 1.}
MAXF = 60 * 3600 * 24; MAXP = 5000


def nid(): return uuid.uuid4().hex[:10]
def nuovo():
    return {"formato": "orbita-monta", "v": 1, "forma": "16:9", "fps": [30, 1], "media": {}, "pezzi": [],
            "tracce": [{"id": "v2", "t": "v"}, {"id": "v1", "t": "v"}, {"id": "a1", "t": "a"}, {"id": "a2", "t": "a"}]}
def pezzo(**k): return {"id": nid(), "tr": "", "m": "", "a": 0, "n": 1, "da": 0., "pas": "", "titolo": None, **{c: v[0] for c, v in NUMERI.items()}, **SINO, **k}
def fps(p): return p["fps"][0] / p["fps"][1]
def fine(c): return c["a"] + c["n"]
def durata(p): return max((fine(c) for c in p["pezzi"]), default=0)
def trova(p, i): return next((c for c in p["pezzi"] if c["id"] == i), None)
def traccia(p, i): return next((t for t in p["tracce"] if t["id"] == i), None)
def su(p, tr): return sorted((c for c in p["pezzi"] if c["tr"] == tr), key=lambda c: c["a"])
def ritmo_vicino(v): return list(min(RITMI, key=lambda r: abs(r[0] / r[1] - v)))


# ── leggere un file non fidato ──
def _n(v, d, lo, hi, intero=False):
    if isinstance(v, bool) or not isinstance(v, (int, float)) or not math.isfinite(v): v = d
    v = max(lo, min(hi, v)); return int(round(v)) if intero else float(v)
def _s(v, d="", n=400): return v[:n].replace("\0", "") if isinstance(v, str) else d
def pulisci(g):
    """un progetto letto da disco diventa uno sano, oppure ValueError"""
    if not isinstance(g, dict) or g.get("formato") != "orbita-monta": raise ValueError("altro formato")
    if _n(g.get("v"), 1, 0, 99) > 1: raise ValueError("versione nuova")
    p = nuovo(); p["forma"] = g.get("forma") if g.get("forma") in FORME else "16:9"
    f = g.get("fps"); p["fps"] = list(f) if isinstance(f, list) and tuple(f) in RITMI else [30, 1]
    tr = [{"id": _s(t.get("id"), "", 20), "t": t["t"], **{k: True for k in ("muta", "nascosta", "chiusa") if t.get(k) is True}} for t in (g.get("tracce") if isinstance(g.get("tracce"), list) else [])[:40] if isinstance(t, dict) and t.get("t") in ("v", "a") and t.get("id")]
    if len({t["id"] for t in tr}) == len(tr) and any(t["t"] == "v" for t in tr) and any(t["t"] == "a" for t in tr): p["tracce"] = tr
    for i, m in list((g.get("media") if isinstance(g.get("media"), dict) else {}).items())[:MAXP]:
        if not isinstance(m, dict) or m.get("tipo") not in ("video", "audio", "foto") or not _s(m.get("path"), "", 4096).startswith("/"): continue
        r = m.get("ritmo"); q = [_n(x, 0, 0, 1e9, True) for x in r] if isinstance(r, list) and len(r) == 2 else [0, 1]
        p["media"][_s(i, "", 20)] = {"tipo": m["tipo"], "path": _s(m["path"], "", 4096), "rel": _s(m.get("rel"), "", 4096), "nome": _s(m.get("nome"), "?", 255), "dur": _n(m.get("dur"), 0, 0, 86400 * 2), "zero": _n(m.get("zero"), 0, 0, 60), "w": _n(m.get("w"), 0, 0, 16384, True), "h": _n(m.get("h"), 0, 0, 16384, True),
                                     "ritmo": q if q[1] else [0, 1], "suono": m.get("suono") is True, "mono": m.get("mono") is True, "peso": _n(m.get("peso"), 0, 0, 1e15, True), "quando": _n(m.get("quando"), 0, 0, 1e12, True), "vi": _n(m.get("vi"), 0, 0, 200, True), "ai": _n(m.get("ai"), 0, 0, 200, True),
                                     "hdr": m.get("hdr") is True, "righe": m.get("righe") is True, "matrice": _s(m.get("matrice"), "", 20), "codec": _s(m.get("codec"), "", 30)}
    tipi = {t["id"]: t["t"] for t in p["tracce"]}; visti = set()
    for c in (g.get("pezzi") if isinstance(g.get("pezzi"), list) else [])[:MAXP]:
        if not isinstance(c, dict) or c.get("tr") not in tipi: continue
        t = c.get("titolo"); m = c.get("m") if isinstance(c.get("m"), str) else ""
        if isinstance(t, dict): t = {"testo": _s(t.get("testo"), "", 2000), "stile": t.get("stile") if t.get("stile") in STILI else "grande", "colore": t["colore"] if isinstance(t.get("colore"), str) and len(t["colore"]) == 7 and t["colore"][0] == "#" and all(x in "0123456789abcdefABCDEF" for x in t["colore"][1:]) else "#FFFFFF", "dove": t.get("dove") if t.get("dove") in ("alto", "centro", "basso") else "centro", "misura": _n(t.get("misura"), 1., .3, 3.)}; m = ""
        elif m not in p["media"]: continue
        else: t = None
        if tipi[c["tr"]] == "a" and (t or not p["media"][m]["suono"]): continue
        if tipi[c["tr"]] == "v" and m and p["media"][m]["tipo"] == "audio": continue
        i = _s(c.get("id"), "", 20); i = i if i and i not in visti else nid(); visti.add(i)
        q = pezzo(id=i, tr=c["tr"], m=m, titolo=t, a=_n(c.get("a"), 0, 0, MAXF, True), n=_n(c.get("n"), 1, 1, MAXF, True), da=_n(c.get("da"), 0., 0, MAXF), pas=c.get("pas") if c.get("pas") in PASSAGGI else "")
        for k, (d, lo, hi) in NUMERI.items(): q[k] = _n(c.get(k), d, lo, hi, isinstance(d, int))
        for k in SINO: q[k] = c.get(k) is True
        p["pezzi"].append(q)
    for t in p["tracce"]: spingi(p, t["id"])
    return p


# ── quanto può essere lungo un pezzo ──
def resto(p, c):
    """fotogrammi del progetto che restano nel file da «da» in poi, a questa velocità (foto e titoli: quanti se ne vuole)"""
    m = p["media"].get(c["m"])
    if not m or m["tipo"] == "foto": return MAXF
    return max(1, int((m["dur"] * fps(p) - c["da"]) / c["vel"] + .02))


# ── fare posto ──
def spingi(p, tr):
    """nessuno si sovrappone: chi viene dopo si sposta a destra, e solo di quanto serve"""
    f = 0
    for c in su(p, tr): c["a"] = max(c["a"], f); f = fine(c)
def posa(p, c, tr, a):
    """mette un pezzo su una traccia. Se cade su un altro, gli si mette davanti o dietro (secondo la metà su cui cade) e gli altri fanno posto"""
    a = max(0, int(a)); altri = [x for x in su(p, tr) if x is not c]
    sotto = next((x for x in altri if x["a"] <= a < fine(x)), None)
    if sotto: a = sotto["a"] if a < sotto["a"] + sotto["n"] / 2 else fine(sotto)
    c["tr"], c["a"] = tr, a; f = fine(c)
    for x in altri:
        if x["a"] >= a and x["a"] < f: x["a"] = f; f = fine(x)
        elif x["a"] >= f: break
def libera(p, tipo, a, n):
    """una traccia di quel tipo con quel posto vuoto; le video si cercano dal basso verso l'alto. Se non c'è, nasce"""
    L = [t for t in p["tracce"] if t["t"] == tipo and not t.get("chiusa")]; L = L[::-1] if tipo == "v" else L
    for t in L:
        if not any(x["a"] < a + n and fine(x) > a for x in su(p, t["id"])): return t["id"]
    return traccia_nuova(p, tipo)
def traccia_nuova(p, tipo):
    k = 1
    while traccia(p, f"{tipo}{k}"): k += 1
    t = {"id": f"{tipo}{k}", "t": tipo}; p["tracce"].insert(0 if tipo == "v" else len(p["tracce"]), t); return t["id"]


# ── tagliare ──
def dividi(p, c, t):
    """taglia prima del fotogramma t della linea del tempo; ritorna il pezzo di destra"""
    k = t - c["a"]
    if not 0 < k < c["n"]: return None
    d = copy.deepcopy(c); d["id"] = nid(); d["a"] = t; d["n"] = c["n"] - k; d["da"] = c["da"] + k * c["vel"] if c["m"] and p["media"][c["m"]]["tipo"] != "foto" else 0.; d["fin"] = 0; d["pas"] = ""; d["pasn"] = 0
    c["n"] = k; c["fout"] = 0; c["fin"] = min(c["fin"], k); d["fout"] = min(d["fout"], d["n"]); p["pezzi"].append(d); return d
def bordo(p, c, lato, t):
    """trascina un bordo fino al fotogramma t: mai oltre il file né sopra i vicini"""
    v = su(p, c["tr"]); i = v.index(c)
    if lato == "sx":
        lo = fine(v[i - 1]) if i else 0; fermo = not c["m"] or p["media"][c["m"]]["tipo"] == "foto"
        if not fermo: lo = max(lo, c["a"] - int(c["da"] / c["vel"] + 1e-6))
        t = max(lo, min(fine(c) - 1, t)); k = t - c["a"]
        if not fermo: c["da"] = max(0., c["da"] + k * c["vel"])
        c["a"], c["n"] = t, c["n"] - k
    else:
        hi = min(v[i + 1]["a"] if i + 1 < len(v) else MAXF, c["a"] + resto(p, c)); c["n"] = max(1, min(hi, t) - c["a"])
    c["fin"], c["fout"] = min(c["fin"], c["n"]), min(c["fout"], c["n"])
def chiudi(p, tr, a, n):
    """toglie n fotogrammi vuoti da «a» in poi. Sotto un video si muovono anche titoli e suoni che vengono dopo, per restare a tempo con le immagini"""
    t0 = traccia(p, tr)
    for t in p["tracce"]:
        if t["id"] != tr and (t0["t"] == "a" or t.get("chiusa")): continue
        dopo = [c for c in su(p, t["id"]) if c["a"] >= a + n]; prima = max((fine(c) for c in su(p, t["id"]) if c["a"] < a + n), default=0)
        if not dopo: continue
        k = min(n, dopo[0]["a"] - max(prima, a if t["id"] == tr else 0))
        for c in dopo: c["a"] -= max(0, k)
def elimina(p, ids, chiudendo=True):
    via = sorted((c for c in p["pezzi"] if c["id"] in ids and not (traccia(p, c["tr"]) or {}).get("chiusa")), key=lambda c: -c["a"])
    for c in via:
        p["pezzi"].remove(c)
        if chiudendo: chiudi(p, c["tr"], c["a"], c["n"])
    return len(via)
def buco(p, tr, t):
    """il vuoto attorno a t, se dopo c'è qualcosa"""
    v = su(p, tr); d = next((c for c in v if c["a"] > t), None); pr = max((fine(c) for c in v if c["a"] <= t), default=0)
    return (pr, d["a"] - pr) if d and pr <= t and d["a"] > pr else None
def velocita(p, c, v):
    v = max(.1, min(10., v)); n0 = c["n"]; n = max(1, round(n0 * c["vel"] / v)); dopo = [x for x in su(p, c["tr"]) if x["a"] >= fine(c)]
    c["vel"] = v; c["n"] = min(n, resto(p, c)); c["fin"], c["fout"] = min(c["fin"], c["n"]), min(c["fout"], c["n"])
    for x in dopo: x["a"] += c["n"] - n0
def cambia_ritmo(p, r):
    k = (r[0] / r[1]) / fps(p); p["fps"] = list(r)
    for c in p["pezzi"]:
        f = round(fine(c) * k); c["a"] = round(c["a"] * k); c["n"] = max(1, f - c["a"]); c["da"] *= k
        for q in ("fin", "fout", "pasn"): c[q] = round(c[q] * k)
        c["n"] = min(c["n"], resto(p, c))
    for t in p["tracce"]: spingi(p, t["id"])


# ── passaggi ──
def attaccati(p, c):
    """(quello prima, quello dopo) se si toccano"""
    v = su(p, c["tr"]); i = v.index(c)
    return (v[i - 1] if i and fine(v[i - 1]) == c["a"] else None), (v[i + 1] if i + 1 < len(v) and v[i + 1]["a"] == fine(c) else None)
def passaggio(p, c, prima):
    """(tipo, fotogrammi) del passaggio che c'è davvero all'inizio di c: senza un vicino, o su pezzi corti, si accorcia"""
    if not c["pas"] or not prima or c["pasn"] < 2: return "", 0
    n = min(c["pasn"], c["n"], prima["n"]); return (c["pas"], n) if n >= 2 else ("", 0)


# ── disco ──
def scrivi(path, p):
    d = os.path.dirname(path); g = copy.deepcopy(p)
    for m in g["media"].values(): m["rel"] = os.path.relpath(m["path"], d)
    os.makedirs(d, exist_ok=True); t = f"{path}.{os.getpid()}.parte"
    try:
        with open(t, "w", encoding="utf-8") as f: json.dump(g, f, ensure_ascii=False, separators=(",", ":")); f.flush(); os.fsync(f.fileno())
        os.replace(t, path)
    except BaseException:
        try: os.unlink(t)
        except OSError: pass
        raise
def leggi(path):
    if not os.path.isfile(path): raise FileNotFoundError(path)
    if os.path.getsize(path) > 30e6: raise ValueError("troppo grande")
    with open(path, encoding="utf-8") as f: p = pulisci(json.load(f, parse_constant=lambda _: 0))
    d = os.path.dirname(os.path.abspath(path))
    for m in p["media"].values():               # la cartella spostata tutta intera si ritrova da sola
        if not os.path.isfile(m["path"]) and m["rel"] and os.path.isfile(q := os.path.normpath(os.path.join(d, m["rel"]))): m["path"] = q
    return p
