"""Le lingue di Orbita per i programmi in Python: T("Testo in italiano %1", valore). La chiave è il testo italiano."""
import json, os, re

DOVE = os.environ.get("ORBITA_LINGUE") or next((d for d in ("/usr/share/orbita/lingue", os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../share/orbita/lingue")) if os.path.isdir(d)), "/usr/share/orbita/lingue")
CONF = os.path.join(os.path.expanduser("~"), ".config/orbita")
testi = {}
_elenco = []


def _j(n, d):
    try:
        with open(os.path.join(DOVE, n + ".json"), encoding="utf-8") as f: return json.load(f)
    except (OSError, ValueError): return d


def elenco():
    """[codice, nome, locale, tastiera, variante, quanto è tradotta]"""
    if not _elenco: _elenco.extend(_j("elenco", [["it", "Italiano", "it_IT", "it", "", 2]]))
    return _elenco


def voce(c): return next((l for l in elenco() if l[0] == c), ["it", "Italiano", "it_IT", "it", "", 2])


def dal_sistema():
    """nessuno ha ancora scelto: la lingua del sistema se Orbita la conosce, sennò inglese"""
    l = (os.environ.get("LANG") or "").split(".")[0].split("@")[0]
    if l in ("", "C", "POSIX"): return "it"
    v = next((x for x in elenco() if x[2] == l), None) or next((x for x in elenco() if x[0] in (l, l.split("_")[0])), None)
    return v[0] if v else "en"


def codice():
    try:
        with open(os.path.join(CONF, "lingua"), encoding="utf-8") as f: c = f.read().strip()
    except OSError: return dal_sistema()
    return c if re.fullmatch(r"[a-z]{2,3}(_[A-Za-z]+)?", c) else "it"


def carica(c=None):
    c = c or codice(); testi.clear()
    if c != "it": testi.update(_j("en", {})); testi.update(_j(c, {}) if c != "en" else {})


def T(k, *a):
    s = testi.get(k) or k
    for i, v in enumerate(a, 1): s = s.replace(f"%{i}", str(v), 1)
    return s


carica()
