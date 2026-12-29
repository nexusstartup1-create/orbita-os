"""Il motore di Monta: tagli al fotogramma, suono a tempo, stesso risultato in anteprima e in esportazione, file cattivi.
   python3 -B prove/prova-monta-motore.py [tagli|tempo|esporta|sicuro|varie]   (servono PySide6 con QtMultimedia e ffmpeg)
I video di prova hanno il numero del fotogramma scritto due volte: in cifre per chi guarda, in quadretti bianchi e neri per la prova;
il suono fa un «bip» a ogni secondo esatto."""
import array, importlib.util, json, os, subprocess, sys, tempfile, threading, time
os.environ["QT_QPA_PLATFORM"] = "offscreen"; H0 = tempfile.mkdtemp(); os.environ["HOME"] = H0; D = os.path.join(H0, "video di prova"); os.makedirs(D)
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/app/monta")
def porta(n): s = importlib.util.spec_from_file_location("monta_" + n, f"{A}/{n}.py"); m = importlib.util.module_from_spec(s); s.loader.exec_module(m); return m
P, M, G, T, R = (porta(n) for n in ("progetto", "media", "grafo", "titoli", "gira"))
from PySide6.QtCore import QCoreApplication, Qt
from PySide6.QtGui import QGuiApplication, QImage
app = QGuiApplication([]); male = 0; quali = sys.argv[1:] or ["tagli", "tempo", "esporta", "sicuro", "varie"]
def ok(t, c, extra=""):
    global male; male += not c; print(("  BENE  " if c else "  MALE  ") + t + ("" if c else f"   {str(extra)[:600]}"), flush=True)
def ff(*a): subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", *a], check=True)
def genera(nome, sec, fps="30", W=640, H=360, chi=1, cod=("-c:v", "libx264", "-preset", "ultrafast", "-g", "250", "-pix_fmt", "yuv420p"), aud=("-c:a", "aac"), extra=(), vf=""):
    p = os.path.join(D, nome); w, h = 320, 180
    bit = f"geq=lum='if(lt(Y,18),235*mod(floor(N/pow(2,floor(X/20))),2)+16*(1-mod(floor(N/pow(2,floor(X/20))),2)),if(lt(Y,36),235*mod(floor({chi}/pow(2,floor(X/20))),2)+16*(1-mod(floor({chi}/pow(2,floor(X/20))),2)),lum(X,Y)))':cb='cb(X,Y)':cr='cr(X,Y)'"
    ff("-f", "lavfi", "-i", f"testsrc=s={w}x{h}:r={fps}:d={sec},format=yuv420p,{bit},drawtext=text='%{{n}}':x=120:y=100:fontsize=40:fontcolor=white:box=1:boxcolor=black,scale={W}:{H}:flags=neighbor{vf}", "-f", "lavfi", "-i", f"aevalsrc='0.5*sin(2*PI*1000*t)*lt(mod(t,1),0.05)|0.5*sin(2*PI*1000*t)*lt(mod(t,1),0.05)':s=48000:d={sec}", *cod, *aud, *extra, p); return p
def progetto(*file, forma="16:9", fps=(30, 1)):
    p = P.nuovo(); p["forma"], p["fps"] = forma, list(fps); ids = []
    for f in file: i = P.nid(); p["media"][i] = M.guarda(f); ids.append(i)
    return p, ids
def metti(p, m, a, n, da=0, tr="v1", **k): c = P.pezzo(tr=tr, m=m, a=a, n=n, da=float(da), **k); p["pezzi"].append(c); return c
F, FE = G.Fonti(M, T), G.Fonti(M, T, True); W, H = 640, 360; Q = W * H * 3 // 2
def quadri(p, t, n, f=F): return M.corri(G.video(P, p, t, n, W, H, f), 60, limite=1 << 31)
def num(b, i=0, riga=0, w=W, h=H): y = int(h * (.05 + .1 * riga)); return sum((b[i * (w * h * 3 // 2) + y * w + int((k + .5) * w / 16)] > 120) << k for k in range(16))
def numeri(b, n): return [num(b, i) for i in range(n)]
def suono(p, a, n, f=F): x = array.array("h"); x.frombytes(M.corri(G.audio(P, p, a, n, f), 120, limite=1 << 31)); return x
def bip(x, da=0):
    """dove cominciano i bip, in campioni"""
    out = []; i = 0; L = x[::2]
    while i < len(L):
        if abs(L[i]) > 1500: out.append(i + da); i += 24000
        else: i += 1
    return out

if "tagli" in quali:
    a = genera("uno.mp4", 12); b = genera("due strano, 'nome'; $(x) -y.mkv", 10, chi=2); p, (ia, ib) = progetto(a, b); ok("scheda: durata, misura, ritmo, suono", (round(p["media"][ia]["dur"], 2), p["media"][ia]["w"], p["media"][ia]["ritmo"], p["media"][ia]["suono"]) == (12., 640, [30, 1], True), p["media"][ia])
    metti(p, ia, 0, 45, 100); metti(p, ib, 45, 30, 7); metti(p, ia, 90, 30, 200); r = quadri(p, 0, 120); n = numeri(r, 120)
    ok("tre pezzi: ogni fotogramma è quello giusto", len(r) == 120 * Q and n[:45] == list(range(100, 145)) and n[45:75] == list(range(7, 37)) and n[90:] == list(range(200, 230)), n)
    ok("il secondo pezzo viene dall'altro file", num(r, 44, 1) == 1 and num(r, 45, 1) == 2 and num(r, 74, 1) == 2, [num(r, i, 1) for i in (44, 45, 74)]); ok("il buco è nero", max(r[80 * Q:80 * Q + W * H]) <= 17, max(r[80 * Q:80 * Q + W * H]))
    pezzi = b"".join(quadri(p, t, m) for t, m in ((0, 13), (13, 32), (45, 1), (46, 40), (86, 34))); ok("fatto a tratti è identico a fatto intero", pezzi == r, [i for i in range(120) if pezzi[i * Q:(i + 1) * Q] != r[i * Q:(i + 1) * Q]][:9])
    m = p["media"][ia]; M.fai_leggera(m, threading.Event(), lambda x: 0); M.fai_leggera(p["media"][ib], threading.Event(), lambda x: 0); ok("la copia leggera viene usata", F.video(m)[2] and not FE.video(m)[2]); ok("copia leggera: stessi fotogrammi", numeri(quadri(p, 0, 120), 120) == n)
    for fps, e in (("30000/1001", "ntsc"), ("25", "pal"), ("24", "cine"), ("60", "sessanta")):
        f = genera(e + ".mp4", 8, fps); r_ = tuple(int(x) for x in (fps + "/1").split("/")[:2]); p, (i,) = progetto(f, fps=r_); metti(p, i, 0, 20, 33); metti(p, i, 20, 20, 150); n = numeri(quadri(p, 0, 40), 40); ok(f"{e}: tagli esatti a {fps}", n == list(range(33, 53)) + list(range(150, 170)), n)
        M.fai_leggera(p["media"][i], threading.Event(), lambda x: 0); ok(f"{e}: anche dalla copia leggera", numeri(quadri(p, 0, 40), 40) == n)
    p, (i,) = progetto(D + "/sessanta.mp4"); metti(p, i, 0, 30, 30); n = numeri(quadri(p, 0, 30), 30); ok("60 in un progetto a 30: uno sì e uno no", all(abs(v - (60 + 2 * k)) <= 1 for k, v in enumerate(n)) and len(set(n)) == 30, n)
    p, (i,) = progetto(a); metti(p, i, 0, 30, 60, vel=2.); n = numeri(quadri(p, 0, 30), 30); ok("velocità doppia", all(abs(v - (60 + 2 * k)) <= 1 for k, v in enumerate(n)), n); p["pezzi"][0]["vel"] = .5; n = numeri(quadri(p, 0, 30), 30); ok("metà velocità", all(abs(v - (60 + k / 2)) <= 1 for k, v in enumerate(n)) and len(set(n)) in (15, 16), n)
    # passaggi
    p, (ia, ib) = progetto(a, b); x = metti(p, ia, 0, 60, 10); y = metti(p, ib, 60, 60, 40, pas="dissolvi", pasn=20); r = quadri(p, 0, 120); ok("dissolvenza: fuori dal passaggio niente cambia", num(r, 49) == 59 and num(r, 70) == 50 and num(r, 49, 1) == 1 and num(r, 70, 1) == 2, (num(r, 49), num(r, 70)))
    def media(b_, i, y0=.5, y1=.9): z = b_[i * Q + int(H * y0) * W:i * Q + int(H * y1) * W]; return sum(z) / len(z)
    solo = {**p, "pezzi": [x]}; ok("dissolvenza: è un misto dei due", any(r[55 * Q + k] not in (0,) for k in range(9)) and quadri(p, 60, 1) == r[60 * Q:61 * Q]); y["pas"] = "scorre"; r = quadri(p, 0, 120); ok("scorre: alla fine copre tutto", num(r, 70, 1) == 2 and num(r, 49, 1) == 1); y["pas"] = "nero"; r = quadri(p, 0, 120); ok("dal nero: al taglio è buio", media(r, 60) < 45 and media(r, 59) < 45 and media(r, 45) > 60, [round(media(r, k)) for k in (45, 55, 59, 60, 65, 72)])
    ok("passaggio a metà: il fotogramma fermo è uguale a quello che scorre", quadri(p, 57, 1) == r[57 * Q:58 * Q] and quadri(p, 64, 1) == r[64 * Q:65 * Q])

if "tempo" in quali:
    a = genera("lungo.mp4", 200, W=320, H=180); p, (i,) = progetto(a)
    # 60 pezzi di tre secondi, ognuno da un punto diverso: dopo tre minuti immagini e suono devono essere ancora insieme
    for k in range(60): metti(p, i, k * 90, 90, ((k * 7) % 190) * 30)
    s = []
    for t, n in G.tratti(P, p, 0, 5400, 1800, 16): q, z = G.campione(p, t), G.campione(p, t + n); x = suono(p, q, z - q); ok(f"suono: tratto da {t} lungo giusto", len(x) == (z - q) * 2, (len(x), z - q)); s += bip(x, q)
    att = [k * 48000 for k in range(180)]; sc = [abs(u - v) for u, v in zip(s, att)]; ok("180 bip in tre minuti, tutti entro 1 millesimo (il primo lo smussa già il codec del file di prova)", len(s) == 180 and max(sc[1:]) <= 48, (len(s), [(k, v) for k, v in enumerate(sc) if v > 48]))
    n = numeri(quadri(p, 5310, 90), 90); ok("all'ultimo pezzo i fotogrammi sono quelli giusti", n == [((59 * 7) % 190) * 30 + k for k in range(90)], n[:5])
    f = genera("ntsc-lungo.mp4", 200, "30000/1001", W=320, H=180); p, (i,) = progetto(f, fps=(30000, 1001))
    for k in range(60): metti(p, i, k * 90, 90, k * 90)
    q = G.campione(p, 5300); x = suono(p, q, 48000 * 3); b_ = bip(x, q); e = [abs(v - round(v / 48000) * 48000) for v in b_]; ok("29,97: dopo tre minuti lo scarto del suono è sotto i 2 millesimi", len(b_) >= 2 and max(e) <= 96, (b_, e)); ok("29,97: e i fotogrammi sono esatti", numeri(quadri(p, 5300, 40), 40) == list(range(5300, 5340)))
    p, (i,) = progetto(a); metti(p, i, 0, 300, 30, vel=1.5); x = suono(p, 0, 48000 * 9); b_ = bip(x); ok("a velocità 1,5 i bip arrivano ogni 0,667 s", len(b_) >= 12 and all(abs(v - k * 32000) < 48000 * .03 for k, v in enumerate(b_[:12])), b_[:12])

if "esporta" in quali:
    a = genera("ex1.mp4", 20); b = genera("ex2.mp4", 20, "25", 960, 540, 2); ff("-f", "lavfi", "-i", "sine=300:d=30:r=44100", D + "/musica.mp3"); p, (ia, ib, im) = progetto(a, b, D + "/musica.mp3")
    metti(p, ia, 0, 200, 50); metti(p, ib, 200, 150, 30, pas="dissolvi", pasn=20); metti(p, ia, 350, 130, 300); metti(p, "", 100, 60, tr="v2", titolo={**P.TITOLO, "testo": "Ciao, 100%: 'mondo' \\n; [x]"}, fin=8, fout=8); metti(p, im, 0, 480, 0, "a1", sotto=True, vol=.6)
    for che in os.environ.get("SOLO", "web telefono webm leggero suono piena").split():
        e = R.Esporta(M, G, P); fin = []; passi = []; e.fatto.connect(lambda f, x: fin.append((f, x)), Qt.ConnectionType.DirectConnection); e.guasto.connect(lambda x: fin.append(("", x)), Qt.ConnectionType.DirectConnection); e.avanti.connect(lambda k, r: passi.append((k, r)), Qt.ConnectionType.DirectConnection)
        t0 = time.time(); e.parti(p, che, f"{D}/uscita-{che}{R.USCITE[che][2]}", FE)
        while not fin: time.sleep(.05)
        f, x = fin[0]
        if not f: ok(f"{che}: esporta", False, x); continue
        g = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-count_frames", "-of", "json", f], capture_output=True, text=True).stdout); v = next((z for z in g["streams"] if z["codec_type"] == "video"), None); u = next(z for z in g["streams"] if z["codec_type"] == "audio")
        ok(f"{che}: {time.time() - t0:.0f} s, {os.path.getsize(f) // 1024} KB, lungo 16 secondi", abs(float(g["format"]["duration"]) - 16) < .05, g["format"]["duration"])
        if v: ok(f"{che}: 480 fotogrammi, {v['codec_name']} {v['width']}x{v['height']}, {u['codec_name']}", v["nb_read_frames"] == "480" and (v["width"], v["height"]) == {"web": (1920, 1080), "telefono": (1080, 1920), "webm": (1920, 1080), "leggero": (1280, 720), "piena": (1920, 1080)}[che] and x == "" and all(k2 >= k1 for (k1, _), (k2, _) in zip(passi, passi[1:])), (v["nb_read_frames"], v["width"], v["height"], x))
        if che in ("web", "webm"):
            r = M.corri([*M.SOLO, "-i", f, "-vf", f"scale={W}:{H}", "-f", "rawvideo", "-pix_fmt", "yuv420p", "pipe:1"], 120, limite=1 << 31); n = numeri(r, 480); ok(f"{che}: i fotogrammi esportati sono quelli della linea del tempo", n[:100] == list(range(50, 150)) and n[360:] == list(range(310, 430)), n[:4] + n[360:364])
            z = quadri(p, 130, 1); os.environ.get("GUARDA") and (open("/tmp/z.yuv", "wb").write(z), open("/tmp/r.yuv", "wb").write(r[130 * Q:131 * Q])); d = sum(abs(z[k] - r[130 * Q + k]) for k in range(0, W * H, 7)) / (W * H / 7); ok(f"{che}: il fotogramma col titolo è come in anteprima (differenza media {d:.1f} su 255)", d < 5, d)
    ok("niente rimasto a metà", not [x for x in os.listdir(D) if x.endswith(".parte")] and not [x for x in os.listdir(M.CACHE) if x.endswith(".pcm")], os.listdir(D))
    e = R.Esporta(M, G, P); fin = []; e.guasto.connect(lambda x: fin.append(x), Qt.ConnectionType.DirectConnection); e.parti(p, "piena", D + "/x.mp4", FE); time.sleep(2.5); t0 = time.time(); e.annulla()
    while not fin and time.time() - t0 < 10: time.sleep(.02)
    time.sleep(.3); ok(f"annulla: si ferma in {time.time() - t0:.1f} s, senza lasciare niente", fin == ["annullato"] and not os.path.exists(D + "/x.mp4") and not [x for x in os.listdir(D) if "parte" in x] and not M.vivi, (fin, M.vivi))
    veri = M.liberi; M.liberi = lambda d: 1000; fin.clear(); e.parti(p, "web", D + "/y.mp4", FE)
    while not fin: time.sleep(.02)
    ok("disco pieno: lo dice prima di cominciare", fin == ["spazio"], fin); M.liberi = veri

if "sicuro" in quali:
    open(D + "/segreto.txt", "w").write("parola segreta\n" * 50); open(D + "/lista.mp4", "w").write(f"#EXTM3U\n#EXT-X-TARGETDURATION:10\n#EXTINF:10,\nfile://{D}/segreto.txt\n#EXT-X-ENDLIST\n"); open(D + "/lista2.mkv", "w").write(f"ffconcat version 1.0\nfile '{D}/segreto.txt'\n"); open(D + "/finto.mp4", "wb").write(os.urandom(200000)); open(D + "/vuoto.mp4", "w").close()
    for f in ("lista.mp4", "lista2.mkv", "finto.mp4", "vuoto.mp4", "segreto.txt", "non-c'è.mp4"):
        try: M.guarda(f"{D}/{f}"); ok(f"{f}: non entra", False)
        except M.Guasto as e: ok(f"{f}: non entra", True)
    a = genera("-i pipe:0.mp4", 3); ok("un nome che sembra un'opzione resta un nome", M.guarda(a)["dur"] == 3.); os.chdir(D); ok("anche se il percorso è corto", M.guarda("-i pipe:0.mp4")["dur"] == 3.)
    a = genera("rotto.mp4", 10, extra=("-movflags", "+faststart")); b = open(a, "rb").read(); open(a, "wb").write(b[:len(b) // 2]); p, (i,) = progetto(a); metti(p, i, 0, 300); e = R.Esporta(M, G, P); fin = []; e.fatto.connect(lambda f, x: fin.append((f, x)), Qt.ConnectionType.DirectConnection); e.guasto.connect(lambda x: fin.append(("", x)), Qt.ConnectionType.DirectConnection); e.parti(p, "leggero", D + "/dal-rotto.mp4", FE)
    while not fin: time.sleep(.05)
    ok("file troncato: si esporta lungo giusto", fin[0][0] and abs(M.guarda(fin[0][0])["dur"] - 10) < .05, fin)
    q = M.lancia(["sleep", "50"]); t0 = time.time()
    try: M.corri(["sleep", "50"], 1); ok("limite di tempo", False)
    except M.Guasto: ok("limite di tempo", time.time() - t0 < 2)
    M.spegni(q); f = subprocess.Popen([sys.executable, "-B", "-c", f"import importlib.util,sys,os,time\ns=importlib.util.spec_from_file_location('m','{A}/media.py');m=importlib.util.module_from_spec(s);s.loader.exec_module(m)\nq=m.lancia(['sleep','77']);print(q.pid,flush=True);time.sleep(60)"], stdout=-1, text=True); pid = int(f.stdout.readline()); time.sleep(.3); f.kill(); f.wait(); time.sleep(.3); vivo = os.path.exists(f"/proc/{pid}") and "Z" not in open(f"/proc/{pid}/stat").read().split()[2]; ok("se Monta muore, muore anche ffmpeg", not vivo)
    for x in ({}, [], {"formato": "orbita-monta", "v": 9}): 
        try: P.pulisci(x); ok("progetto finto rifiutato", False)
        except ValueError: ok("progetto finto rifiutato", True)
    s_ = P.pulisci({"formato": "orbita-monta", "v": 1, "forma": "x", "fps": [1, 0], "media": {"a": {"tipo": "video", "path": "/x.mp4", "dur": 1e99, "w": -5, "suono": True}, "b": {"tipo": "video", "path": "http://x"}}, "pezzi": [{"tr": "v1", "m": "a", "a": -9, "n": 1e30, "vel": float("nan"), "zoom": "x", "id": 5}, {"tr": "v1", "m": "a", "a": 0, "n": 50}, {"tr": "zz", "m": "a"}, 7, {"tr": "v2", "titolo": {"testo": "x" * 9999, "colore": "red;x"}}]}); ok("un progetto pieno di numeri assurdi diventa sano", s_["fps"] == [30, 1] and list(s_["media"]) == ["a"] and len(s_["pezzi"]) == 3 and s_["pezzi"][0]["vel"] == 1. and s_["pezzi"][1]["a"] >= P.fine(s_["pezzi"][0]) and len(s_["pezzi"][2]["titolo"]["testo"]) == 2000, s_["pezzi"])

if "varie" in quali:
    # telefono: video girato e HDR
    a = genera("v.mp4", 3, W=640, H=360); ff("-display_rotation", "90", "-i", a, "-c", "copy", D + "/girato.mp4"); m = M.guarda(D + "/girato.mp4"); ok("video girato col telefono: è in piedi", (m["w"], m["h"]) == (360, 640), m)
    h = genera("hlg.mp4", 2, cod=("-c:v", "libx265", "-preset", "ultrafast", "-pix_fmt", "yuv420p10le", "-color_primaries", "bt2020", "-color_trc", "arib-std-b67", "-colorspace", "bt2020nc", "-x265-params", "log-level=error:colorprim=bt2020:transfer=arib-std-b67:colormatrix=bt2020nc"), vf=",scale=out_color_matrix=bt2020"); m = M.guarda(h); p, (i,) = progetto(h); metti(p, i, 0, 60); r = quadri(p, 0, 30); ok("HDR del telefono: riconosciuto e riportato a colori normali", m["hdr"] and [x % 4 for x in numeri(r, 30)] == [x % 4 for x in range(30)] and M.pesante(m), numeri(r, 30)); M.fai_leggera(p["media"][i], threading.Event(), lambda x: 0); r2 = quadri(p, 5, 1); d = sum(abs(r2[k] - r[5 * Q + k]) for k in range(0, W * H, 5)) / (W * H / 5); ok(f"HDR: la copia leggera ha gli stessi colori (differenza {d:.1f})", d < 4, d)
    im = QImage(300, 200, QImage.Format.Format_RGB32); im.fill(0xffe02020); im.save(D + "/rossa.png"); p, (i,) = progetto(D + "/rossa.png"); metti(p, i, 0, 30); r = quadri(p, 3, 2); y, u, v = r[W * H // 2 + W // 2], r[W * H + (W // 2) * (H // 4) + W // 4], r[W * H + W * H // 4 + (W // 2) * (H // 4) + W // 4]; R_ = 1.164 * (y - 16) + 1.793 * (v - 128); B_ = 1.164 * (y - 16) + 2.112 * (u - 128); G_ = 1.164 * (y - 16) - .213 * (u - 128) - .533 * (v - 128); ok("colori della foto esatti", abs(R_ - 224) < 5 and abs(G_ - 32) < 5 and abs(B_ - 32) < 5, (R_, G_, B_)); ok("la foto sta nel quadro intera, col nero ai lati", r[W * H // 2 + 20] < 18)
    c = p["pezzi"][0]; c["riempi"] = True; r = quadri(p, 0, 1); ok("riempi: niente bordi", r[W * H // 2 + 2] > 40); c.update(zoom=.5, x=.25, y=-.25); r = quadri(p, 0, 1); ok("zoom e spostamento", r[(H // 4) * W + W * 3 // 4] > 40 and r[(H * 3 // 4) * W + W // 4] < 18); c.update(rot=30.); r2 = quadri(p, 0, 1); ok("rotazione", r2 != r and len(r2) == Q); c.update(rot=90.); ok("un quarto di giro", len(quadri(p, 0, 1)) == Q); c.update(x=2., y=2.); ok("tutto fuori dal quadro: nero, senza errori", max(quadri(p, 0, 2)[:W * H]) <= 17)
    p, (i,) = progetto(a); c = metti(p, i, 0, 30, 0); g = quadri(p, 0, 1)
    for k, v in (("luce", .5), ("contr", .5), ("sat", -1.), ("caldo", .8), ("caldo", -.8), ("op", .5)): c[k] = v; r = quadri(p, 0, 1); ok(f"{k} {v}: cambia", r != g and len(r) == Q); c[k] = P.NUMERI[k][0]
    c["sat"] = -1.; r = quadri(p, 0, 1); ok("bianco e nero davvero", all(abs(x - 128) < 2 for x in r[W * H:Q:97])); c["sat"] = 0.; c["spec"] = True; r = quadri(p, 5, 1); ok("specchiato", sum((r[int(H * .05) * W + int((15 - k + .5) * W / 16)] > 120) << k for k in range(16)) == 5); c["spec"] = False
    c.update(fin=10, fout=10); r = quadri(p, 0, 30); s1 = quadri(p, 4, 1); ok("dissolvenza in entrata: parte dal nero, e da ferma è uguale", max(r[:W * H]) < 20 and s1 == r[4 * Q:5 * Q])
    # la musica si abbassa sotto la voce
    ff("-f", "lavfi", "-i", "sine=200:d=12:r=48000", D + "/mus.wav"); ff("-f", "lavfi", "-i", "aevalsrc='0.4*sin(2*PI*900*t)*between(t,4,8)':s=48000:d=12", D + "/voce.wav"); p, (im, iv) = progetto(D + "/mus.wav", D + "/voce.wav"); metti(p, im, 0, 360, tr="a1", sotto=True); metti(p, iv, 0, 360, tr="a2")
    def forza(x, da, a, hz): import math; L = x[int(da * 48000) * 2:int(a * 48000) * 2:2]; s = sum(v * math.sin(2 * math.pi * hz * k / 48000) for k, v in enumerate(L)); c_ = sum(v * math.cos(2 * math.pi * hz * k / 48000) for k, v in enumerate(L)); return 2 * math.hypot(s, c_) / len(L) / 32768
    x = suono(p, 0, 48000 * 12); a1, a2, a3 = forza(x, 2, 3, 200), forza(x, 5, 6, 200), forza(x, 10, 11, 200); ok(f"la musica scende sotto la voce ({a1:.3f} → {a2:.3f} → {a3:.3f})", a2 < a1 * .4 and abs(a3 - a1) < a1 * .1); y = suono(p, 48000 * 5, 48000); d = max(abs(u - v) for u, v in zip(y, x[48000 * 10:48000 * 12])); ok(f"cominciando a metà si sente uguale (scarto {d} su 32768)", d < 700, d); ok("il suono a un canale resta forte uguale", abs(a1 - .125) < .01, a1)
    n = M.fai_miniature(p["media"][im] | {"tipo": "video"}, threading.Event(), lambda x: 0) if False else M.fai_miniature(M.guarda(a), threading.Event(), lambda x: 0); ok("miniature", n == 2 and os.path.getsize(os.path.join(M.CACHE, M.chiave(a), "m01.jpg")) > 300); o = open(M.fai_onda(M.guarda(D + "/voce.wav"), threading.Event()), "rb").read(); ok("onda: 100 punti al secondo, forte dove c'è voce", abs(len(o) - 1200) < 3 and max(o[:390]) < 2 and min(o[410:790]) > 80, (len(o), max(o[:390]), min(o[410:790])))
    # operazioni
    p = P.nuovo(); p["media"]["m"] = {**M.guarda(a), "dur": 100.}; a_, b_, c_ = (metti(p, "m", x, 100) for x in (0, 100, 200)); t_ = metti(p, "", 210, 30, tr="v2", titolo=dict(P.TITOLO)); P.elimina(p, [b_["id"]]); ok("elimina e chiudi: il titolo segue le immagini", (c_["a"], t_["a"]) == (100, 110)); d = P.dividi(p, c_, 150); ok("dividi", (c_["n"], d["a"], d["n"], d["da"]) == (50, 150, 50, 50.)); P.bordo(p, d, "sx", 170); ok("accorcia da sinistra", (d["a"], d["n"], d["da"]) == (170, 30, 70.)); P.bordo(p, d, "sx", 0); ok("non passa sopra il vicino", d["a"] == 150); P.bordo(p, d, "dx", 99999); ok("non oltre la fine del file", d["n"] == 2950, d["n"]); P.posa(p, a_, "v1", 160); ok("spostato in mezzo: gli altri fanno posto", [x["id"] for x in P.su(p, "v1")] == [c_["id"], a_["id"], d["id"]] and all(P.fine(x) <= y["a"] for x, y in zip(P.su(p, "v1"), P.su(p, "v1")[1:])), [(x["a"], x["n"]) for x in P.su(p, "v1")]); P.velocita(p, c_, 2); ok("velocità: metà lunghezza e gli altri seguono", c_["n"] == 25)
    f = D + "/Prova.monta"; P.scrivi(f, p); q = P.leggi(f); ok("salvato e riletto uguale", [{k: v for k, v in x.items()} for x in q["pezzi"]] == p["pezzi"])
print("\nTUTTO BENE" if not male else f"\n{male} MALE"); M.spegni_tutti(); sys.stdout.flush(); os._exit(bool(male))
