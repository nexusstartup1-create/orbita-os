"""ffmpeg tenuto a bada, e i file che entrano: che cosa sono, copia leggera, miniature, onda.
Mai una shell: sempre una lista di argomenti, e i nomi dei file passano come «file:/percorso/intero», così non possono diventare opzioni.
Si leggono solo file (niente rete) e solo formati video e audio veri: una playlist che ne nomina altri non si apre."""
import array, hashlib, json, os, select, shutil, subprocess, tempfile, threading, time

CACHE = os.path.expanduser("~/.cache/orbita/monta")
FORMATI = "mov,matroska,webm,avi,mpegts,mpeg,mpegvideo,flv,asf,ogg,wav,w64,mp3,flac,aac,aiff,caf,amr,gif,dv,mxf,ape,wv,rm,3gp,ac3"
LEGGI = ["-protocol_whitelist", "file,pipe", "-format_whitelist", FORMATI]
SOLO = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-y"]
HDR = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p"
FOTO = (".png", ".jpg", ".jpeg", ".webp", ".bmp", ".tif", ".tiff", ".svg", ".avif", ".heic")
PICCHI = 100                                    # punti dell'onda al secondo
LATO = 8192

class Guasto(Exception): pass
class Fermato(Exception): pass
vivi, _chiave = set(), threading.Lock(); finito = False
SETPRIV = ["setpriv", "--pdeathsig", "KILL"] if shutil.which("setpriv") else []


def file(p): return "file:" + os.path.abspath(p)
def entra(p, *prima): return [*prima, *LEGGI, "-i", file(p)]
def lancia(args, gentile=False, **k):
    """se Monta muore, muore anche lui. Gli errori finiscono in un file, così nessuno resta bloccato a scriverli"""
    if finito: raise Fermato()
    err = tempfile.TemporaryFile(); q = subprocess.Popen([*SETPRIV, *(["nice", "-n", "12"] if gentile else []), *args], **{"stdin": subprocess.DEVNULL, "stdout": subprocess.PIPE, "stderr": err, "env": {**os.environ, "LC_ALL": "C.UTF-8"}, **k}); q.err = err
    with _chiave: vivi.add(q)
    return q
def errore(q):
    try: q.err.seek(max(0, q.err.seek(0, 2) - 3000)); return q.err.read().decode("utf-8", "replace").strip()
    except (OSError, ValueError): return ""
def spegni(q):
    if q.poll() is None: q.kill()
    for f in (q.stdin, q.stdout):
        try: f and f.close()
        except OSError: pass
    try: q.wait(5)
    except subprocess.TimeoutExpired: pass
    with _chiave: vivi.discard(q)
    q.err.close()
def spegni_tutti():
    global finito; finito = True
    with _chiave: L = list(vivi)
    for q in L:
        try: q.kill()
        except OSError: pass
def corri(args, entro=60, stallo=0, gentile=False, ferma=None, arriva=None, limite=1 << 28):
    """esegue fino in fondo e ritorna quello che ha scritto. «entro»: secondi in tutto (0 = senza limite); «stallo»: secondi senza dire niente"""
    q = lancia(args, gentile); fuori = bytearray(); t0 = ult = time.monotonic(); fd = q.stdout.fileno(); os.set_blocking(fd, False)
    try:
        while True:
            r, _, _ = select.select([fd], [], [], .2); ora = time.monotonic()
            if ferma is not None and ferma.is_set() or finito: raise Fermato()
            if r:
                b = os.read(fd, 1 << 18)
                if not b: break
                ult = ora
                if arriva: arriva(b)
                else:
                    fuori += b
                    if len(fuori) > limite: raise Guasto("troppi dati")
            if entro and ora - t0 > entro or stallo and ora - ult > stallo: raise Guasto("troppo lento")
        q.wait(10)
        if q.returncode: raise Guasto(errore(q) or f"ffmpeg {q.returncode}")
        return bytes(fuori)
    except subprocess.TimeoutExpired: raise Guasto("troppo lento") from None
    finally: spegni(q)


_note = {}
def chiave(p):
    """dal contenuto e non dal posto: un file spostato ritrova miniature e copia leggera già fatte"""
    s = os.stat(p); k = (p, s.st_size, s.st_mtime_ns, s.st_ino)
    if k not in _note:
        with open(p, "rb") as f: a = f.read(65536); f.seek(max(0, s.st_size - 65536)); b = f.read(65536)
        _note[k] = hashlib.sha256(f"{s.st_size}\0{s.st_mtime_ns}\0".encode() + a + b).hexdigest()[:24]
    return _note[k]
def cartella(k): d = os.path.join(CACHE, k); os.makedirs(d, mode=0o700, exist_ok=True); return d
def liberi(d):
    while d and not os.path.isdir(d): d = os.path.dirname(d)
    return shutil.disk_usage(d or "/").free
def _i(v, d=0):
    try: return int(v)
    except (TypeError, ValueError): return d
def _f(v, d=0.):
    try: v = float(v); return v if 0 <= v < 1e7 else d
    except (TypeError, ValueError): return d
def _r(v):
    try: a, b = str(v).split("/"); a, b = int(a), int(b); return [a, b] if a > 0 and b > 0 and a / b <= 1000 else None
    except ValueError: return None


def guarda(p):
    """che cos'è questo file? ritorna la scheda da tenere nel progetto, o Guasto"""
    if not os.path.isfile(p): raise Guasto("non c'è")
    s = os.stat(p); m = {"path": os.path.abspath(p), "rel": "", "nome": os.path.basename(p), "peso": s.st_size, "quando": int(s.st_mtime), "dur": 0., "zero": 0., "w": 0, "h": 0, "ritmo": [0, 1], "suono": False, "mono": False, "vi": 0, "ai": 0, "hdr": False, "righe": False, "matrice": "", "codec": ""}
    if p.lower().endswith(FOTO):
        from PySide6.QtGui import QImageReader, QImageIOHandler
        r = QImageReader(p); r.setAutoTransform(True); z = r.size()
        if not r.canRead() or (z.isValid() and z.width() * z.height() > 2e8): raise Guasto("foto illeggibile")
        w, h = (z.width(), z.height()) if z.isValid() else (0, 0)
        if r.transformation() & QImageIOHandler.Transformation.TransformationRotate90: w, h = h, w
        return {**m, "tipo": "foto", "w": w, "h": h}
    try: g = json.loads(corri(["ffprobe", "-v", "error", "-show_format", "-show_streams", "-of", "json", *LEGGI, "-i", file(p)], 25, limite=8 << 20))
    except ValueError: raise Guasto("illeggibile") from None
    st = g.get("streams") or []; dur = _f((g.get("format") or {}).get("duration"))
    v = next((x for x in st if x.get("codec_type") == "video" and not (x.get("disposition") or {}).get("attached_pic") and _i(x.get("width"))), None); a = next((x for x in st if x.get("codec_type") == "audio" and _i(x.get("channels"))), None)
    if a: m["suono"], m["ai"], m["mono"] = True, _i(a.get("index")), _i(a.get("channels")) == 1
    if v:
        w, h = _i(v.get("width")), _i(v.get("height")); sar = _r(str(v.get("sample_aspect_ratio", "1:1")).replace(":", "/")) or [1, 1]; k = sar[0] / sar[1]; w = round(w * (k if .1 < k < 10 else 1))
        if max(w, h) > LATO or min(w, h) < 2: raise Guasto("misura impossibile")
        gira = next((_f(abs(d.get("rotation", 0))) for d in v.get("side_data_list") or [] if isinstance(d.get("rotation"), (int, float))), 0)
        if round(gira) % 180 == 90: w, h = h, w
        q = _r(v.get("avg_frame_rate")) or _r(v.get("r_frame_rate")) or [30, 1]; dv = _f(v.get("duration")) or dur
        # il tempo zero è il primo fotogramma, anche se nel file il suono comincia un soffio prima
        try: zero = max(0., min(60., float(v.get("start_time", 0)) - float(g["format"].get("start_time", 0))))
        except (TypeError, ValueError): zero = 0.
        return {**m, "tipo": "video", "zero": zero, "vi": _i(v.get("index")), "w": w, "h": h, "ritmo": q, "dur": dv or 1 / (q[0] / q[1]), "hdr": v.get("color_transfer") in ("arib-std-b67", "smpte2084"), "righe": v.get("field_order") in ("tt", "bb", "tb", "bt"), "matrice": v.get("color_space") if v.get("color_space") in ("bt709", "smpte170m", "bt470bg", "bt2020nc") else "", "codec": str(v.get("codec_name", ""))[:30]}
    if a and (d := _f(a.get("duration")) or dur): return {**m, "tipo": "audio", "dur": d, "codec": str(a.get("codec_name", ""))[:30]}
    raise Guasto("né video né suono")


def matrice(m): return {"bt2020nc": "bt2020"}.get(m["matrice"], m["matrice"]) or ("bt709" if min(m["w"], m["h"]) >= 720 else "smpte170m")
def pesante(m):
    """su un computer di qualche anno fa questo non scorre da solo"""
    return m["tipo"] == "video" and (m["w"] * m["h"] > 1280 * 720 or m["codec"] not in ("h264", "mpeg4", "mjpeg", "gif") or m["hdr"] or m["righe"] or m["ritmo"][0] / m["ritmo"][1] > 31)
def leggera(m):
    """la copia leggera, se è pronta"""
    try: p = os.path.join(CACHE, chiave(m["path"]), "leggera.mp4"); return p if os.path.isfile(p) else None
    except OSError: return None
def fai_leggera(m, ferma, dice):
    d = cartella(chiave(m["path"])); p, t = os.path.join(d, "leggera.mp4"), os.path.join(d, "leggera.parte")
    if os.path.isfile(p): return p
    if liberi(d) < m["dur"] * 6e5 + 1.5e9: raise Guasto("spazio")
    k = min(1, 540 / min(m["w"], m["h"])); w, h = (max(2, round(x * k / 2) * 2) for x in (m["w"], m["h"]))
    f = (["bwdif=deint=interlaced"] if m["righe"] else []) + ([HDR] if m["hdr"] else []) + [f"scale={w}:{h}:flags=bilinear:in_color_matrix={'bt709' if m['hdr'] else matrice(m)}:out_color_matrix=bt709:out_range=tv,setsar=1,format=yuv420p"]
    resto = bytearray()
    def arriva(b):
        resto.extend(b)
        for r in bytes(resto).split(b"\n"):
            if r.startswith(b"out_time_us=") and r[12:].isdigit(): dice(min(1, int(r[12:]) / 1e6 / max(.1, m["dur"])))
        del resto[:-60]
    try:
        # fotogrammi con il loro tempo di prima (niente ritmo imposto), un punto d'appoggio ogni 12: saltare in un punto è immediato
        corri([*SOLO, *entra(m["path"]), "-map", f"0:{m['vi']}", *(["-map", f"0:{m['ai']}"] if m["suono"] else []), "-map_metadata", "-1", "-vf", ",".join(f), "-fps_mode", "passthrough", "-c:v", "libx264", "-preset", "ultrafast", "-tune", "fastdecode", "-crf", "24", "-g", "12", "-bf", "0",
               "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", "-c:a", "flac", "-ar", "48000", "-ac", "2", "-strict", "-2", "-max_muxing_queue_size", "4096", "-progress", "pipe:1", "-f", "mp4", file(t)], 0, 90, True, ferma, arriva)
        os.replace(t, p); return p
    finally:
        if os.path.exists(t): os.unlink(t)


def fai_foto(p):
    """la foto dritta e non più grande di 3840, in un formato solo"""
    from PySide6.QtCore import QSize, Qt
    from PySide6.QtGui import QImageReader
    f = os.path.join(cartella(chiave(p)), "foto.png")
    if os.path.isfile(f): return f
    r = QImageReader(p); r.setAutoTransform(True); z = r.size()
    if z.isValid():
        if p.lower().endswith(".svg") and max(z.width(), z.height()) < 1600: r.setScaledSize(z.scaled(QSize(1920, 1920), Qt.AspectRatioMode.KeepAspectRatio))
        elif max(z.width(), z.height()) > 3840: r.setScaledSize(z.scaled(QSize(3840, 3840), Qt.AspectRatioMode.KeepAspectRatio))
    i = r.read()
    if i.isNull(): raise Guasto("foto illeggibile")
    if max(i.width(), i.height()) > 3840: i = i.scaled(3840, 3840, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
    if not i.save(f + ".parte", "PNG", 80): raise Guasto("spazio")
    os.replace(f + ".parte", f); return f


def quante(m): return max(1, min(60, int(m["dur"] / 2 + 1))) if m["tipo"] == "video" else 1
def fai_miniature(m, ferma, dice):
    d = cartella(chiave(m["path"])); n = quante(m); fonte = leggera(m) or m["path"]; prop = fonte != m["path"]
    for i in range(n):
        if ferma.is_set(): raise Fermato()
        p = os.path.join(d, f"m{i:02}.jpg")
        if not os.path.isfile(p):
            t = p + ".parte"
            if m["tipo"] == "foto":
                from PySide6.QtGui import QImage
                from PySide6.QtCore import Qt
                g = QImage(fai_foto(m["path"])).scaledToHeight(96, Qt.TransformationMode.SmoothTransformation); f = QImage(g.size(), QImage.Format.Format_RGB32); f.fill(0xffd8e2ee)
                from PySide6.QtGui import QPainter
                q = QPainter(f); q.drawImage(0, 0, g); q.end(); f.save(t, "JPG", 85)
            else:
                corri([*SOLO, "-threads", "2", *entra(fonte, "-ss", f"{m['dur'] * i / n:.3f}"), "-map", "0:v:0" if prop else f"0:{m['vi']}", "-frames:v", "1", "-vf", (HDR + "," if m["hdr"] and not prop else "") + "scale=-2:96:flags=area,setsar=1,format=yuvj420p", "-q:v", "4", "-f", "mjpeg", file(t)], 40, gentile=True, ferma=ferma)
            if os.path.isfile(t) and os.path.getsize(t): os.replace(t, p)
        dice(i + 1)
    return n


def fai_onda(m, ferma):
    """quanto è forte il suono, 100 volte al secondo: un byte l'una"""
    d = cartella(chiave(m["path"])); p = os.path.join(d, "onda.bin")
    if os.path.isfile(p): return p
    passo = 8000 // PICCHI; coda = bytearray(); out = bytearray()
    def arriva(b, tutto=False):
        coda.extend(b); n = len(coda) // (passo * 2)
        if tutto and len(coda) % (passo * 2) > 1: coda.extend(bytes(passo * 2 - len(coda) % (passo * 2))); n += 1
        if not n or not tutto and n < 500: return
        a = array.array("h"); a.frombytes(bytes(coda[:n * passo * 2])); del coda[:n * passo * 2]
        for i in range(0, n * passo, passo): s = a[i:i + passo]; out.append(min(255, max(max(s), -min(s)) >> 7))
    corri([*SOLO, *entra(m["path"]), "-map", f"0:{m['ai']}", "-af", "aresample=8000:async=1:first_pts=0", "-ac", "1", "-f", "s16le", "pipe:1"], 0, 90, True, ferma, arriva); arriva(b"", True)
    with open(p + ".parte", "wb") as f: f.write(out)
    os.replace(p + ".parte", p); return p


def pulizia(tieni=(), giorni=30, tetto=20e9):
    """le copie leggere si rifanno sempre: via quelle che nessuno usa da un mese, e le più vecchie se occupano troppo"""
    try: L = [(os.stat(d := os.path.join(CACHE, n)).st_mtime, d) for n in os.listdir(CACHE) if n not in tieni]
    except OSError: return 0
    ora = time.time(); via = 0; tot = 0
    for q, d in sorted(L, reverse=True):
        if not os.path.isdir(d):
            if ora - q > 86400:
                try: os.unlink(d)
                except OSError: pass
            continue
        for f in os.listdir(d):                 # lavori rimasti a metà
            if f.endswith(".parte") and ora - os.path.getmtime(os.path.join(d, f)) > 86400: os.unlink(os.path.join(d, f))
        z = sum(os.path.getsize(os.path.join(d, f)) for f in os.listdir(d)); tot += z
        if ora - q > giorni * 86400 or tot > tetto: shutil.rmtree(d, True); via += 1; tot -= z
    return via
def usata(p):
    try: os.utime(os.path.join(CACHE, chiave(p)))
    except OSError: pass
