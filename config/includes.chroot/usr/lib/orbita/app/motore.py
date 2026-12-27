"""Il motore dei documenti: LibreOffice senza la sua interfaccia (LibreOfficeKit), chiamato da un filo solo.
L'interfaccia è tutta di Orbita: qui si disegnano pezzi di pagina ("tessere"), si mandano tasti e comandi, si ricevono avvisi."""
import collections, ctypes as C, json, os, sys, threading, time

DOVE = next((d for d in (os.environ.get("ORBITA_LO", ""), "/usr/lib/libreoffice/program", "/opt/libreoffice/program") if d and os.path.exists(d + "/libmergedlo.so")), "")
# l'ordine è quello di LibreOfficeKit.h: le funzioni nuove si aggiungono sempre in fondo
KIT = "destroy documentLoad getError documentLoadWithOptions freeError registerCallback getFilterTypes setOptionalFeatures setDocumentPassword getVersionInfo runMacro".split()
DOC = ("destroy saveAs getDocumentType getParts getPartPageRectangles getPart setPart getPartName setPartMode paintTile getTileMode getDocumentSize initializeForRendering registerCallback postKeyEvent postMouseEvent "
       "postUnoCommand setTextSelection getTextSelection paste setGraphicSelection resetSelection getCommandValues setClientZoom setClientVisibleArea createView destroyView setView getView getViewsCount renderFont "
       "getPartHash paintPartTile getViewIds setOutlineState paintWindow postWindow postWindowKeyEvent postWindowMouseEvent setViewLanguage postWindowExtTextInputEvent getPartInfo paintWindowDPI insertCertificate "
       "addCertificate getSignatureState renderShapeSelection postWindowGestureEvent createViewWithOptions selectPart moveSelectedParts resizeWindow getClipboard setClipboard getSelectionType removeTextContext "
       "renderFontOrientation paintWindowForView completeFunction setWindowTextSelection sendFormFieldEvent setBlockedCommandList renderSearchResult sendContentControlEvent getSelectionTypeAndText getDataArea "
       "getEditMode setViewTimezone setAccessibilityState getA11yFocusedParagraph getA11yCaretPosition setViewReadOnly getPresentationInfo createSlideRenderer postSlideshowCleanup renderNextSlideLayer").split()
P, I, L, U, Z = C.c_void_p, C.c_int, C.c_long, C.c_uint, C.c_bool
AVVISO = C.CFUNCTYPE(None, I, C.c_char_p, P)
libc = C.CDLL(None)
B = lambda s: C.c_char_p(s.encode())


class Cosa:
    """un oggetto C con la sua tabella di funzioni:  cosa("nome", tipo che torna, argomenti…)"""
    def __init__(s, p, nomi): s.p, s.v, s.n = p, C.cast(p, C.POINTER(P))[0], {n: i for i, n in enumerate(nomi)}
    def __call__(s, nome, torna, *a):
        a = [P(C.addressof(x._obj)) if hasattr(x, "_obj") else P(C.addressof(x)) if isinstance(x, C.Array) else x for x in a]
        f = C.cast(s.v + 8 + 8 * s.n[nome], C.POINTER(P))[0]
        return C.CFUNCTYPE(torna, P, *[P if x is None else type(x) for x in a])(f)(s.p, *a)
    def testo(s, nome, *a):
        p = s(nome, P, *a)
        if not p: return ""
        t = C.string_at(p).decode("utf-8", "replace"); libc.free(P(p)); return t


BASIC = os.path.join(os.path.dirname(os.path.abspath(__file__)), "ufficio", "orbita.bas")


def profilo(d):
    """il profilo di LibreOffice solo per Orbita, con dentro le nostre macro (e mai quelle dei documenti)"""
    b = os.path.join(d, "user/basic"); xl = '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE library:%s PUBLIC "-//OpenOffice.org//DTD OfficeDocument 1.0//EN" "%s.dtd">\n'
    ns = 'xmlns:library="http://openoffice.org/2000/library"'
    try: testo = open(BASIC, encoding="utf-8").read()
    except OSError: return
    for n in ("&&amp;", '"&quot;', "<&lt;", ">&gt;"): testo = testo.replace(n[0], n[1:])
    def metti(p, t):
        p = os.path.join(b, p); os.makedirs(os.path.dirname(p), exist_ok=True)
        try:
            if open(p, encoding="utf-8").read() == t: return
        except OSError: pass
        with open(p, "w", encoding="utf-8") as f: f.write(t)
    for k in ("script", "dialog"):
        metti(k + ".xlc", xl % ("libraries", "libraries") + f'<library:libraries {ns}>\n <library:library library:name="Standard" library:link="false"/>\n <library:library library:name="Orbita" library:link="false"/>\n</library:libraries>\n')
        for n in ("Standard", "Orbita"): metti(f"{n}/{k}.xlb", xl % ("library", "library") + f'<library:library {ns} library:name="{n}" library:readonly="false" library:passwordprotected="false">\n' + (' <library:element library:name="M"/>\n' if (n, k) == ("Orbita", "script") else "") + "</library:library>\n")
    metti("Orbita/M.xba", '<?xml version="1.0" encoding="UTF-8"?>\n<!DOCTYPE script:module PUBLIC "-//OpenOffice.org//DTD OfficeDocument 1.0//EN" "module.dtd">\n<script:module xmlns:script="http://openoffice.org/2000/script" script:name="M" script:language="StarBasic">' + testo + "</script:module>")


def gusti(d):
    """le preferenze del profilo, scritte prima che LibreOffice lo crei: griglia leggera, niente righe finte intorno alle tabelle, il salvataggio lo fa Orbita"""
    f = os.path.join(d, "user/registrymodifications.xcu")
    if os.path.exists(f): return
    v = [(f"/org.openoffice.Office.UI/ColorScheme/ColorSchemes/org.openoffice.Office.UI:ColorScheme['COLOR_SCHEME_LIBREOFFICE_{n}']/{k}", "Color", c) for n in ("AUTOMATIC", "LIGHT", "DARK") for k, c in (("CalcGrid", 0xDFE8F3), ("DocBoundaries", 0xDFE8F3))]
    v += [("/org.openoffice.Office.Writer/Content/Display", "TableBoundaries", "false"), ("/org.openoffice.Office.Recovery/AutoSave", "Enabled", "false"), ("/org.openoffice.Office.Common/Misc", "ShowTipOfTheDay", "false"), ("/org.openoffice.Office.Common/Save/Document", "WarnAlienFormat", "false")]
    os.makedirs(os.path.dirname(f), exist_ok=True)
    with open(f, "w", encoding="utf-8") as o:
        o.write('<?xml version="1.0" encoding="UTF-8"?>\n<oor:items xmlns:oor="http://openoffice.org/2001/registry" xmlns:xs="http://www.w3.org/2001/XMLSchema" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">\n'
                + "".join(f'<item oor:path="{p}"><prop oor:name="{n}" oor:op="fuse"><value>{x}</value></prop></item>\n' for p, n, x in v) + "</oor:items>\n")


class Motore:
    """tutto quello che tocca LibreOffice passa da qui, un lavoro alla volta; le tessere aspettano che i comandi abbiano finito"""
    def __init__(s, casa, avvisa, password, io=""):
        s.casa, s.io, s.k, s.d = casa, io, None, None; s._fatto = threading.Event(); s.mano = 0      # 0 niente in sospeso, 1 lettere o mouse, 2 un tasto che è un comando
        s._av = AVVISO(lambda t, p, _: (s._fatto.set() if t == 16 else None, avvisa(t, (p or b"").decode("utf-8", "replace"))))
        s._pw = AVVISO(lambda t, p, _: password(t, (p or b"").decode("utf-8", "replace")) if t in (20, 21) else None)
        s.coda, s.tess, s.c = collections.deque(), {}, threading.Condition(); threading.Thread(target=s._gira, daemon=True).start()

    def fai(s, f):
        with s.c: s.coda.append(f); s.c.notify()

    def tessera(s, k, f):                               # k già in attesa: la sostituisce
        with s.c: s.tess.pop(k, None); s.tess[k] = f; s.c.notify()

    def dimentica(s, tieni):                            # tessere chieste e non più in vista
        with s.c: s.tess = {k: f for k, f in s.tess.items() if tieni(k)}

    def _gira(s):
        while True:
            with s.c:
                while not s.coda and not s.tess: s.c.wait()
                f = s.coda.popleft() if s.coda else s.tess.pop(next(iter(s.tess)))
            try: f()
            except Exception as x: print("orbita ufficio:", repr(x), file=sys.stderr)

    def accendi(s):
        if s.k or not DOVE: return bool(s.k)
        os.environ["SAL_USE_VCLPLUGIN"] = "svp"; os.environ.setdefault("LOK_DISABLE_CORE_LOG", "1")
        nuovo = not os.path.exists(s.casa + "/user/basic/script.xlc")
        os.makedirs(s.casa, mode=0o700, exist_ok=True)
        gusti(s.casa)
        if not nuovo: profilo(s.casa)
        lib = C.CDLL(DOVE + "/libmergedlo.so", mode=C.RTLD_GLOBAL); lib.libreofficekit_hook_2.restype = P
        p = lib.libreofficekit_hook_2(B(DOVE), B("file://" + s.casa))
        if not p: return False
        try:                                            # dopo l'avvio, sennò se lo riprende lui: se il motore cade resta scritto dove (mai il testo dei documenti)
            import faulthandler
            f = os.path.join(os.path.dirname(s.casa), "caduta.txt")
            if os.path.exists(f) and os.path.getsize(f) > 200000: os.unlink(f)
            s._cad = open(f, "a", encoding="utf-8"); faulthandler.enable(s._cad)
        except OSError: pass
        if nuovo: profilo(s.casa)                       # la prima volta il profilo lo crea lui: le macro si aggiungono dopo
        s.k = Cosa(p, KIT); s.k("setOptionalFeatures", None, C.c_ulonglong(1 | 2 | 4 | 8)); s.k("registerCallback", None, s._pw, P(None)); return True

    def apri(s, url, lingua="it-IT", altro=""):
        """→ "" se è andata, altrimenti il perché"""
        if not s.accendi(): return "motore"
        if s.d: d, s.d = s.d, None; d("registerCallback", None, P(None), P(None)); d("destroy", None)
        p = s.k("documentLoadWithOptions", P, B(url), B(altro + f"Language={lingua},EnableMacrosExecution=true,MacroSecurityLevel=3"))
        if not p: return s.k.testo("getError") or "non si apre"
        s.d = Cosa(p, DOC); s.d("initializeForRendering", None, B(json.dumps({".uno:Author": {"type": "string", "value": s.io}, ".uno:ShowBorderShadow": {"type": "boolean", "value": "false"}, ".uno:HideWhitespace": {"type": "boolean", "value": "false"}, ".uno:SpellOnline": {"type": "boolean", "value": "true"}})))
        s.d("registerCallback", None, s._av, P(None)); return ""

    def uno(s, cmd, a=None):
        """il motore fa i comandi quando può: si aspetta la risposta, sennò i tasti battuti subito dopo gli passerebbero davanti"""
        if not s.d: return
        s.quiete(); s._fatto.clear()
        s.d("postUnoCommand", None, B(cmd if ":" in cmd else ".uno:" + cmd), B(json.dumps({k: {"type": t, "value": str(v).lower() if isinstance(v, bool) else str(v)} for k, (t, v) in (a or {}).items()})), Z(True))
        s._fatto.wait(.25)

    def quiete(s, da=1):
        """tasti e mouse il motore li mette in coda, e quelli che sono comandi (Invio, frecce, Tab) li rimette in coda una seconda volta:
        qui li finisce tutti, sennò la lettera battuta subito dopo gli passa davanti e finisce nel posto sbagliato"""
        if s.mano >= da and s.d: s.mano = 0; s.k("runMacro", I, B("macro:///Orbita.M.Avanti()"))

    def macro(s, nome, *a):
        if not s.k: return False
        s.quiete()
        f = os.path.join(os.environ.get("XDG_RUNTIME_DIR") or s.casa, f"orbita-fai.{os.getpid()}")
        with open(os.open(f, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), "w", encoding="utf-8") as o: o.write("\n".join(str(x).replace("\n", " ") for x in (nome, *a)) + "\n")
        try: return bool(s.k("runMacro", I, B(f'macro:///Orbita.M.Fai("{f}")')))
        finally: os.unlink(f)

    def dipingi(s, parte, w, h, x, y, tw, th):
        b = (C.c_ubyte * (w * h * 4))()
        if parte is None: s.d("paintTile", None, b, I(w), I(h), I(x), I(y), I(tw), I(th))
        else: s.d("paintPartTile", None, b, I(parte), I(0), I(w), I(h), I(x), I(y), I(tw), I(th))
        return b

    def misure(s): x, y = L(), L(); s.d("getDocumentSize", None, C.byref(x), C.byref(y)); return x.value, y.value

    def salva(s, percorso, fmt, opz=""): return bool(s.d("saveAs", I, B("file://" + _q(percorso)), B(fmt), B(opz) if opz else None))

    def diapositiva(s, n, w, h):
        """una diapositiva com'è davvero in proiezione (senza riquadri vuoti), a strati → ([(byte, w, h, oggetto, dove)], {strato: come entra}, com'è il passaggio)"""
        inf = json.loads(s.d.testo("getPresentationInfo") or "{}"); v = inf.get("slides", [])
        if n >= len(v): return [], {}, ""
        a, b = U(w), U(h)
        if not s.d("createSlideRenderer", Z, B(v[n]["hash"]), I(n), C.byref(a), C.byref(b), Z(True), Z(True)): return [], {}, ""
        out = []
        for _ in range(400):
            buf = (C.c_ubyte * (a.value * b.value * 4))(); bit, sc, js = Z(False), C.c_double(1), P()
            fine = s.d("renderNextSlideLayer", Z, buf, C.byref(bit), C.byref(sc), C.byref(js)); q = {}
            if js.value:
                try: q = json.loads(C.string_at(js.value).decode("utf-8", "replace"))
                except ValueError: pass
                libc.free(js)
            if bit.value:
                x = q.get("content") or {}; r = x.get("bounds"); W, H = max(1, inf.get("docWidth", 1)), max(1, inf.get("docHeight", 1))
                out.append((buf, a.value, b.value, x.get("hash", "") if q.get("type") == "animated" else "", (r["x"] / W, r["y"] / H, r["width"] / W, r["height"] / H) if r else None))
            if fine: break
        s.d("postSlideshowCleanup", None); return out, entrate(v[n]), v[n].get("transitionType", "")


def _secondi(t):
    try: return float(str(t).rstrip("s"))
    except ValueError: return 0.


def entrate(d):
    """dall'albero delle animazioni: per ogni oggetto che entra, a quale clic (0 = da solo), dopo quanto, per quanto e come"""
    v = {}; radice = (d.get("animations") or {}).get("root") or {}; clic = 0
    for seq in radice.get("children", []):
        if seq.get("nodeType") != "MainSequence": continue
        for passo in seq.get("children", []):
            if passo.get("begin") not in ("0s", "0", 0): clic += 1               # parte con un clic
            def gira(n, t, fine):                                                 # → quando finisce
                t += _secondi(n.get("begin", 0))
                if n.get("presetClass"):
                    if n["presetClass"] != "Entrance": return t
                    dur = max([_secondi(x.get("dur", 0)) for x in n.get("children", [])] or [0]); nome = n.get("presetId", "").replace("ooo-entrance-", ""); verso = n.get("presetSubType", "") or ""
                    for x in n.get("children", []):
                        if x.get("targetElement"): v.setdefault(x["targetElement"], {"clic": clic, "dopo": round(t * 1000), "dura": round(min(3, max(.2, dur)) * 1000), "come": nome, "verso": verso}); break
                    return t + dur
                e = t
                for c in n.get("children", []): e = max(e, gira(c, t, e))
                return e
            t = 0.
            for gruppo in passo.get("children", []): t = max(t, gira(gruppo, 0. if "s" in str(gruppo.get("begin", "")) and _secondi(gruppo["begin"]) else t, t))
    return v


def _q(p):
    import urllib.parse
    return urllib.parse.quote(p)
