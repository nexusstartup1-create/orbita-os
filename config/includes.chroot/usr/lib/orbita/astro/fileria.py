"""Spostare e copiare file per tipo da una cartella a un'altra: è un lavoro da non far indovinare a nessun modello.
«sposta tutte le foto che sono in Scaricati dentro una cartella nuova che si chiama Mare». Non sovrascrive mai niente."""
import os, re, shutil

TIPI = {"foto|immagini|photos?|pictures|images": "jpg jpeg png gif webp heic heif bmp tif tiff avif raw dng cr2 nef svg", "video|filmati|videos|movies": "mp4 mkv mov avi webm m4v mpg mpeg",
        "musica|canzoni|audio|music|songs": "mp3 flac ogg opus m4a wav aac", "pdf": "pdf", "documenti|documents": "pdf doc docx odt rtf txt md pages", "fogli(?: di calcolo)?|spreadsheets": "xls xlsx ods csv numbers",
        "presentazioni|presentations": "ppt pptx odp key", "zip|archivi|archives": "zip rar 7z tar gz xz bz2"}
CASE = {"scaricati|download|downloads": ("Scaricati", "Downloads"), "documenti|documents": ("Documenti", "Documents"), "immagini|pictures": ("Immagini", "Pictures"), "scrivania|desktop": ("Scrivania", "Desktop"),
        "musica|music": ("Musica", "Music"), "video|videos": ("Video", "Videos")}
_t, _c = "|".join(TIPI), "|".join(CASE)
FRASE = re.compile(rf"""^\W*(?P<f>sposta|metti|raccogli|copia|move|put|copy)\s+(?:tutt[eio]\s+|all\s+)?(?:le\s+|i\s+|gli\s+|la\s+|il\s+|the\s+|my\s+)?(?P<t>{_t})\s+
    (?:(?:che\s+(?:sono|sta\w*|ci\s+sono)|that\s+are)\s+)?(?:in|nei|nella|negli|nelle|nel|sulla|sul|di|da|dai|dalla|dagli|from|on)\s+(?:the\s+|my\s+)?(?:cartella\s+)?(?P<d>{_c})(?:\s+folder)?\s+
    (?:dentro|in|into|to|nella|nel|a)\s+(?:(?:una?|la|a|the)\s+)?(?:nuova\s+|new\s+)?(?:cartella|folder)\s+(?:nuova\s+)?(?:(?:che\s+si\s+chiama|chiamata|di\s+nome|called|named)\s+)?["«“']?(?P<n>[^"»”'/\\]{{1,60}}?)["»”']?\s*[.!]?$""", re.I | re.X)


def capisci(t):
    """→ (copia?, estensioni, cartella di partenza, cartella d'arrivo), o None se la frase non è esattamente questa"""
    m = FRASE.match(t.strip())
    if not m or m["n"].startswith(".") or m["n"].lower() in ("nuova", "new") or re.search(r"\b(?:e|poi|ma|tranne|and|then|but|except)\b", m["n"], re.I): return None      # chiede altro: ci pensa il modello
    casa = os.path.expanduser("~"); est = next(v.split() for k, v in TIPI.items() if re.fullmatch(k, m["t"], re.I))
    da = next((os.path.join(casa, n) for k, v in CASE.items() if re.fullmatch(k, m["d"], re.I) for n in v if os.path.isdir(os.path.join(casa, n))), None)
    if not da: return None
    n = m["n"].strip(); a = os.path.join(da, n)
    if not os.path.isdir(a) and os.path.isdir(os.path.join(casa, n)): a = os.path.join(casa, n)
    return m["f"].lower() in ("copia", "copy"), est, da, a


def fai(copia, est, da, a, ferma=lambda: False):
    """→ quanti. Se il nome c'è già ne trova un altro: «foto (2).jpg»"""
    nomi = sorted(e.name for e in os.scandir(da) if e.is_file(follow_symlinks=False) and not e.name.startswith(".") and e.name.rpartition(".")[2].lower() in est)
    if not nomi: return 0
    os.makedirs(a, exist_ok=True); fatti = 0
    for n in nomi:
        if ferma(): break
        b, p, x = n.rpartition("."); q = os.path.join(a, n); i = 2
        while os.path.lexists(q): q = os.path.join(a, f"{b} ({i}).{x}"); i += 1
        (shutil.copy2 if copia else shutil.move)(os.path.join(da, n), q); fatti += 1
    return fatti
