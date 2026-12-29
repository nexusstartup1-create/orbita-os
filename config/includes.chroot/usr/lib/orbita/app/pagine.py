"""Le pagine di Mente: file .md leggibili in Documenti/Mente, con in cima poche righe che dicono icona, colore e posto nell'albero.
Solo Python, senza finestre: lo usano l'app (mente.py), Astro quando la persona gli lascia leggere le pagine, e le prove.
  leggi(testo) → (dati, blocchi)     scrivi(dati, blocchi) → testo     Casa(cartella).elenco() · crea · salva · rinomina · cerca
Un blocco: {"t": tipo, "x": testo, "on": spuntato o aperto, "dati": tabella o bacheca in JSON, "liv": rientro}"""
import hashlib, importlib.util, json, os, re, secrets, time

TIPI = ("testo", "h1", "h2", "h3", "punto", "numero", "fare", "piega", "cita", "avviso", "codice", "riga", "img", "tabella", "bacheca")
LISTE = ("punto", "numero", "fare")
CHIAVI = ("titolo", "id", "icona", "colore", "padre", "preferita", "ordine", "creata")
SEGNO = re.compile(r"^(?:#{1,3} |[-*•] |\d{1,9}[.)] |[▸▾] |>|`{3,}|---+\s*$|\||!\[|\\|\s|<br>)")
LEGAME = re.compile(r"\[\[([^\[\]\n]{1,120})\]\]")
VUOTE = set("""che non per con del della dei delle degli dal dalla alla allo alle agli nel nella nei nelle sul sulla sono come anche questo questa questi queste quello quella quelli quelle cosa così quando dove perché
    molto poco più meno tutto tutti tutte ogni altro altra altri altre dopo prima poi ancora sempre essere avere fare fatto stato stata suo sua suoi loro mio mia miei nostro essere hanno abbiamo vostro solo senza verso circa oggi
    the and for with that this from have has are was were will your you his her their our not but all can out into about more than then them they what when where which who how why its also just some any each very""".split())


def blocco(t="testo", x="", on=False, dati="", liv=0): return {"t": t, "x": x, "on": bool(on), "dati": dati, "liv": liv}
def _uno(x): return x.replace("\\", "\\\\").replace("<br>", "\\<br>").replace("\n", "<br>")
def _via(x): return re.sub(r"\\(\\|<br>)|(<br>)", lambda m: "\n" if m[2] else m[1], x)
def _riga(x): return "<br>" if x == "" else "\\" + x if SEGNO.match(x) or x.endswith("\r") else x
def _di(x): return "" if x == "<br>" else x[1:] if x.startswith("\\") else x
def _cella(x): return _uno(x).replace("|", "\\|").strip()


def _celle(r):
    r = r.strip()[1:]; out, c, i = [], "", 0
    while i < len(r):
        if r[i] == "\\" and i + 1 < len(r): c += "|" if r[i + 1] == "|" else r[i:i + 2]; i += 2; continue
        if r[i] == "|": out.append(_via(c.strip())); c = ""
        else: c += r[i]
        i += 1
    return out + ([_via(c.strip())] if c.strip() else [])


def scrivi_blocchi(bb):
    out, prima = [], None
    for b in bb:
        t, x, liv = b["t"], b.get("x") or "", max(0, min(8, int(b.get("liv") or 0))); sp = "  " * liv; r = []
        if t in ("h1", "h2", "h3"): r = ["#" * int(t[1]) + " " + _uno(x)]
        elif t == "punto": r = ["- " + ("\\" if re.match(r"\[[ xX]\] ", x) else "") + _uno(x)]
        elif t == "numero": r = ["1. " + _uno(x)]
        elif t == "fare": r = [f"- [{'x' if b.get('on') else ' '}] " + _uno(x)]
        elif t == "piega": r = [("▾ " if b.get("on") else "▸ ") + _uno(x)]
        elif t == "cita": r = ["> " + ("\\" if y.startswith("[!") else "") + _uno(y) for y in x.split("\n")]
        elif t == "avviso": r = ["> [!nota] " + _uno(x)]
        elif t == "codice":
            f = "`" * max([3] + [len(m) + 1 for m in re.findall(r"`{3,}", x)]); r = [f + re.sub(r"[^\w+#.-]", "", b.get("dati") or "")] + x.split("\n") + [f]
            out += [""] * bool(out) + [sp + r[0]] + r[1:]; prima = t; continue
        elif t == "riga": r = ["---"]
        elif t == "img": r = [f"![{_uno(x).replace('&', '&amp;').replace(']', '&#93;')}](<{b.get('dati') or ''}>)"]
        elif t == "tabella":
            try: rr = json.loads(b.get("dati") or "[]")
            except ValueError: rr = []
            n = max([len(q) for q in rr] + [1]); rr = [list(q) + [""] * (n - len(q)) for q in rr] or [[""] * n]
            r = ["| " + " | ".join(_cella(str(c)) for c in q) + " |" for q in rr]; r.insert(1, "|" + " --- |" * n)
        elif t == "bacheca":
            try: cc = json.loads(b.get("dati") or "[]")
            except ValueError: cc = []
            r = ["```bacheca"]
            for c in cc: r += ["## " + _uno(str(c.get("nome", "")))] + ["- " + _uno(str(s)) for s in c.get("schede", [])]
            r += ["```"]; out += [""] * bool(out) + [sp + y for y in r]; prima = t; continue
        else: r = [_riga(y) for y in x.split("\n")]
        if out and not (t in LISTE and prima in LISTE): out.append("")
        out += [sp + y for y in r]; prima = t
    return "\n".join(out) + ("\n" if out else "")


def leggi_blocchi(testo):
    """mai un errore: quello che non si riconosce diventa testo"""
    rr = testo.replace("\r\n", "\n").split("\n"); out, i = [], 0
    if rr and rr[-1] == "": rr.pop()
    while i < len(rr):
        r = rr[i]
        if not r.strip(): i += 1; continue
        n = len(r) - len(r.lstrip(" \t")); liv = min(8, len(r[:n].replace("\t", "  ")) // 2); y = r[n:]; i += 1
        m = re.match(r"(`{3,})([\w+#.-]*)\s*$", y)
        if m:
            k = []
            while i < len(rr) and not re.match(r"\s*" + m[1] + r"\s*$", rr[i]): k.append(rr[i]); i += 1
            i += 1
            if m[2] == "bacheca":
                cc = []
                for z in (z.strip() for z in k):
                    if z.startswith("## ") or z == "##": cc.append({"nome": _via(z[3:]), "schede": []})
                    elif re.match(r"-( |$)", z): cc or cc.append({"nome": "", "schede": []}); cc[-1]["schede"].append(_via(z[2:]))
                out.append(blocco("bacheca", dati=json.dumps(cc, ensure_ascii=False), liv=liv))
            else: out.append(blocco("codice", "\n".join(k), dati=m[2], liv=liv))
            continue
        m = re.match(r"(#{1,6}) (.*)$", y)
        if m: out.append(blocco(f"h{min(3, len(m[1]))}", _via(m[2]), liv=liv)); continue
        m = re.match(r"[-*•+] \[([ xX])\] (.*)$", y) or re.match(r"[-*•+] \[([ xX])\]()$", y)
        if m: out.append(blocco("fare", _via(m[2]), m[1] != " ", liv=liv)); continue
        m = re.match(r"[-*•+] (.*)$", y)
        if m and not re.match(r"\s*([-*]\s+){2,}[-*]\s*$", y): out.append(blocco("punto", _via(re.sub(r"^\\(\[[ xX]\] )", r"\1", m[1])), liv=liv)); continue
        m = re.match(r"\d{1,9}[.)] (.*)$", y)
        if m: out.append(blocco("numero", _via(m[1]), liv=liv)); continue
        m = re.match(r"([▸▾]) (.*)$", y)
        if m: out.append(blocco("piega", _via(m[2]), m[1] == "▾", liv=liv)); continue
        if re.match(r"(-{3,}|\*{3,}|_{3,})\s*$", y): out.append(blocco("riga", liv=liv)); continue
        m = re.match(r"!\[([^\]]*)\]\((?:<([^>]*)>|([^)\s]*)[^)]*)\)\s*$", y)
        if m: out.append(blocco("img", _via(m[1].replace("&#93;", "]").replace("&amp;", "&")), dati=m[2] or m[3] or "", liv=liv)); continue
        if y.startswith(">"):
            m = re.match(r"> ?\[!\w+\] ?(.*)$", y); k = [m[1] if m else re.sub(r"^> ?", "", y)]
            while i < len(rr) and rr[i].lstrip(" \t").startswith(">") and not re.match(r"\s*> ?\[!\w+\]", rr[i]): k.append(re.sub(r"^\s*> ?", "", rr[i])); i += 1
            out.append(blocco("avviso" if m else "cita", "\n".join(_via(re.sub(r"^\\(?=\[!)", "", z)) for z in k), liv=liv)); continue
        if y.startswith("|") and i < len(rr) and re.match(r"\s*\|?[\s:|-]*-[\s:|-]*$", rr[i]):
            q = [_celle(y)]; i += 1
            while i < len(rr) and rr[i].lstrip().startswith("|"): q.append(_celle(rr[i])); i += 1
            c = max(1, max(len(z) for z in q)); out.append(blocco("tabella", dati=json.dumps([z + [""] * (c - len(z)) for z in q], ensure_ascii=False), liv=liv)); continue
        k = [_di(y)]      # testo: va avanti fino alla riga vuota o a un altro segno
        while i < len(rr) and rr[i].strip():
            z = rr[i]; z = z[n:] if z[:n].strip() == "" else z.lstrip(" \t")
            if z != "<br>" and not z.startswith("\\") and SEGNO.match(z) and not z[:1].isspace(): break
            k.append(_di(z)); i += 1
        out.append(blocco("testo", "\n".join(k), liv=liv))
    return out


def leggi(testo):
    testo = testo.replace("\r\n", "\n").removeprefix("\ufeff"); d = {}; m = re.match(r"---\n(.*?)\n---(?:\n|$)", testo, re.S)
    if m and re.search(r"^\w+:", m[1], re.M):
        for r in m[1].split("\n"):
            k, s, v = r.partition(":")
            if s: d[k.strip()] = v.strip()
        testo = testo[m.end():]
    return d, leggi_blocchi(testo)


def scrivi(d, bb):
    altre = [k for k in d if k not in CHIAVI and re.fullmatch(r"\w+", k)]      # righe messe da altri programmi: restano
    return "---\n" + "".join(f"{k}: {' '.join(str(d[k]).split())}\n" for k in (*CHIAVI, *altre) if str(d.get(k) or "") != "") + "---\n\n" + scrivi_blocchi(bb)


def in_chiaro(bb):
    """il testo di una pagina senza segni, una riga per blocco"""
    r = []
    for b in bb:
        if b["t"] in ("tabella", "bacheca"):
            try: q = json.loads(b["dati"] or "[]"); r += [" · ".join(str(c) for c in z) for z in q] if b["t"] == "tabella" else [c["nome"] + ": " + ", ".join(c["schede"]) for c in q]
            except (ValueError, KeyError, TypeError): pass
        elif b["x"].strip(): r.append(re.sub(r"\*\*|`|\[\[|\]\]|(?<!\w)[*_]|[*_](?!\w)", "", b["x"]))
    return "\n".join(r)


def _senso():
    s = importlib.util.spec_from_file_location("senso", os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "astro", "senso.py")); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
S = _senso()


def parole(t): return {w for w in re.findall(r"[^\W\d_]{4,}", t.lower()) if w not in VUOTE}
def nome_file(t): return re.sub(r"\s+", " ", re.sub(r'[\x00-\x1f/\\:*?"<>|]', " ", t)).strip(" .")[:80].encode()[:200].decode("utf-8", "ignore").strip() or "Pagina"
def titolo_pulito(t): return " ".join(re.sub(r"[\[\]]", "", t).split())[:120]


class Casa:
    S = S
    def __init__(s, cartella): s.d = cartella; s.m = {}; s.r = {}

    def radici(s, p):
        """le radici di una pagina, rifatte solo se è cambiata"""
        k = (p["time"], len(p["testo"]), p["titolo"]); v = s.r.get(p["path"])
        if not v or v[0] != k:
            r = set(S.radici(p["titolo"]))
            for x in p["testo"].split("\n"): r |= S.radici(x)
            v = s.r[p["path"]] = (k, frozenset(r))
        return v[1]

    def _pagina(s, n, st):
        with open(os.path.join(s.d, n), encoding="utf-8", errors="replace") as f: testo = f.read(3_000_000)
        d, bb = leggi(testo); c = in_chiaro(bb)
        try: o = float(d.get("ordine") or 0)
        except ValueError: o = 0.0
        return {"id": d.get("id") or hashlib.sha256(n.encode()).hexdigest()[:8], "titolo": titolo_pulito(d.get("titolo") or "") or n[:-3], "icona": re.sub(r"[^\w-]", "", d.get("icona") or "") or "f-scritto", "colore": d.get("colore") or "blu", "padre": d.get("padre") or "",
                "preferita": (d.get("preferita") or "") == "sì", "ordine": o, "creata": d.get("creata") or "", "file": n, "path": os.path.join(s.d, n), "time": int(st.st_mtime), "testo": c, "punti": [x.strip()[:90] for x in c.split("\n") if x.strip()][:4],
                "legami": list(dict.fromkeys(LEGAME.findall(testo)))}

    def elenco(s):
        """tutte le pagine, nell'ordine dell'albero. Rilegge solo quelle cambiate"""
        nuovo, visti, out = {}, set(), []
        try: nn = sorted(os.listdir(s.d))
        except OSError: nn = []
        for n in nn:
            if not n.endswith(".md") or n.startswith("."): continue
            try:
                st = os.stat(os.path.join(s.d, n)); k = (st.st_mtime_ns, st.st_size); v = s.m.get(n); nuovo[n] = v if v and v[0] == k else (k, s._pagina(n, st))
            except OSError: continue
            p = dict(nuovo[n][1])
            if p["id"] in visti: p["id"] = hashlib.sha256(n.encode()).hexdigest()[:8]      # un file copiato a mano: è un'altra pagina
            visti.add(p["id"]); out.append(p)
        s.m = nuovo; padri = {p["id"]: p["padre"] for p in out}
        for p in out:
            q, giro = p["padre"], {p["id"]}
            while q in padri and q not in giro: giro.add(q); q = padri[q]
            if p["padre"] not in padri or q in giro: p["padre"] = ""; padri[p["id"]] = ""      # il padre non c'è più, o è un giro
        return sorted(out, key=lambda p: (p["ordine"], p["titolo"].lower()))

    def trova(s, i): return next((p for p in s.elenco() if p["id"] == i), None)
    def per_titolo(s, t): t = titolo_pulito(t).lower(); return next((p for p in s.elenco() if p["titolo"].lower() == t), None)

    def libero(s, titolo, salvo=""):
        """un titolo che non c'è già: i collegamenti vanno per titolo"""
        ci = {p["titolo"].lower() for p in s.elenco() if p["id"] != salvo} | {p["file"][:-3].lower() for p in s.elenco() if p["id"] != salvo}; t, k = titolo, 2
        while t.lower() in ci or nome_file(t).lower() in ci: t = f"{titolo} {k}"; k += 1
        return t

    def apri(s, i):
        p = s.trova(i)
        if not p: return None
        with open(p["path"], encoding="utf-8", errors="replace") as f: testo = f.read()
        d, bb = leggi(testo); return p, d, bb, testo

    def scrivi(s, p, testo):
        os.makedirs(s.d, exist_ok=True); t = f"{p}.orbita-{os.getpid()}"
        with open(t, "w", encoding="utf-8", newline="") as f: f.write(testo); f.flush(); os.fsync(f.fileno())
        if os.path.exists(p): os.chmod(t, os.stat(p).st_mode & 0o777)
        os.replace(t, p)

    def crea(s, titolo, padre="", icona="f-scritto", colore="blu", bb=(), salva=None):
        t = s.libero(titolo_pulito(titolo) or "Senza titolo"); i = secrets.token_hex(4); fratelli = [p["ordine"] for p in s.elenco() if p["padre"] == padre]
        d = {"titolo": t, "id": i, "icona": icona, "colore": colore, "padre": padre, "ordine": f"{max(fratelli, default=0) + 1:g}", "creata": time.strftime("%Y-%m-%d")}
        (salva or s.scrivi)(os.path.join(s.d, nome_file(t) + ".md"), scrivi(d, list(bb) or [blocco()])); return i

    def cambia(s, i, salva=None, **k):
        """cambia una riga dell'intestazione (icona, colore, padre, ordine, preferita) senza toccare il resto"""
        p, d, bb, _ = s.apri(i)
        for a, v in {"titolo": p["titolo"], "id": i, **d, "creata": d.get("creata") or time.strftime("%Y-%m-%d", time.localtime(p["time"])), **k}.items(): d[a] = v
        (salva or s.scrivi)(p["path"], scrivi(d, bb))

    def rinomina(s, i, titolo, salva=None):
        """cambia titolo e nome del file, e sistema i [[collegamenti]] nelle altre pagine → (titolo, vecchia strada, nuova strada)"""
        p, d, bb, _ = s.apri(i); vecchio = p["titolo"]; t = titolo_pulito(titolo)
        if not t or t == vecchio: return vecchio, p["path"], p["path"]
        t = s.libero(t, i); salva = salva or s.scrivi; salva(p["path"], scrivi({**d, "titolo": t, "id": i}, bb)); q = os.path.join(s.d, nome_file(t) + ".md")
        if q != p["path"] and (not os.path.exists(q) or os.path.samefile(q, p["path"])): os.rename(p["path"], q)
        else: q = p["path"]
        for a in s.elenco():
            if any(x.strip().lower() == vecchio.lower() for x in a["legami"]):
                with open(a["path"], encoding="utf-8") as f: x = f.read()
                salva(a["path"], LEGAME.sub(lambda m: f"[[{t}]]" if m[1].strip().lower() == vecchio.lower() else m[0], x))
        return t, p["path"], q

    def sotto(s, i):
        """la pagina e tutte quelle dentro"""
        L = s.elenco(); r = [i]
        for x in r: r += [p["id"] for p in L if p["padre"] == x and p["id"] not in r]
        return [p for x in r for p in L if p["id"] == x]

    def cerca(s, frase, quante=20):
        """prima le pagine con le parole scritte così, poi quelle che dicono la stessa cosa con altre parole («cani» trova «cagnolino»)"""
        w = re.findall(r"\w+", frase.lower()); q = [(x, S.radici(x)) for x in w]
        def voto(p):
            t, c = p["titolo"].lower(), p["testo"].lower()
            if all(x in t or x in c for x in w): return 100 + sum(5 * (x in t) + min(4, c.count(x)) for x in w)
            r = s.radici(p); n = [1 if x in t or x in c or not k else min(S.quanto(y, r) for y in k) for x, k in q]
            return sum(n) + S.voto(set().union(*(k for _, k in q)), S.radici(p["titolo"])) if all(n) else 0
        v = [(voto(p), p) for p in s.elenco()] if w else []
        return [p for n, p in sorted((x for x in v if x[0]), key=lambda x: -x[0])[:quante]]

    def pezzi(s, frase, quanti=8):
        """le righe che c'entrano con la frase → [(voto, titolo, sezione, riga)]"""
        w = S.radici(frase); r = []
        if not [x for x in w if x not in S.LEGGERE and not x.isdigit()]: return r      # «quanto fa 12 per 7» non parla di nessuna pagina
        L = s.elenco(); peso = S.Peso(s.radici(p) for p in L); serve = max(peso(x) for x in w) * .5
        for p in L:
            if not any(S.quanto(x, s.radici(p)) for x in w): continue
            t = S.radici(p["titolo"]); capo = ""; kc = frozenset(); n = s.titoletti(p)
            for x in p["testo"].split("\n"):
                if x.strip() in n: capo = x.strip(); kc = S.radici(capo); continue
                k = S.radici(x); a = S.voto(w, k, peso); v = max(a, .6 * S.voto(w, kc, peso), .5 * S.voto(w, t, peso)) + .2 * min(1, a) if k else 0      # sotto «Regali» vale anche la riga che non lo ripete
                if v >= serve: r.append((v - len(x) / 4000, p["titolo"], capo, x.strip()))
        return sorted(r, key=lambda z: -z[0])[:quanti]

    def titoletti(s, p):
        try:
            with open(p["path"], encoding="utf-8", errors="replace") as f: return {re.sub(r"\*\*|`|\[\[|\]\]", "", x[1]).strip() for x in re.finditer(r"^#{1,3} (.+)$", f.read(3_000_000), re.M)}
        except OSError: return set()

    def contesto(s, frase, spazio=700):
        """i pezzi di pagina che c'entrano con la domanda: li legge Astro, solo se la persona l'ha acceso"""
        out, k = [], 0
        for _, t, capo, x in s.pezzi(frase):
            x = f"- dalla pagina «{t}»{f', {capo}' if capo else ''}: {x[:220]}"
            if k + len(x) <= spazio: out.append(x); k += len(x) + 1
        return "\n".join(out)

    def simili(s, i, quante=4):
        """le pagine che parlano delle stesse cose e non sono ancora collegate"""
        L = s.elenco(); io = next((p for p in L if p["id"] == i), None)
        if not io or len(L) > 1500: return []
        mie = s.radici(io); peso = S.Peso(s.radici(p) for p in L); gia = {x.strip().lower() for x in io["legami"]}; r = []
        for p in L:
            if p["id"] in (i, io["padre"]) or p["padre"] == i or p["titolo"].lower() in gia or any(x.strip().lower() == io["titolo"].lower() for x in p["legami"]): continue
            k = s.radici(p); c = mie & k - S.LEGGERE; v = sum(peso(x) for x in c) / (1 + min(len(mie), len(k))) ** .5
            if len(c) >= 2 and v >= .9: r.append((v, p))
        return [p for v, p in sorted(r, key=lambda z: -z[0])[:quante]]

    def aggiungi(s, i, testo, capo=""):
        """una riga in fondo alla pagina, come le altre: se finisce con una lista di cose da fare, un'altra da fare. capo = il titoletto sotto cui metterla"""
        p, d, bb, _ = s.apri(i)
        while bb and bb[-1]["t"] == "testo" and not bb[-1]["x"].strip(): bb.pop()
        if capo and capo not in [b["x"] for b in bb if b["t"] == "h3"][-1:]: bb.append(blocco("h3", capo))
        bb.append(blocco(bb[-1]["t"] if bb and bb[-1]["t"] in ("fare", "numero") else "punto", testo)); d = {"titolo": p["titolo"], "id": i, **d}; s.scrivi(p["path"], scrivi(d, bb))


def _senza_segni(t): return " ".join(re.sub(r"[\W_]+", " ", t.lower()).split())


def mappa(pagine, fatti=(), progetti=()):
    """le stelle del cervello: pagine e ricordi, con i collegamenti scritti, quelli fra pagina e sottopagina e quelli per parole in comune"""
    N = [{"id": p["id"], "tipo": "pagina", "titolo": p["titolo"], "gruppo": p["padre"], "colore": p["colore"], "punti": p["punti"], "testo": (p["titolo"] + " " + p["testo"]).lower()[:4000], "legami": []} for p in pagine]
    N += [{"id": f"r{f['id']}", "tipo": "ricordo", "titolo": f["testo"][:80], "gruppo": "", "colore": "arancio", "punti": [f["testo"]] if len(f["testo"]) > 40 else [], "testo": f["testo"].lower(), "legami": []} for f in fatti]
    primo = len(N); N += [{"id": p["id"], "tipo": "progetto", "titolo": p["nome"], "gruppo": "", "colore": "rosa", "punti": [x for x in (p.get("parla", "")[:140], " · ".join(x for x in (p["lingua"], p["ramo"]) if x), p["ultimo"]) if x],
           "testo": (p["nome"] + " " + _senza_segni(p["nome"]) + " " + p["lingua"] + " " + p.get("parla", "")).lower(), "legami": []} for p in progetti]
    tit = {p["titolo"].lower(): i for i, p in enumerate(pagine)}; ids = {p["id"]: i for i, p in enumerate(pagine)}; nome = {p["id"]: p["titolo"] for p in pagine}
    for n in N: n["gruppo"] = nome.get(n["gruppo"], "")
    def lega(a, b, che):
        if a != b and all(x[0] != b for x in N[a]["legami"]): N[a]["legami"].append([b, che]); N[b]["legami"].append([a, che])
    for i, p in enumerate(pagine):
        for x in p["legami"]:
            if x.strip().lower() in tit: lega(i, tit[x.strip().lower()], "scritto")
    for i, p in enumerate(pagine):
        if p["padre"] in ids: lega(i, ids[p["padre"]], "dentro")
    P = [f" {_senza_segni(n['testo'])} " for n in N[:primo]] if progetti else []      # chi nomina un progetto gli è collegato
    for j, p in enumerate(progetti, primo):
        n = _senza_segni(p["nome"])
        for i, t in enumerate(P):
            if len(n) > 3 and f" {n} " in t: lega(i, j, "scritto")
        for k, q in enumerate(progetti, primo):
            if p["cartella"].startswith(q["cartella"] + "/"): lega(j, k, "dentro")
    W = [parole(n["testo"]) for n in N]; df = {}
    for w in W:
        for x in w: df.setdefault(x, []).append(0)
    dove = {}
    for i, w in enumerate(W):
        for x in w:
            if 2 <= len(df[x]) <= max(3, len(N) // 12): dove.setdefault(x, []).append(i)
    pesi = {}
    for v in dove.values():
        for a in v:
            for b in v:
                if a < b: pesi[a, b] = pesi.get((a, b), 0) + 1 / len(v)
    quanti = {}
    for (a, b), v in sorted(pesi.items(), key=lambda z: -z[1]):
        serve = .5 if "ricordo" in (N[a]["tipo"], N[b]["tipo"]) else .9
        if v >= serve and quanti.get(a, 0) < 3 and quanti.get(b, 0) < 3: lega(a, b, "parole"); quanti[a] = quanti.get(a, 0) + 1; quanti[b] = quanti.get(b, 0) + 1
    return N
