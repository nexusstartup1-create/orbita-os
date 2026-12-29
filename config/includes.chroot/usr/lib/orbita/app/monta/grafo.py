"""Dal progetto a ffmpeg. C'è una sola funzione per le immagini e una sola per il suono: le usano il fotogramma fermo, l'anteprima e
l'esportazione, che cambiano solo la misura e la fonte (copia leggera o originale). Quello che si vede è quello che esce.
Ogni chiamata fa un tratto [t, t+n) della linea del tempo, e i tratti si attaccano al fotogramma e al campione."""
import math, os

HZ = 48000
def campione(p, t): return round(t * HZ * p["fps"][1] / p["fps"][0])
def misure(P, p, corto, forma=None):
    a, b = P.FORME[forma or p["forma"]]; return tuple(round(corto * x / min(a, b) / 2) * 2 for x in (a, b))
def _pari(v): return int(round(v / 2)) * 2
def _g(v): return f"{v:.6f}".rstrip("0").rstrip(".") or "0"


class Fonti:
    """da dove si legge ogni file: per l'anteprima la copia leggera, se c'è; per esportare sempre l'originale"""
    def __init__(s, M, titoli, esatto=False): s.M, s.t, s.esatto, s.dove = M, titoli, esatto, os.path.join(M.CACHE, "titoli")
    def video(s, m): q = None if s.esatto else s.M.leggera(m); return (q, 0, True) if q else (m["path"], m["vi"], False)
    def audio(s, m): q = None if s.esatto or m["tipo"] != "video" else s.M.leggera(m); return (q, 1) if q else (m["path"], m["ai"])
    def foto(s, m): return s.M.fai_foto(m["path"])
    def titolo(s, t, W, H): return s.t.png(t, W, H, s.dove)


def in_vista(P, p, t, n):
    """i pezzi che si vedono fra t e t+n, dal fondo verso chi guarda: (pezzo, da, a, passaggio, fotogrammi, coda) contando dal suo inizio"""
    out = []
    for tr in reversed([x for x in p["tracce"] if x["t"] == "v" and not x.get("nascosta")]):
        v = P.su(p, tr["id"])
        for i, c in enumerate(v):
            prima = v[i - 1] if i and P.fine(v[i - 1]) == c["a"] else None; dopo = v[i + 1] if i + 1 < len(v) and v[i + 1]["a"] == P.fine(c) else None
            q, d = P.passaggio(p, c, prima); q2, d2 = P.passaggio(p, dopo, c) if dopo else ("", 0)
            a = -(d // 2) if q in ("dissolvi", "scorre") else 0; b = c["n"] + (d2 - d2 // 2 if q2 in ("dissolvi", "scorre") else 0)
            x, y = max(a, t - c["a"]), min(b, t + n - c["a"])
            if x < y: out.append((c, x, y, (q, d), (q2, d2)))
    return out


def video(P, p, t, n, W, H, F, fili=0):
    """gli argomenti di ffmpeg per n fotogrammi W×H yuv420p, da t in poi"""
    r = p["fps"]; fps = r[0] / r[1]; R = f"{r[0]}/{r[1]}"; TB = f"{r[1]}/{r[0]}"; ing, G, k = [], [], 0; base = None
    fi = ["-threads", str(fili)] if fili else []
    for c, x0, x1, (q, d), (q2, d2) in in_vista(P, p, t, n):
        K = x1 - x0; m = p["media"].get(c["m"]); f = []; mosso = bool(m) and m["tipo"] == "video"; pieno = False; ox = oy = 0; ow, oh = W, H
        if c["op"] <= 0: continue
        if mosso:
            path, vi, lieve = F.video(m); sf = m["ritmo"][0] / m["ritmo"][1]; T = (c["da"] + x0 * c["vel"]) / fps; vuoti = 0
            if T < -1e-6: vuoti = min(K - 1, math.ceil(-T * fps / c["vel"] - 1e-6)); T = max(0., T + vuoti * c["vel"] / fps)     # prima dell'inizio del file: si tiene fermo il primo fotogramma
            T = max(0., min(T, m["dur"] - 1.5 / sf)) + m["zero"]; S = max(0., T - 1.01 / sf)
            ing += [*fi, *F.M.entra(path, "-ss", f"{S:.6f}")]
            if not lieve: f += (["bwdif=deint=interlaced"] if m["righe"] else [])
            f += [f"setpts=(PTS-{T - S:.6f}/TB)/{_g(c['vel'])}", f"fps={R}:start_time=0:round=near", f"tpad=start={vuoti}:start_mode=clone:stop=-1:stop_mode=clone", f"trim=end_frame={K}"]
            if not lieve and m["hdr"]: f.append(F.M.HDR)
            mat = "bt709" if lieve or m["hdr"] else F.M.matrice(m)
        else:
            path, vi, mat = F.foto(m) if m else F.titolo(c["titolo"], W, H), 0, ""; ing += ["-f", "png_pipe", "-protocol_whitelist", "file,pipe", "-i", F.M.file(path)]
        alfa = not mosso
        if m:
            # ritaglio, misura e posto: la parte che non si vede si taglia prima di ingrandire
            bx, by, bw, bh = c["rl"], c["rt"], max(.02, 1 - c["rl"] - c["rr"]), max(.02, 1 - c["rt"] - c["rb"]); mw, mh = max(2, m["w"]), max(2, m["h"]); giro = round(c["rot"] / 90) % 4 if abs(c["rot"] / 90 - round(c["rot"] / 90)) < 1e-6 else None
            pw, ph = mw * bw, mh * bh; pw, ph = (ph, pw) if giro in (1, 3) else (pw, ph); s = (max if c["riempi"] else min)(W / pw, H / ph) * c["zoom"]; dw, dh = pw * s, ph * s; cx, cy = W / 2 + c["x"] * W, H / 2 + c["y"] * H
            if giro is None:
                z = min(1, 4096 / max(dw, dh)); dw, dh = max(2, _pari(dw * z)), max(2, _pari(dh * z)); a = math.radians(c["rot"]); ow = _pari(abs(dw * math.cos(a)) + abs(dh * math.sin(a))) + 2; oh = _pari(abs(dw * math.sin(a)) + abs(dh * math.cos(a))) + 2; ox, oy = _pari(cx - ow / 2), _pari(cy - oh / 2); vx, vy, vw, vh = bx, by, bw, bh; alfa = True
            else:
                l, a_, r_, b_ = (_pari(v) for v in (cx - dw / 2, cy - dh / 2, cx + dw / 2, cy + dh / 2)); L, A, D, B = max(0, l), max(0, a_), min(W, r_), min(H, b_)
                if D - L < 2 or B - A < 2: f = None                    # è finito tutto fuori dal quadro
                else:
                    q0, q1, q2_, q3 = (L - l) / (r_ - l), (A - a_) / (b_ - a_), (D - L) / (r_ - l), (B - A) / (b_ - a_)      # la finestra che si vede, sul pezzo già girato
                    for _ in range(giro): q0, q1, q2_, q3 = q1, 1 - q0 - q2_, q3, q2_                                       # e riportata su quello dritto
                    if c["spec"]: q0 = 1 - q0 - q2_
                    vx, vy, vw, vh = bx + q0 * bw, by + q1 * bh, q2_ * bw, q3 * bh; ox, oy, dw, dh = L, A, D - L, B - A; ow, oh = dw, dh
            if f is None: k += 1; G.append(f"[{k - 1}:{vi}]nullsink"); continue
            if (vx, vy, vw, vh) != (0, 0, 1, 1): f.append(f"crop=w=iw*{vw:.6f}:h=ih*{vh:.6f}:x=iw*{vx:.6f}:y=ih*{vy:.6f}")
            if c["spec"]: f.append("hflip")
            if giro: f.append({1: "transpose=clock", 2: "hflip,vflip", 3: "transpose=cclock"}[giro])
            f.append(f"scale={dw}:{dh}:flags=bicubic{':in_color_matrix=' + mat if mat else ''}:out_color_matrix=bt709:out_range=tv,setsar=1,format={'yuva420p' if alfa else 'yuv420p'}")
            if c["luce"] or c["contr"] or c["sat"]: f.append(f"eq=gamma={2 ** (c['luce'] * 1.2):.4f}:contrast={1 + c['contr'] * .6:.4f}:saturation={1 + c['sat'] * (1 if c['sat'] < 0 else 1.2):.4f}")
            if c["caldo"]: f.append(f"lutyuv=u=clip(val-{c['caldo'] * 22:.2f}\\,16\\,240):v=clip(val+{c['caldo'] * 16:.2f}\\,16\\,240)".replace("--", "+").replace("+-", "-"))
            if giro is None: f.append(f"rotate=a={math.radians(c['rot']):.6f}:ow={ow}:oh={oh}:c=black@0")
            pieno = not alfa and (ox, oy, ow, oh) == (0, 0, W, H)
        else: f.append("scale=out_color_matrix=bt709:out_range=tv,setsar=1,format=yuva420p")
        if not mosso: f.append(f"loop=loop=-1:size=1:start=0,settb={TB},setpts=N,trim=end_frame={K}")
        # ── dissolvenze: per cominciarne una già a metà si mettono davanti dei fotogrammi finti, che poi si tolgono
        sf_ = []                                    # (verso, da quale fotogramma del pezzo, quanti, trasparente)
        if c["fin"]: sf_.append(("in", 0, c["fin"], 1))
        if c["fout"]: sf_.append(("out", c["n"] - c["fout"], c["fout"], 1))
        if q == "dissolvi": sf_.append(("in", -(d // 2), d, 1))
        if q == "nero": sf_.append(("in", 0, max(1, d // 2), 0))
        if q2 == "nero": sf_.append(("out", c["n"] - max(1, d2 - d2 // 2), max(1, d2 - d2 // 2), 0))
        sf_ = [z for z in sf_ if (z[0] == "in" and x0 < z[1] + z[2]) or (z[0] == "out" and x1 > z[1])]
        if c["op"] < 1 or any(z[3] for z in sf_):
            alfa = True; pieno = False; f.append("format=yuva420p")
            if c["op"] < 1: f.append(f"lutyuv=a=val*{c['op']:.4f}")
        if sf_:
            Q = max(0, max(x0 - z[1] for z in sf_))
            f += ([f"tpad=start={Q}:start_mode=clone"] if Q else []) + [f"fade=t={v}:s={a - x0 + Q}:n={nf}" + (":alpha=1" if tr else ":c=black") for v, a, nf, tr in sf_] + ([f"trim=start_frame={Q}"] if Q else [])
        inizio = c["a"] + x0 - t; f.append(f"settb={TB},setpts=N+{inizio}")
        G.append(f"[{k}:{vi}]" + ",".join(f) + f"[l{k}]")
        if base is None and pieno and inizio == 0 and K == n and q != "scorre": base = f"l{k}"         # copre tutto da solo: niente da comporre
        else:
            if base is None: G.append(f"color=c=black:s={W}x{H}:r={R},format=yuv420p,trim=end_frame={n},settb={TB},setpts=N[nero]"); base = "nero"
            X = str(ox)
            if q == "scorre": X = f"'{ox}+{W}*pow(1-clip((n-({c['a'] - d // 2 - t})+1)/{d}\\,0\\,1)\\,3)'"
            G.append(f"[{base}][l{k}]overlay=x={X}:y={oy}:format=yuv420:eof_action=pass:repeatlast=0[b{k}]"); base = f"b{k}"
        k += 1
    if base is None: G.append(f"color=c=black:s={W}x{H}:r={R},format=yuv420p,trim=end_frame={n},settb={TB},setpts=N[nero]"); base = "nero"
    G.append(f"[{base}]setsar=1,format=yuv420p[fuori]")
    return [*F.M.SOLO, *ing, "-filter_complex", ";".join(G), "-map", "[fuori]", "-frames:v", str(n), "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "pipe:1"]


def si_sente(p, c, tracce): m = p["media"].get(c["m"]); return bool(m and m["suono"] and not c["muto"] and c["vol"] > 0 and not tracce[c["tr"]].get("muta"))
def audio(P, p, s0, n, F):
    """gli argomenti per n campioni (48 kHz, stereo, 16 bit) dal campione s0. Si parte un secondo prima e lo si butta:
    così il compressore che abbassa la musica arriva già assestato e i tratti non si sentono"""
    fps = P.fps(p); pre = min(s0, HZ); a0 = s0 - pre; N = n + pre; ing, G, voci, musiche = [], [], [], []; k = 0; tracce = {t["id"]: t for t in p["tracce"]}
    for tr in p["tracce"]:
        v = P.su(p, tr["id"])
        for i, c in enumerate(v):
            if not si_sente(p, c, tracce): continue
            prima = v[i - 1] if i and P.fine(v[i - 1]) == c["a"] else None; dopo = v[i + 1] if i + 1 < len(v) and v[i + 1]["a"] == P.fine(c) else None
            q, d = P.passaggio(p, c, prima); q2, d2 = P.passaggio(p, dopo, c) if dopo else ("", 0); q, d = (q, d) if q != "nero" else ("", 0); q2, d2 = (q2, d2) if q2 != "nero" else ("", 0)
            c0 = campione(p, c["a"]); x0 = campione(p, c["a"] - d // 2) - c0; x1 = campione(p, P.fine(c) + d2 - d2 // 2) - c0; A = max(x0, a0 - c0); B = min(x1, a0 + N - c0)
            if A >= B: continue
            m = p["media"][c["m"]]; path, ai = F.audio(m); vuoti = 0; T = c["da"] / fps + A / HZ * c["vel"]
            if T < 0: vuoti = min(B - A - 1, round(-T / c["vel"] * HZ)); T = 0.
            if T >= m["dur"]: continue
            T += m["zero"]; S = max(0., T - .1); K = B - A
            ing += F.M.entra(path, "-vn", "-ss", f"{S:.6f}", "-t", f"{K / HZ * c['vel'] + .6:.3f}")
            f = [f"aresample={HZ}:async=1:first_pts=0,aformat=sample_fmts=fltp:channel_layouts=stereo", f"atrim=start_sample={round((T - S) * HZ)}", "asetpts=N/SR/TB"]
            v_ = c["vel"]
            while v_ < .5: f.append("atempo=0.5"); v_ /= .5
            if abs(v_ - 1) > 1e-6: f.append(f"atempo={v_:.6f}")
            if vuoti: f.append(f"adelay=delays={vuoti}S:all=1")
            f += ["apad", f"atrim=end_sample={K}", f"volume={c['vol'] * (2 ** .5 if m['mono'] else 1):.5f}"]; sf = []
            if c["fin"]: sf.append(("in", 0, campione(p, c["fin"]), "qsin"))
            if c["fout"]: sf.append(("out", campione(p, c["n"]) - campione(p, c["fout"]), campione(p, c["fout"]), "qsin"))
            if d: sf.append(("in", x0, campione(p, d), "qsin"))
            if d2: sf.append(("out", x1 - campione(p, d2), campione(p, d2), "qsin"))
            # un taglio netto a metà di un'onda fa «tac»: tre millesimi bastano a toglierlo
            if not c["fin"] and not d: sf.append(("in", x0, 144, "tri"))
            if not c["fout"] and not d2: sf.append(("out", x1 - 144, 144, "tri"))
            sf = [z for z in sf if (z[0] == "in" and A < z[1] + z[2]) or (z[0] == "out" and B > z[1])]
            if sf: Q = max(0, max(A - z[1] for z in sf)); f += ([f"adelay=delays={Q}S:all=1"] if Q else []) + [f"afade=t={w}:ss={z - A + Q}:ns={nn}:curve={cu}" for w, z, nn, cu in sf] + ([f"atrim=start_sample={Q},asetpts=N/SR/TB"] if Q else [])
            if (pos := c0 + A - a0): f.append(f"adelay=delays={pos}S:all=1")
            G.append(f"[{k}:{ai}]" + ",".join(f) + f"[s{k}]"); (musiche if c["sotto"] else voci).append(f"[s{k}]"); k += 1
    def somma(L, nome): G.append(f"anullsrc=r={HZ}:cl=stereo,aformat=sample_fmts=fltp,atrim=end_sample={N}[z{nome}]"); G.append(f"[z{nome}]" + "".join(L) + f"amix=inputs={len(L) + 1}:normalize=0:duration=first[{nome}]")
    if voci and musiche:
        somma(voci, "voce"); somma(musiche, "musica")
        G += ["[voce]asplit[voce1][voce2]", "[musica][voce2]sidechaincompress=threshold=0.02:ratio=2.6:attack=60:release=650:knee=4:detection=rms[bassa]", "[voce1][bassa]amix=inputs=2:normalize=0:duration=first[mix]"]
    else: somma(voci + musiche, "mix")
    G.append(f"[mix]alimiter=limit=0.97:attack=5:release=60:level=0:latency=1,apad,atrim=start_sample={pre}:end_sample={N},asetpts=N/SR/TB,aformat=sample_fmts=s16:sample_rates={HZ}:channel_layouts=stereo[fuori]")
    return [*F.M.SOLO, *ing, "-filter_complex", ";".join(G), "-map", "[fuori]", "-f", "s16le", "-ac", "2", "-ar", str(HZ), "pipe:1"]


def tratti(P, p, t, fine, lungo, strati=10):
    """divide [t, fine) in pezzi con pochi file aperti alla volta"""
    tagli = sorted({c["a"] for c in p["pezzi"]} | {P.fine(c) for c in p["pezzi"]})
    while t < fine:
        n = min(lungo, fine - t)
        if len(in_vista(P, p, t, n)) > strati:
            for x in reversed([x for x in tagli if t < x < t + n]):
                n = x - t
                if len(in_vista(P, p, t, n)) <= strati: break
        yield t, n; t += n
