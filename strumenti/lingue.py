"""Le lingue di Orbita: dai testi in strumenti/lingue/ ai file che leggono shell e app (usr/share/orbita/lingue/).
   python strumenti/lingue.py            scrive tutto          (serve PySide6: i nomi delle lingue li sa Qt)
   python strumenti/lingue.py cerca      controlla che ogni testo usato nel codice stia in chiavi.txt
chiavi.txt ha un testo italiano per riga (prima quelli che si vedono sempre); CODICE.txt le traduzioni, riga per riga.
Una riga vuota o mancante = si usa l'inglese. CODICE.auto.txt (se c'è): traduzioni automatiche, valgono solo dove manca quella scritta a mano."""
import glob, json, os, re, sys, unicodedata
QUI = os.path.dirname(os.path.abspath(__file__)); D = os.path.join(QUI, "lingue"); R = os.path.join(QUI, "../config/includes.chroot"); O = os.path.join(R, "usr/share/orbita/lingue")
righe = lambda p: [l.rstrip("\n") for l in open(p, encoding="utf-8")] if os.path.exists(p) else []
# lingua di Qt → (disposizione xkb, variante); le altre partono dalla tastiera americana
TASTI = {k: v for g in ("it it|en us|es es|fr fr|de de|pt pt|pt_BR br|nl us:intl|pl pl|ro ro|sq al|cs cz|sk sk|hu hu|sv se|da dk|nb no|nn no|fi fi|el gr|bg bg|sr rs|hr hr|bs ba|sl si|mk mk|uk ua|ru ru|be by|tr tr|az az|kk kz|ky kg|uz uz|tg tj|mn mn|ka ge|hy am|ar ara|he il|fa ir|ur pk|ps af|hi in|mr in|ne np|sa in|bn bd|pa in:guru|gu in:guj|ta in:tamilnet|te in:tel|kn in:kan|ml in:mal|or in:ori|si lk|th th|lo la|km kh|my mm|vi vn|zh cn|zh_Hant tw|yue tw|ja jp|ko kr|et ee|lv lv|lt lt|is is|ga ie|cy gb|gd gb|eu es|ca es|gl es|br fr|co fr|oc fr|fur it|sc it|lld it|scn it|lb ch|gsw ch|fy us:intl|af za|am et|dv mv|dz bt|bo cn:tib|ckb iq|ku tr:ku|mt mt|fo fo|tk tm|tt ru:tt|ba ru:bak|cv ru:cv|os ru:os_legacy|sah ru:sah|sw ke|ha ng:hausa|yo ng:yoruba|ig ng:igbo|tn bw|wo sn|fil ph|id us|ms us").split("|") for k, v in [g.split(" ")]}
NOMI = {"zh": "简体中文", "zh_Hant": "繁體中文", "pt": "Português", "pt_BR": "Português (Brasil)", "es": "Español", "en": "English", "sr": "Српски", "nb": "Norsk bokmål", "fil": "Filipino"}
LOCALE = {"it": "it_IT", "en": "en_US", "zh": "zh_CN", "zh_Hant": "zh_TW", "pt": "pt_PT", "pt_BR": "pt_BR", "ar": "ar_EG", "sr": "sr_RS", "fil": "fil_PH", "nb": "nb_NO"}

EREDITA = {"pt": "pt_BR"}        # quello che manca lo prende da qui, prima che dall'inglese


def usati():
    k = set()
    for p in glob.glob(R + "/etc/skel/.config/quickshell/orbita/*.qml") + glob.glob(R + "/usr/lib/orbita/app/**/*.qml", recursive=True): k |= {json.loads(m) for m in re.findall(r'(?:(?:Tr|Ui)\.t|\bT)\(("(?:[^"\\]|\\.)*")', open(p, encoding="utf-8").read())}
    for p in glob.glob(R + "/usr/lib/orbita/app/*.py") + [R + "/usr/lib/orbita/cura.py"]: k |= {m for m in re.findall(r'\bT\("((?:[^"\\]|\\.)*)"', open(p, encoding="utf-8").read())}
    return k


def main():
    chiavi = righe(D + "/chiavi.txt"); base = next((i for i, l in enumerate(chiavi) if l == "---"), len(chiavi))      # sopra la riga --- le cose principali
    if "cerca" in sys.argv:
        m = sorted(usati() - set(chiavi)); print("\n".join(m)); print(len(m), "mancano in chiavi.txt,", len(chiavi), "ci sono"); return bool(m)
    os.makedirs(O, exist_ok=True); err = 0; liv = {"it": 2}
    veri = [i for i, k in enumerate(chiavi) if k and k != "---"]
    for p in sorted(glob.glob(D + "/*.txt")):
        c = os.path.basename(p)[:-4]
        if c == "chiavi" or c.endswith(".auto"): continue
        t = righe(p); a = righe(f"{D}/{EREDITA.get(c, c + '.auto')}.txt"); d = {}
        if len(t) > len(chiavi): print(c, "ha", len(t), "righe, le chiavi sono", len(chiavi)); err = 1
        if len(t) > base and t[base] != "---": print(c, "è sfasata: alla riga", base + 1, "c'è", repr(t[base])); err = 1; continue
        for i in veri:
            v = (t[i] if i < len(t) else "") or (a[i] if i < len(a) else "")
            if not v: continue
            if sorted(re.findall(r"%\d", v)) != sorted(re.findall(r"%\d", chiavi[i])): print(c, i + 1, "segnaposto diversi:", chiavi[i], "→", v); err = 1; continue
            d[chiavi[i]] = v
        json.dump(d, open(f"{O}/{c}.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
        principali = [i for i in veri if i < base]; liv[c] = 2 if len(d) >= len(veri) * .97 else 1
        manca = [chiavi[i] for i in principali if chiavi[i] not in d]
        if manca: print(c, "mancano fra le principali:", manca[:5], len(manca)); err = 1
        print(f"{c:8} {len(d)}/{len(veri)}")
    from PySide6.QtCore import QLocale
    el = {}
    for l in QLocale.matchingLocales(QLocale.Language.AnyLanguage, QLocale.Script.AnyScript, QLocale.Country.AnyCountry):
        c = l.name().split("_")[0]
        if c in ("C", "", "zh", "prg", "vo", "eo", "ia", "io", "ie", "jbo") or c in el: continue
        b = QLocale(c); n = b.nativeLanguageName()
        if b.language() != l.language() or not n: continue
        el[c] = [n[:1].upper() + n[1:], b.name(), QLocale.languageToString(b.language())]
    for c in list(liv) + ["zh", "zh_Hant", "eo"]:
        b = QLocale(LOCALE.get(c, c)); el[c] = [NOMI.get(c) or (b.nativeLanguageName()[:1].upper() + b.nativeLanguageName()[1:]), LOCALE.get(c, b.name()), QLocale.languageToString(b.language())]
    fuori = []
    for c, (n, loc, en) in el.items():
        if not re.fullmatch(r"[a-z]{2,3}(_[A-Za-z]+)?", c): continue
        k, _, v = TASTI.get(c, "us").partition(":"); fuori.append([c, n, loc, k, v, liv.get(c, 0), {"pt_BR": "Portuguese (Brazil)", "zh": "Chinese (Simplified)", "zh_Hant": "Chinese (Traditional)"}.get(c, en)])
    fuori.sort(key=lambda l: (not re.match(r"[A-Za-zÀ-žĐ]", l[1]), unicodedata.normalize("NFD", l[1]).casefold()))
    json.dump(fuori, open(O + "/elenco.json", "w", encoding="utf-8"), ensure_ascii=False, separators=(",", ":"))
    print(len(fuori), "lingue,", sum(l[5] > 0 for l in fuori), "tradotte"); return err


if __name__ == "__main__": sys.exit(main())
