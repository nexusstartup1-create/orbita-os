"""I pezzi sul nastro: tagliare, togliere, posare, incrociare.  Tutto in campioni interi, e nessun audio viene toccato: cambia solo quale parte si sente e dove.
Un pezzo: m (l'audio), da (dove comincia dentro l'audio), a (dove sta sul nastro), n (quanto dura), vol in dB, e/u (dissolvenze) con la loro curva ce/cu, xe/xu se le ha fatte un incrocio, fx (filtri)"""
import json, math, re, secrets

LUNGO = 48000 * 3600 * 12                    # il nastro più lungo
def nid(): return secrets.token_hex(5)
def pezzo(m, da, a, n, nome=""): return {"id": nid(), "m": m, "da": int(da), "a": int(a), "n": int(n), "vol": 0.0, "e": 0, "u": 0, "ce": 1, "cu": 1, "xe": False, "xu": False, "fx": None, "nome": nome}
def traccia(nome="", vol=0.0, bil=0.0, tinta=0): return {"id": nid(), "nome": nome, "vol": vol, "bil": bil, "muto": False, "solo": False, "tinta": tinta, "pezzi": []}
def copia(v): return json.loads(json.dumps(v))
def fine(c): return c["a"] + c["n"]
def tutti(tr): return [c for t in tr for c in t["pezzi"]]


def stringi(c):
    """le dissolvenze stanno dentro il pezzo"""
    c["e"] = max(0, min(c["e"], c["n"])); c["u"] = max(0, min(c["u"], c["n"] - c["e"]))


def sistema(t):
    """in ordine; dove due pezzi si toccano nasce l'incrocio, dove non si toccano più sparisce"""
    l = t["pezzi"]; l.sort(key=lambda c: (c["a"], c["n"]))
    for i, c in enumerate(l):
        s = fine(l[i - 1]) - c["a"] if i else 0; d = fine(c) - l[i + 1]["a"] if i + 1 < len(l) else 0
        for k, ck, xk, w in (("e", "ce", "xe", s), ("u", "cu", "xu", d)):
            if w > 0: c[k], c[xk] = w, True; c[ck] = c[ck] if c[ck] == 0 else 2
            elif c[xk]: c[k], c[ck], c[xk] = 0, 1, False
        stringi(c)


def spezza(c, p):
    """c diventa la parte sinistra; torna la destra"""
    q = p - c["a"]; d = {**copia(c), "id": nid(), "da": c["da"] + q, "a": p, "n": c["n"] - q, "e": max(0, c["e"] - q) if c["e"] > q else 0, "xe": False}
    c["n"] = q; c["u"], c["xu"] = 0, False; stringi(c); stringi(d); return d
def taglia(t, p, ids=None):
    """divide al punto p i pezzi (tutti, o quelli scelti) → quanti"""
    nuovi = [spezza(c, p) for c in t["pezzi"] if (ids is None or c["id"] in ids) and c["a"] < p < fine(c)]; t["pezzi"] += nuovi; sistema(t); return [c["id"] for c in nuovi]
def togli_zona(t, a, b):
    taglia(t, a); taglia(t, b); t["pezzi"] = [c for c in t["pezzi"] if not (c["a"] >= a and fine(c) <= b)]; sistema(t)
def chiudi_spazio(t, a, b):
    for c in t["pezzi"]:
        if c["a"] >= b: c["a"] -= b - a
    sistema(t)
def posa(t, nuovi):
    """mette dei pezzi: quello che copre del tutto se ne va, quello in mezzo a cui cade si apre, sui bordi si incrociano"""
    for x in nuovi:
        x["a"] = max(0, x["a"]); tieni = []
        for c in t["pezzi"]:
            if x["a"] <= c["a"] and fine(c) <= fine(x): continue
            if c["a"] < x["a"] and fine(x) < fine(c): d = spezza(c, fine(x)); c["n"] = x["a"] - c["a"]; c["u"], c["xu"] = 0, False; stringi(c); tieni.append(d)
            tieni.append(c)
        t["pezzi"] = [*tieni, x]
    sistema(t)
def libera(t, a, n): return all(fine(c) <= a or c["a"] >= a + n for c in t["pezzi"])


def incrocia(t, s, d, w, lungo):
    """due pezzi attaccati si sovrappongono di w campioni a cavallo del taglio, scoprendo l'audio nascosto oltre i bordi → quanto è venuto"""
    ds, dd = lungo(s["m"]) - s["da"] - s["n"], d["da"]; w = min(w, s["n"], d["n"], ds + dd); x = max(w - dd, min(ds, w // 2)); y = w - x
    if w < 48: return 0
    s["n"] += x; d["a"] -= y; d["da"] -= y; d["n"] += y; s["cu"] = d["ce"] = 2; sistema(t); return w


def leggi(d, lungo):
    """un progetto letto da un file: ogni numero al suo posto e nei suoi limiti, il resto si butta.  lungo(m) → campioni, o None"""
    def num(v, a, z, base=0.0): return max(a, min(z, float(v))) if isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) else base
    def testo(v): return v[:120] if isinstance(v, str) else ""
    out = []
    for t in (d if isinstance(d, list) else [])[:64]:
        if not isinstance(t, dict): continue
        x = {**traccia(testo(t.get("nome")), num(t.get("vol"), -60, 12), num(t.get("bil"), -1, 1), int(num(t.get("tinta"), 0, 5))), "muto": t.get("muto") is True, "solo": t.get("solo") is True}
        if isinstance(t.get("id"), str) and re.fullmatch("[0-9a-f]{10}", t["id"]) and all(y["id"] != t["id"] for y in out): x["id"] = t["id"]      # una registrazione interrotta ritrova la sua traccia
        for c in (t.get("pezzi") if isinstance(t.get("pezzi"), list) else [])[:5000]:
            if not isinstance(c, dict) or not isinstance(c.get("m"), str) or not (tot := lungo(c["m"])): continue
            da = int(num(c.get("da"), 0, tot - 1)); p = pezzo(c["m"], da, num(c.get("a"), 0, LUNGO), max(1, num(c.get("n"), 1, tot - da, 1)), testo(c.get("nome"))); p["vol"] = num(c.get("vol"), -60, 24)
            for k in ("e", "u"): p[k] = int(num(c.get(k), 0, p["n"])); p["c" + k] = int(num(c.get("c" + k), 0, 2, 1)); p["x" + k] = c.get("x" + k) is True
            p["fx"] = c.get("fx") if isinstance(c.get("fx"), dict) else None; x["pezzi"].append(p)
        sistema(x); out.append(x)
    return out
