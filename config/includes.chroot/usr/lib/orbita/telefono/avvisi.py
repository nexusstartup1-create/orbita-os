"""Avvisi sul telefono anche a schermo spento: Web Push (RFC 8030, 8188, 8291, 8292).
Il messaggio parte da questo computer, già cifrato per quel telefono, e lo consegna il servizio del suo browser (Apple, Google o Mozilla), che non può leggerlo.
Chi riceve sta in ~/.config/orbita/avvisi.json: { id del telefono: {gettone, dove, p256dh, auth, detto} }."""
import base64, contextlib, ctypes, fcntl, hashlib, hmac, json, os, re, secrets, struct, subprocess, tempfile, time, urllib.error, urllib.parse, urllib.request
SITO = os.environ.get("ORBITA_AVVISI_SITO", "https://orbita-os-lac.vercel.app/avvisi/")
CONF = os.path.expanduser("~/.config/orbita/avvisi.json"); CHIAVE = os.path.expanduser("~/.config/orbita/avvisi.pem")
# si scrive solo a questi: un telefono non può farci chiamare un indirizzo qualunque
CONSEGNA = re.compile(r"(?:[\w-]+\.)*push\.apple\.com|fcm\.googleapis\.com|(?:[\w-]+\.)*push\.services\.mozilla\.com|(?:[\w-]+\.)*notify\.windows\.com")
TESTA = bytes.fromhex("3059301306072a8648ce3d020106082a8648ce3d030107034200")          # la parte fissa di una chiave pubblica P-256
b64 = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode()
def b64d(t): return base64.urlsafe_b64decode(t + "=" * (-len(t) % 4))
def ssl(*a, dentro=None): return subprocess.run(["openssl", *a], input=dentro, capture_output=True, check=True).stdout
def nuova(): return ssl("ecparam", "-name", "prime256v1", "-genkey", "-noout")
def pubblica(pem): return ssl("ec", "-pubout", "-outform", "DER", dentro=pem)[-65:]


def leggi():
    try: return json.load(open(CONF, encoding="utf-8"))
    except (OSError, ValueError): return {}


@contextlib.contextmanager
def tutti():
    """legge, lascia cambiare, riscrive: la scrivania e il servizio possono farlo insieme"""
    os.makedirs(os.path.dirname(CONF), exist_ok=True)
    with open(CONF + ".chiuso", "w") as l:
        fcntl.flock(l, fcntl.LOCK_EX); d = leggi(); yield d
        f = os.open(CONF + ".nuovo", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(f, "w", encoding="utf-8") as x: json.dump(d, x)
        os.replace(CONF + ".nuovo", CONF)


def mia():
    with tutti():          # sotto chiave: due richieste insieme non fanno due chiavi
        if not os.path.exists(CHIAVE):
            f = os.open(CHIAVE + ".nuova", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
            with os.fdopen(f, "wb") as x: x.write(nuova())
            os.replace(CHIAVE + ".nuova", CHIAVE)
    return open(CHIAVE, "rb").read()


def aes(chiave, iv, testo):
    """AES-128-GCM con la libreria di OpenSSL: il comando openssl non lo fa"""
    c = ctypes.CDLL("libcrypto.so.3"); c.EVP_CIPHER_CTX_new.restype = c.EVP_aes_128_gcm.restype = ctypes.c_void_p; P = ctypes.c_void_p; x = P(c.EVP_CIPHER_CTX_new()); n = ctypes.c_int(); o = ctypes.create_string_buffer(len(testo) + 16); t = ctypes.create_string_buffer(16)
    try:
        assert c.EVP_EncryptInit_ex(x, P(c.EVP_aes_128_gcm()), None, chiave, iv) == 1 and c.EVP_EncryptUpdate(x, o, ctypes.byref(n), testo, len(testo)) == 1; m = n.value
        assert c.EVP_EncryptFinal_ex(x, ctypes.byref(o, m), ctypes.byref(n)) == 1 and c.EVP_CIPHER_CTX_ctrl(x, 0x10, 16, t) == 1
    finally: c.EVP_CIPHER_CTX_free(x)
    return o.raw[:m] + t.raw


def cifra(testo, suo, auth, pem=None, sale=None):
    pem = pem or nuova(); sale = sale or os.urandom(16); io = pubblica(pem)
    with tempfile.TemporaryDirectory() as d:
        for n, b in (("a", pem), ("b", TESTA + suo)):
            with open(f"{d}/{n}", "wb") as f: f.write(b)
        z = ssl("pkeyutl", "-derive", "-inkey", d + "/a", "-peerkey", d + "/b", "-peerform", "DER")
    H = lambda k, m: hmac.new(k, m, hashlib.sha256).digest(); ikm = H(H(auth, z), b"WebPush: info\0" + suo + io + b"\1"); prk = H(sale, ikm)
    return sale + struct.pack(">IB", 4096, 65) + io + aes(H(prk, b"Content-Encoding: aes128gcm\0\1")[:16], H(prk, b"Content-Encoding: nonce\0\1")[:12], testo + b"\2")


def firma(dove, pem):
    u = urllib.parse.urlsplit(dove); t = b64(b'{"typ":"JWT","alg":"ES256"}') + "." + b64(json.dumps({"aud": f"{u.scheme}://{u.netloc}", "exp": int(time.time()) + 12 * 3600, "sub": SITO}).encode())
    with tempfile.TemporaryDirectory() as d:
        with open(d + "/k", "wb") as f: f.write(pem)
        s = ssl("dgst", "-sha256", "-sign", d + "/k", dentro=t.encode())
    a = 4 + s[3]; r = b"".join(x.lstrip(b"\0").rjust(32, b"\0") for x in (s[4:a], s[a + 2:]))
    return f"vapid t={t}.{b64(r)}, k={b64(pubblica(pem))}"


def valido(s):
    try: u = urllib.parse.urlsplit(s["endpoint"]); k = b64d(s["keys"]["p256dh"]); a = b64d(s["keys"]["auth"])
    except (KeyError, TypeError, ValueError, AttributeError): return None
    if u.scheme != "https" or u.port not in (None, 443) or not CONSEGNA.fullmatch(u.hostname or "") or len(s["endpoint"]) > 1500 or len(k) != 65 or k[0] != 4 or len(a) != 16: return None
    return {"dove": s["endpoint"], "p256dh": s["keys"]["p256dh"], "auth": s["keys"]["auth"]}


class Fermo(urllib.request.HTTPRedirectHandler):
    def redirect_request(s, *a): return None


def manda(c, titolo, testo):
    """→ "ok", "perso" (il telefono ha tolto gli avvisi) o "riprova" """
    corpo = cifra(json.dumps({"t": titolo[:120], "b": testo[:600]}, ensure_ascii=False).encode(), b64d(c["p256dh"]), b64d(c["auth"]))
    r = urllib.request.Request(c["dove"], corpo, {"Authorization": firma(c["dove"], mia()), "Content-Encoding": "aes128gcm", "Content-Type": "application/octet-stream", "TTL": "604800", "Urgency": "high", "User-Agent": "Avvisi/1.0"}, method="POST")
    try:
        with urllib.request.build_opener(Fermo).open(r, timeout=12): return "ok"
    except urllib.error.HTTPError as e: return "perso" if e.code in (404, 410) else "riprova"
    except OSError: return "riprova"


def gettone(tel):
    """collegamento per accendere gli avvisi: le cose di casa stanno dopo il #, che al sito non arriva"""
    g = secrets.token_urlsafe(18); k = b64(pubblica(mia()))
    with tutti() as d: d.setdefault(tel, {})["gettone"] = hashlib.sha256(g.encode()).hexdigest()
    return g, k


def di_chi(g):
    h = hashlib.sha256(str(g).encode()).hexdigest(); return next((i for i, c in leggi().items() if hmac.compare_digest(c.get("gettone", ""), h)), None)


def accendi(tel, sub):
    v = valido(sub)
    if v:
        with tutti() as d: d.setdefault(tel, {}).update(v)
    return bool(v)


def togli(tel):
    with tutti() as d: d.pop(tel, None)


def attivi(): return {i for i, c in leggi().items() if c.get("dove")}


def uno(tel, titolo, testo):
    c = leggi().get(tel, {}); e = manda(c, titolo, testo) if c.get("dove") else "perso"
    if e == "perso":
        with tutti() as d:
            if d.get(tel, {}).get("dove") == c.get("dove"): [d.get(tel, {}).pop(k, None) for k in ("dove", "p256dh", "auth")]
    return e


def novita(cosa, titolo, testo):
    """una volta sola per telefono e per versione: chi non è raggiungibile adesso lo riceve al prossimo giro"""
    for i, c in leggi().items():
        if c.get("dove") and c.get("detto") != cosa and uno(i, titolo, testo) == "ok":
            with tutti() as d:
                if i in d: d[i]["detto"] = cosa
