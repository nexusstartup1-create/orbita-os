#!/usr/bin/env python3
"""Prepara i dati del mappamondo della configurazione iniziale (Mappamondo.qml):
  mappamondo/terra.js      coste, confini, paesi, città dei fusi (un file solo, letto quando serve)
  mappamondo/nomi/XX.json  i nomi dei paesi e delle città dei fusi, in ogni lingua tradotta di Orbita
  mappamondo/{mare,luce}.png   la palla: il mare sotto e l'ombra sopra la terra

Fonti, tutte senza rete:
  Natural Earth 1:110m, «Admin 0 – Countries» — pubblico dominio (naturalearthdata.com). Made with Natural Earth.
  zone.tab e iso3166.tab del tz database — pubblico dominio.
  Nomi: Unicode CLDR attraverso ICU — © Unicode, Inc., licenza Unicode (unicode.org/license.txt).

Vuole la ICU di Debian (libicu76) e Python 3.9+; dalla cartella di Orbita, con l'immagine delle prove:
  docker run --rm --network none -v "$PWD:/w" -v CARTELLA_DEL_GEOJSON:/mappa:ro --entrypoint python3 orbita-prove-nuova \
    -I /w/strumenti/mappamondo.py /mappa/ne_110m_admin_0_countries.geojson

I codici sono quelli ISO 3166 / ONU, come in iso3166.tab: Cipro e Somalia intere, la Crimea con l'Ucraina, la Guiana
francese e le Svalbard per conto loro. In più c'è il Kosovo (XK), che la lista ISO non ha."""
import ctypes, datetime, glob, json, math, os, re, struct, sys, zlib, zoneinfo
from collections import defaultdict

QUI = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FUORI = os.path.join(QUI, "config/includes.chroot/etc/skel/.config/quickshell/orbita/mappamondo")
LINGUE = os.path.join(QUI, "config/includes.chroot/usr/share/orbita/lingue/elenco.json")
ZI = "/usr/share/zoneinfo/"
# la città da proporre per prima dove zone.tab non comincia dalla più popolosa
PRIMA = {"BR": "America/Sao_Paulo", "AU": "Australia/Sydney", "RU": "Europe/Moscow", "CA": "America/Toronto", "ID": "Asia/Jakarta",
         "KZ": "Asia/Almaty", "CD": "Africa/Kinshasa", "GL": "America/Nuuk", "PT": "Europe/Lisbon", "ES": "Europe/Madrid", "CL": "America/Santiago",
         "MX": "America/Mexico_City", "AR": "America/Argentina/Buenos_Aires", "CN": "Asia/Shanghai", "NZ": "Pacific/Auckland", "US": "America/New_York",
         "EC": "America/Guayaquil", "MN": "Asia/Ulaanbaatar", "PF": "Pacific/Tahiti", "UA": "Europe/Kyiv", "KI": "Pacific/Tarawa", "FM": "Pacific/Pohnpei", "PG": "Pacific/Port_Moresby"}
# fra le città con lo stesso orario, quella che la gente conosce
NOTE = {"America/Winnipeg", "America/Edmonton", "America/Manaus", "America/Rio_Branco", "Australia/Adelaide", "America/Hermosillo"}
# altri modi di chiamarli, per la ricerca
ANCHE = {"US": "usa america", "GB": "uk inghilterra england scozia scotland galles wales gran bretagna great britain", "NL": "olanda holland", "CZ": "repubblica ceca czech republic",
         "AE": "dubai abu dhabi emirates uae", "MM": "birmania burma", "VA": "vaticano holy see santa sede", "CI": "ivory coast", "TR": "turkey turchia", "SZ": "swaziland", "MK": "macedonia",
         "CD": "drc zaire", "KR": "corea", "KP": "corea", "CV": "cape verde", "TL": "east timor", "IE": "eire", "BY": "bielorussia"}


# ── geometria ──
def vett(lon, lat):
    a, b = math.radians(lon), math.radians(lat)
    return (math.cos(b) * math.cos(a), math.cos(b) * math.sin(a), math.sin(b))


def ang(a, b): return math.acos(max(-1, min(1, sum(p * q for p, q in zip(a, b)))))


def cappello(pts):
    """Il cerchio più piccolo (quasi) che contiene i punti: centro e raggio in radianti."""
    c = [sum(p[i] for p in pts) for i in range(3)]
    for k in range(1, 400):
        n = math.sqrt(sum(v * v for v in c)); c = [v / n for v in c]
        lontano = max(pts, key=lambda p: ang(c, p)); c = [v + (w - v) / (k + 1) for v, w in zip(c, lontano)]
    n = math.sqrt(sum(v * v for v in c)); c = tuple(v / n for v in c)
    return c, max(ang(c, p) for p in pts)


def area(r): return abs(sum((b[0] - a[0]) * (math.sin(math.radians(a[1])) + math.sin(math.radians(b[1]))) for a, b in zip(r, r[1:] + r[:1]))) / 2


def terra(geojson):
    paesi = defaultdict(list)      # codice → anelli, come liste di punti (lon, lat)
    for f in json.load(open(geojson, encoding="utf-8"))["features"]:
        p, g = f["properties"], f["geometry"]
        a3 = p["ADM0_A3"]
        cod = {"FRA": "FR", "NOR": "NO", "KOS": "XK", "CYN": "CY", "SOL": "SO"}.get(a3, p["ISO_A2"])
        assert re.fullmatch("[A-Z]{2}", cod), a3
        for poli in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            for anello in poli:
                r = [(180.0 if x <= -180 else round(x, 3), round(y, 3)) for x, y in anello]
                xs, ys = [q[0] for q in r], [q[1] for q in r]; c = cod
                if a3 == "RUS" and 32 < min(xs) and max(xs) < 37 and min(ys) > 44 and max(ys) < 47: c = "UA"
                if a3 == "FRA" and max(xs) < -50: c = "GF"
                if a3 == "NOR" and min(ys) > 74: c = "SJ"
                if a3 == "ATA": r = [q for q in r if q[1] > -89.9]      # niente taglio fino al polo
                paesi[c].append([q for i, q in enumerate(r) if i == 0 or q != r[i - 1]])
    # i lati, con di chi sono: due volte lo stesso paese (Russia a 180°) = cucitura da togliere
    lati = defaultdict(lambda: defaultdict(int))
    for c, rr in paesi.items():
        for r in rr:
            for a, b in zip(r, r[1:] + r[:1]):
                if a != b: lati[(min(a, b), max(a, b))][c] += 1
    di = {l: tuple(sorted(c for c, n in v.items() if n % 2)) for l, v in lati.items()}
    di = {l: v for l, v in di.items() if v}
    vicini = defaultdict(list)
    for a, b in di: vicini[a].append(b); vicini[b].append(a)
    lato = lambda a, b: di[(min(a, b), max(a, b))]
    nodo = {p for p, v in vicini.items() if len(v) != 2 or lato(p, v[0]) != lato(p, v[1])}
    archi, fatti = [], set()
    def cammina(a, b):
        chi, arco = lato(a, b), [a]
        while True:
            fatti.add((min(a, b), max(a, b))); arco.append(b)
            if b in nodo or b == arco[0]: break
            v = vicini[b]; a, b = b, v[0] if v[1] == a else v[1]
        archi.append((chi, arco))
    for p in sorted(nodo):
        for q in sorted(vicini[p]):
            if (min(p, q), max(p, q)) not in fatti: cammina(p, q)
    for a, b in sorted(di):
        if (a, b) not in fatti: cammina(a, b)
    def anelli(quali):
        """Unisce gli archi in anelli chiusi: [indice, con segno ~ se al contrario]."""
        capi, out = defaultdict(list), []
        for i in quali: capi[archi[i][1][0]].append(i); capi[archi[i][1][-1]].append(i)
        resta = set(quali)
        for i in quali:
            if i not in resta: continue
            resta.discard(i); giro, inizio, fine = [i], archi[i][1][0], archi[i][1][-1]
            while fine != inizio:
                j = next(k for k in capi[fine] if k in resta); resta.discard(j)
                dritto = archi[j][1][0] == fine; giro.append(j if dritto else ~j); fine = archi[j][1][-1 if dritto else 0]
            out.append(giro)
        return out
    coste = anelli([i for i, (chi, _) in enumerate(archi) if len(chi) == 1])
    confini = [i for i, (chi, _) in enumerate(archi) if len(chi) > 1]
    pp = {}
    for c, rr in paesi.items():
        # per inquadrarlo contano solo i pezzi grandi: le isole lontane no
        grande = max(area(r) for r in rr); pts = [vett(*q) for r in rr if area(r) > grande * 0.08 for q in r]
        pp[c] = (anelli([i for i, (chi, _) in enumerate(archi) if c in chi]), cappello(pts))
    return [a for _, a in archi], coste, confini, pp


def scrivi_arco(a):
    """Punti in centesimi di grado, a differenze; i lati lunghi si spezzano (il 49° parallelo dev'essere un parallelo)."""
    f = [a[0]]
    for p, q in zip(a, a[1:]):
        dx = (q[0] - p[0] + 540) % 360 - 180; dy = q[1] - p[1]
        n = max(1, math.ceil(max(abs(dx) * math.cos(math.radians((p[1] + q[1]) / 2)), abs(dy)) / 2.5))
        f += [(p[0] + dx * k / n, p[1] + dy * k / n) for k in range(1, n + 1)]
    out, px, py = [], 0, 0
    for x, y in f:
        x, y = round(x * 100), round(y * 100); out += [x - px, y - py]; px, py = x, y
    return " ".join(map(str, out)), len(f)


# ── fusi ──
def gradi(s):
    m = re.fullmatch(r"([+-])(\d{2,3})(\d\d)(\d\d)?", s); v = int(m[2]) + int(m[3]) / 60 + int(m[4] or 0) / 3600
    return -v if m[1] == "-" else v


def fusi():
    per = defaultdict(list)
    for r in open(ZI + "zone.tab", encoding="utf-8"):
        if r[0] == "#": continue
        c, dove, z = r.rstrip("\n").split("\t")[:3]; m = re.fullmatch(r"([+-]\d+)([+-]\d+)", dove)
        per[c].append((z, round(gradi(m[1]), 2), round(gradi(m[2]), 2)))
    per["XK"] = [("Europe/Belgrade", 42.67, 21.17)]
    t0 = datetime.datetime(2026, 12, 1, tzinfo=datetime.timezone.utc)
    def firma(z): i = zoneinfo.ZoneInfo(z); return tuple((t0 + datetime.timedelta(days=5 * k)).astimezone(i).utcoffset() for k in range(150))
    out = {}
    for c, zz in per.items():
        pos = {z[0]: i for i, z in enumerate(zz)}
        zz = [z for z in zz if (c, z[0]) != ("UA", "Europe/Simferopol")]      # l'Ucraina ha un orario solo
        zz.sort(key=lambda z: (z[0] != PRIMA.get(c), z[0] not in NOTE)); visti, l = set(), []
        for z in zz:                 # una città per ogni orario diverso, non una per ogni riga della tabella
            s = firma(z[0])
            if s not in visti: visti.add(s); l.append(z)
        # la prima resta prima, le altre nell'ordine di zone.tab, che segue la carta
        out[c] = l[:1] + sorted(l[1:], key=lambda z: pos[z[0]])
    return out


# ── nomi, dalla ICU ──
class Icu:
    def __init__(s):
        f = sorted(glob.glob("/usr/lib/*/libicui18n.so.*"))[-1]; s.v = re.search(r"so\.(\d+)", f)[1]
        s.uc, s.i18 = ctypes.CDLL(f.replace("i18n", "uc"), ctypes.RTLD_GLOBAL), ctypes.CDLL(f)
    def fn(s, lib, n, res=ctypes.c_int32): f = getattr(lib, f"{n}_{s.v}"); f.restype = res; return f
    def lingua(s, loc):
        e, P = ctypes.c_int(0), ctypes.c_void_p
        def apri(corto):
            ctx = (ctypes.c_int * 2)(0x103, 0x201 if corto else 0x200)      # per un elenco; nome corto o intero
            return P(s.fn(s.i18 if hasattr(s.i18, f"uldn_openForContext_{s.v}") else s.uc, "uldn_openForContext", P)(loc.encode(), ctx, 2, ctypes.byref(e)))
        lib = s.i18 if hasattr(s.i18, f"uldn_openForContext_{s.v}") else s.uc
        intero, corto = apri(False), apri(True); reg = s.fn(lib, "uldn_regionDisplayName")
        def paese(c):
            b = ctypes.create_string_buffer(400); e.value = 0
            n = reg(corto if c in ("HK", "MO", "PS") else intero, c.encode(), b, 200, ctypes.byref(e)); return b.raw[:n * 2].decode("utf-16-le")
        def citta(z):
            e.value = 0; tz = z.encode("utf-16-le") + b"\0\0"; pat = "VVV".encode("utf-16-le") + b"\0\0"
            d = P(s.fn(s.i18, "udat_open", P)(-2, -2, loc.encode(), tz, -1, pat, -1, ctypes.byref(e)))
            b = ctypes.create_string_buffer(400); n = s.fn(s.i18, "udat_format")(d, ctypes.c_double(1.8e12), b, 200, None, ctypes.byref(e)); return b.raw[:n * 2].decode("utf-16-le")
        return paese, citta
    def nativo(s, c):
        b = ctypes.create_string_buffer(100); e = ctypes.c_int(0); s.fn(s.uc, "uloc_addLikelySubtags")(f"und_{c}".encode(), b, 100, ctypes.byref(e)); return s.lingua(b.value.decode())[0](c)


# ── la palla ── liscia e opaca, luce in alto a sinistra come gli altri oggetti 3D
def png(nome, lato, colore):
    righe = bytearray()
    for y in range(lato):
        righe.append(0)
        for x in range(lato):
            px, py = (x + 0.5) / lato * 2 - 1, (y + 0.5) / lato * 2 - 1; r = math.hypot(px, py)
            copre = max(0, min(1, (1 - r) * lato / 2 + 0.5))
            z = math.sqrt(max(0, 1 - r * r)); d = px * -0.42 + py * -0.55 + z * 0.722
            retino = ((x * 7 + y * 13) % 17) / 17 - 0.5      # toglie le bande dalle sfumature
            q = colore(max(0, d), z, retino); righe += bytes(max(0, min(255, round(v))) for v in (*q[:3], q[3] * copre * 255))
    pezzo = lambda t, d: struct.pack(">I", len(d)) + t + d + struct.pack(">I", zlib.crc32(t + d))
    open(os.path.join(FUORI, nome), "wb").write(b"\x89PNG\r\n\x1a\n" + pezzo(b"IHDR", struct.pack(">IIBBBBB", lato, lato, 8, 6, 0, 0, 0)) + pezzo(b"IDAT", zlib.compress(bytes(righe), 9)) + pezzo(b"IEND", b""))


def mare(d, z, k):
    a, b = (30, 84, 214), (74, 146, 252); t = d ** 1.1; return [p + (q - p) * t + k for p, q in zip(a, b)] + [1]


def luce(d, z, k):
    """Sopra la terra: scurisce il lato in ombra e il bordo, schiarisce appena dove batte la luce."""
    ombra = 0.50 * (1 - min(1, d / 0.8)) ** 1.5 + 0.16 * (1 - z) ** 3; chiaro = 0.20 * max(0, (d - 0.78) / 0.22) ** 2
    if chiaro > ombra: return (255, 255, 255, max(0, chiaro - ombra + k / 255))
    return (12, 30, 104, max(0, ombra - chiaro + k / 255))


def main():
    os.makedirs(os.path.join(FUORI, "nomi"), exist_ok=True)
    archi, coste, confini, pp = terra(sys.argv[1]); zz = fusi()
    codici = [r.split("\t")[0] for r in open(ZI + "iso3166.tab", encoding="utf-8") if r[0] != "#"] + ["XK"]
    icu = Icu(); testi, punti = zip(*map(scrivi_arco, archi)); P = {}
    for c in codici:
        z = zz.get(c) or []
        if c in pp: anelli, (v, raggio) = pp[c]
        elif z: anelli, v, raggio = [], vett(z[0][2], z[0][1]), 0.02
        else: anelli, v, raggio = [], None, 0          # BV, HM: isole senza abitanti né fuso
        if v is None: continue
        lon, lat = round(math.degrees(math.atan2(v[1], v[0])), 1), round(math.degrees(math.asin(v[2])), 1)
        P[c] = [anelli, lon, lat, round(raggio, 3), z, (icu.nativo(c) + " " + ANCHE.get(c, "")).strip().lower()]
    j = lambda o: json.dumps(o, ensure_ascii=False, separators=(",", ":"))
    with open(os.path.join(FUORI, "terra.js"), "w", encoding="utf-8") as f:
        f.write("""// Scritto da strumenti/mappamondo.py: non modificare a mano.
// Made with Natural Earth (1:110m Admin 0 – Countries, pubblico dominio, naturalearthdata.com).
// Fusi e città: tz database, zone.tab (pubblico dominio). Nomi: Unicode CLDR, © Unicode, Inc., licenza Unicode.
.pragma library
// linee in centesimi di grado, a differenze (lon lat lon lat…)
""")
        f.write("var ARCHI = " + j("|".join(testi)) + ";\n// anelli di linee: ~n = la linea n al contrario\n")
        f.write("var COSTE = " + j(coste) + ";\nvar CONFINI = " + j(confini) + ";\n// codice: [anelli, lon e lat del centro, raggio in radianti, [[fuso, lat, lon]…], altri nomi per la ricerca]\n")
        f.write("var PAESI = " + j(P) + ";\n")
    citta = sorted({z[0] for v in P.values() if len(v[4]) > 1 for z in v[4]}); tot = 0
    for l in json.load(open(LINGUE, encoding="utf-8")):
        if not l[5]: continue
        paese, cit = icu.lingua(l[2]); n = {c: paese(c) for c in P}
        with open(os.path.join(FUORI, "nomi", l[0] + ".json"), "w", encoding="utf-8") as f: tot += f.write(j({"paesi": n, "citta": {z: cit(z) for z in citta}}))
    png("mare.png", 720, mare); png("luce.png", 720, luce)
    print(len(P), "paesi,", len(archi), "linee,", sum(punti), "punti,", len(coste), "coste;", os.path.getsize(os.path.join(FUORI, "terra.js")) // 1024, "KB; nomi", tot // 1024, "K caratteri")
    print({c: [z[0].split("/")[-1] for z in v[4]] for c, v in P.items() if len(v[4]) > 1}); print("saltati:", set(codici) - set(P))


if __name__ == "__main__": main()
