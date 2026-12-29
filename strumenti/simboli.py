"""I simboli di Orbita (rete, volume, notifiche, menu…), disegnati una volta sola per la shell e per le app.
Griglia 24×24, tratto 1.9 con le punte tonde. S = le linee; F = la forma chiusa che prende un fondo tenue dello stesso colore.
Da linee e fondo nascono i simboli PIENI che si vedono: il corpo pieno con i dettagli ritagliati, e ciò che sta fuori in un tono più tenue.
   cometa-venv/bin/python strumenti/simboli.py [anteprima.png]     riscrive Icons.qml (shell) e la tabella dei simboli in ui/Ui.qml (app)"""
import math, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import forme
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot")


def cerchio(x, y, r): return f"M{x - r:g} {y:g}a{r:g} {r:g} 0 1 0 {2 * r:g} 0a{r:g} {r:g} 0 1 0 {-2 * r:g} 0z"
def ret(x, y, w, h, r): return f"M{x + r:g} {y:g}h{w - 2 * r:g}a{r:g} {r:g} 0 0 1 {r:g} {r:g}v{h - 2 * r:g}a{r:g} {r:g} 0 0 1 {-r:g} {r:g}h{-(w - 2 * r):g}a{r:g} {r:g} 0 0 1 {-r:g} {-r:g}v{-(h - 2 * r):g}a{r:g} {r:g} 0 0 1 {r:g} {-r:g}z"


def ruota(n=8, a=6.9, b=9.3):
    """ingranaggio con i denti smussati"""
    p = []
    for i in range(n):
        c = 2 * math.pi * i / n - math.pi / 2; s = 2 * math.pi / n
        for d, r in ((-.33, a), (-.17, b), (.17, b), (.33, a)): p.append((12 + r * math.cos(c + d * s), 12 + r * math.sin(c + d * s)))
    m = lambda q, w: ((q[0] + w[0]) / 2, (q[1] + w[1]) / 2); o = "M%.2f %.2f" % m(p[-1], p[0])
    for i, q in enumerate(p): o += "Q%.2f %.2f %.2f %.2f" % (*q, *m(q, p[(i + 1) % len(p)]))
    return o + "z"


def raggi(a, b, n=8): return "".join("M%.2f %.2fL%.2f %.2f" % (12 + a * math.cos(t), 12 + a * math.sin(t), 12 + b * math.cos(t), 12 + b * math.sin(t)) for t in (2 * math.pi * i / n for i in range(n)))


CASSA = "M4.4 9.3h2.5l4.3-3.9c.6-.5 1.4-.1 1.4.7v11.800c0 .8-.8 1.200-1.400.7l-4.300-3.900H4.400A1.400 1.400 0 0 1 3 13.300v-2.600a1.400 1.400 0 0 1 1.400-1.400z"
SCUDO = "M12.500 3.200l6 2.200c.6.2 1 .8 1 1.400v4.300c0 4.600-3 7.800-6.900 9.600-.4.2-.8.2-1.200 0-3.900-1.800-6.900-5-6.900-9.600V6.800c0-.6.4-1.200 1-1.400l6-2.200c.3-.1.700-.1 1 0z"
CAMPANA = "M12 3.300a5.700 5.700 0 0 0-5.700 5.700c0 4.900-1.900 6-1.900 7.400 0 .6.5 1 1.100 1h13c.6 0 1.100-.4 1.100-1 0-1.400-1.900-2.500-1.900-7.400A5.700 5.700 0 0 0 12 3.300z"
CARTELLA = "M3 7.300A2.300 2.300 0 0 1 5.300 5h3.200c.6 0 1.200.3 1.600.7l1.100 1.200c.3.300.7.5 1.100.5h6.400A2.300 2.300 0 0 1 21 9.700v7A2.300 2.300 0 0 1 18.700 19H5.300A2.300 2.300 0 0 1 3 16.700z"
FOGLIO = "M7.200 3h5.900c.5 0 1 .2 1.400.6l4.300 4.300c.4.400.6.9.6 1.400v9.500a2.200 2.200 0 0 1-2.200 2.200H7.200A2.200 2.200 0 0 1 5 18.800V5.200A2.200 2.200 0 0 1 7.200 3z"
BIDONE = "M6 7.200l.8 11.700a2.200 2.200 0 0 0 2.200 2.100h6a2.200 2.200 0 0 0 2.200-2.100L18 7.200z"
LUNA = "M20.300 14.300A8.600 8.600 0 0 1 9.700 3.700c.1-.4-.3-.8-.7-.6a9.300 9.300 0 1 0 11.900 11.900c.2-.4-.2-.8-.6-.7z"
MIC = "M12 3a3.200 3.200 0 0 1 3.200 3.200v5a3.200 3.200 0 0 1-6.400 0v-5A3.200 3.200 0 0 1 12 3z"
LUCCHETTO = ret(5, 10.5, 14, 10.5, 2.8)
CASA = "M4.500 10.700c0-.6.300-1.100.7-1.500l5.500-4.700c.8-.7 1.800-.7 2.600 0l5.500 4.700c.4.400.7.9.7 1.500v7.600a2 2 0 0 1-2 2h-11a2 2 0 0 1-2-2z"
NUVOLA = "M7.200 18.500a4.700 4.700 0 0 1-.4-9.400 5.800 5.800 0 0 1 11.200 1.300 4.100 4.100 0 0 1-.6 8.100z"
DISCO = "M6.500 5.300A2 2 0 0 1 8.400 4h7.200a2 2 0 0 1 1.900 1.300l2.900 8c.1.300.1.500.1.800v3.600a2.300 2.300 0 0 1-2.300 2.300H5.800a2.300 2.300 0 0 1-2.300-2.300v-3.600c0-.3 0-.5.100-.8z"
FINESTRA = ret(3, 4.5, 18, 15, 3)
SCHERMO = ret(3, 4, 18, 12.5, 2.6)
MATITA = "M4.300 16.300L15.600 5a2.400 2.400 0 0 1 3.400 3.400L7.700 19.700l-4 .7z"
CUFFIE = "M3.700 14.200h1.600A1.700 1.700 0 0 1 7 15.900v2.900a1.700 1.700 0 0 1-1.700 1.700 1.600 1.600 0 0 1-1.600-1.600zM20.300 14.200h-1.600a1.700 1.700 0 0 0-1.700 1.700v2.900a1.700 1.700 0 0 0 1.700 1.700 1.600 1.600 0 0 0 1.600-1.600z"
Q4 = [ret(3.6, 3.6, 7.2, 7.2, 2.1), ret(13.2, 3.6, 7.2, 7.2, 2.1), ret(3.6, 13.2, 7.2, 7.2, 2.1), ret(13.2, 13.2, 7.2, 7.2, 2.1)]
PLAY = "M7.500 5.200v13.600c0 .9 1 1.500 1.800 1l10.800-6.800c.7-.5.7-1.500 0-2L9.300 4.200c-.8-.5-1.800.1-1.800 1z"
FRECCIA_CERCHIO = "M19.800 12a7.800 7.800 0 1 1-2.300-5.500l2.300 2.300M19.800 4.200v4.600h-4.600"
WIFI = "M2.400 9.200A13.600 13.600 0 0 1 21.600 9.200M5.700 12.700A9 9 0 0 1 18.300 12.700M8.900 16.100A4.500 4.500 0 0 1 15.100 16.100"

# nome: (linee, fondo)
S = {
    "wifi": (WIFI + "M12 19.400h.01", ""), "wifiOff": ("M3.500 3.500l17 17M8.900 16.100A4.500 4.500 0 0 1 13.700 15.100M5.700 12.700A9 9 0 0 1 10 10.300M14.900 10.700A9 9 0 0 1 18.300 12.700M2.400 9.200A13.600 13.600 0 0 1 6.900 6.300M10.400 5.300A13.600 13.600 0 0 1 21.600 9.200M12 19.400h.01", ""),
    "bt": ("M7 7.600l10 8.800-5 4.300V3.300l5 4.300L7 16.400", ""), "cable": ("M8.500 3v4.500M15.500 3v4.500M6.700 7.500h10.600a1.200 1.200 0 0 1 1.200 1.200v2.800a6.500 6.500 0 0 1-13 0V8.700a1.200 1.200 0 0 1 1.200-1.200zM12 18v3", "M6.700 7.500h10.600a1.200 1.200 0 0 1 1.200 1.200v2.800a6.500 6.500 0 0 1-13 0V8.700a1.200 1.200 0 0 1 1.200-1.200z"),
    "vol": (CASSA + "M15.900 9.200a4 4 0 0 1 0 5.600M18.500 6.600a7.700 7.700 0 0 1 0 10.800", CASSA), "volOff": (CASSA + "M16.500 9.500l5 5M21.500 9.500l-5 5", CASSA), "cassa": (CASSA, CASSA),
    "mic": (MIC + "M5.600 11.200a6.400 6.400 0 0 0 12.800 0M12 17.600V21M9 21h6", MIC), "micOff": ("M3.500 3.500l17 17M8.800 8.800v2.400a3.200 3.200 0 0 0 5.200 2.500M15.200 10.700V6.200a3.200 3.200 0 0 0-6-1.500M5.600 11.200a6.400 6.400 0 0 0 10.600 4.800M18.400 11.200c0 .9-.2 1.800-.5 2.600M12 17.600V21M9 21h6", ""),
    "bell": (CAMPANA + "M9.700 20.400a2.600 2.600 0 0 0 4.600 0", CAMPANA), "bell0": ("M3.500 3.500l17 17M8.200 4.800A5.700 5.700 0 0 1 17.700 9c0 1.800.3 3.100.6 4.100M6.400 8.300c.1 5.500-2 6.600-2 8.100 0 .6.5 1 1.100 1h11.900M9.700 20.400a2.600 2.600 0 0 0 4.600 0", ""),
    "moon": (LUNA, LUNA), "sun": (cerchio(12, 12, 4.1) + raggi(7.4, 9.4), cerchio(12, 12, 4.1)), "half": (cerchio(12, 12, 8.8) + "M12 3.200v17.600", "M12 3.200a8.800 8.800 0 0 1 0 17.600z"),
    "shield": (SCUDO, SCUDO), "shieldCheck": (SCUDO + "M8.800 11.900l2.300 2.300 4.200-4.400", SCUDO), "vpn": (SCUDO + "M12 12.300v2.700" + cerchio(12, 10.3, 1.8), SCUDO),
    "onion": ("M12 20.800a7 7 0 0 0 7-7c0-4.200-3.400-5.400-5-7.800-.6-.9-.6-1.900-.4-2.800-2.800 1-3.400 2.900-4.900 4.500C7.100 9.300 5 10.700 5 13.800a7 7 0 0 0 7 7zM12 20.800a3.600 3.600 0 0 0 3.600-3.700c0-2.300-2-3.300-3.200-5.400-1.300 2.100-4 3.100-4 5.400a3.600 3.600 0 0 0 3.600 3.700z", "M12 20.800a7 7 0 0 0 7-7c0-4.200-3.400-5.400-5-7.800-.6-.9-.6-1.900-.4-2.800-2.800 1-3.400 2.900-4.900 4.500C7.100 9.300 5 10.700 5 13.800a7 7 0 0 0 7 7z"),
    "battery": (ret(2.5, 7, 17, 10, 3) + "M22 10.700v2.600", ret(2.5, 7, 17, 10, 3)), "lock": (LUCCHETTO + "M8 10.500V7.300a4 4 0 0 1 8 0v3.200M12 14.500v2.500", LUCCHETTO), "power": ("M12 3.200v8.300M7 6.300a8 8 0 1 0 10 0", ""), "restart": (FRECCIA_CERCHIO, ""),
    "gear": (ruota() + cerchio(12, 12, 2.9), ruota()), "search": (cerchio(10.8, 10.8, 6.8) + "M15.900 15.900L20.500 20.500", cerchio(10.8, 10.8, 6.8)), "grid": ("".join(Q4), "".join(Q4)),
    "folder": (CARTELLA, CARTELLA), "folderPlus": (CARTELLA + "M12 10.500v5.400M9.300 13.200h5.400", CARTELLA), "doc": (FOGLIO + "M8.700 12.500h7M8.700 16.300h4.600", FOGLIO), "trash": ("M4 7.200h16M9 7V5.200A1.700 1.700 0 0 1 10.700 3.500h2.600A1.700 1.700 0 0 1 15 5.200V7" + BIDONE + "M10.200 11.200v5.600M13.800 11.200v5.600", BIDONE),
    "disk": (DISCO + "M3.700 13.800h16.600M16.500 17h.01", DISCO), "update": ("M12 7.500v8M8.700 12.300l3.300 3.300 3.300-3.300" + cerchio(12, 12, 8.8), cerchio(12, 12, 8.8)), "download": ("M12 4v10.500M7.700 10.500l4.300 4.300 4.300-4.300M4.500 16.500v1.700A2.300 2.300 0 0 0 6.800 20.500h10.400a2.300 2.300 0 0 0 2.300-2.300v-1.700", ""),
    "globe": (cerchio(12, 12, 8.8) + "M3.200 12h17.600M12 3.200c3.400 3.300 3.400 14.300 0 17.600M12 3.200c-3.400 3.300-3.400 14.300 0 17.600", cerchio(12, 12, 8.8)), "home": (CASA + "M9.800 20.200v-4.700a2.200 2.200 0 0 1 4.400 0v4.700", CASA), "pc": (SCHERMO + "M8.500 20.500h7M12 16.500v4", SCHERMO), "laptop": (ret(4.5, 5, 15, 10.5, 2.4) + "M2.500 19h19", ret(4.5, 5, 15, 10.5, 2.4)),
    "speaker": (CASSA + "M15.900 9.200a4 4 0 0 1 0 5.600", CASSA), "headset": ("M4 14.500V12a8 8 0 0 1 16 0v2.500" + CUFFIE, CUFFIE), "mouse": (ret(6, 2.8, 12, 18.4, 6) + "M12 7v3.300", ret(6, 2.8, 12, 18.4, 6)), "keys": (ret(2.5, 6, 19, 12, 3) + "M6.700 10h.01M10.200 10h.01M13.800 10h.01M17.300 10h.01M8.500 14h7", ret(2.5, 6, 19, 12, 3)),
    "play": (PLAY, PLAY), "pause": (ret(6, 4.5, 4.4, 15, 1.7) + ret(13.6, 4.5, 4.4, 15, 1.7), ret(6, 4.5, 4.4, 15, 1.7) + ret(13.6, 4.5, 4.4, 15, 1.7)),
    "ramo": (cerchio(6.500, 5.500, 2.500) + cerchio(6.500, 18.500, 2.500) + cerchio(17.500, 7.500, 2.500) + "M6.500 8v8M17.500 10c0 4-4 4.500-7 5-2 .4-4 .8-4 1", cerchio(6.500, 5.500, 2.500) + cerchio(6.500, 18.500, 2.500) + cerchio(17.500, 7.500, 2.500)),
    "server": (ret(3.500, 4, 17, 7, 2.200) + ret(3.500, 13, 17, 7, 2.200) + "M7.200 7.500h.01M7.200 16.500h.01M11.500 7.500h5M11.500 16.500h5", ret(3.500, 4, 17, 7, 2.200) + ret(3.500, 13, 17, 7, 2.200)),
    "stop": (ret(5.500, 5.500, 13, 13, 3), ret(5.500, 5.500, 13, 13, 3)), "prev": ("M18.500 6.300v11.400c0 .9-1 1.400-1.700.9L9 12.900c-.6-.4-.6-1.300 0-1.700l7.800-5.800c.700-.5 1.700 0 1.700.9zM5.500 5v14", "M18.500 6.300v11.400c0 .9-1 1.400-1.700.9L9 12.900c-.6-.4-.6-1.300 0-1.700l7.800-5.800c.700-.5 1.700 0 1.700.9z"), "next": ("M5.500 6.300v11.400c0 .9 1 1.400 1.700.9l7.800-5.700c.6-.4.6-1.300 0-1.700L7.200 5.400c-.7-.5-1.700 0-1.700.9zM18.500 5v14", "M5.500 6.300v11.400c0 .9 1 1.400 1.700.9l7.800-5.700c.6-.4.6-1.300 0-1.700L7.200 5.400c-.7-.5-1.700 0-1.700.9z"),
    "print": ("M7 8.5V4.800c0-.7.6-1.300 1.300-1.300h7.400c.7 0 1.300.6 1.300 1.300v3.700M7 17H5.300A2.300 2.300 0 0 1 3 14.700v-3.900a2.300 2.300 0 0 1 2.300-2.300h13.400a2.300 2.300 0 0 1 2.300 2.300v3.900a2.300 2.300 0 0 1-2.300 2.300H17M7 14h10v6.500H7z", ""), "close": ("M6.500 6.500l11 11M17.500 6.500l-11 11", ""), "plus": ("M12 5v14M5 12h14", ""), "minus": ("M5 12h14", ""), "check": ("M5 12.700l4.500 4.500L19 7.300", ""), "arrow": ("M4.500 12h15M13.500 6l6 6-6 6", ""), "chevron": ("M9.500 6l6 6-6 6", ""), "sort": ("M4 6.500h16M4 12h10.500M4 17.500h6", ""),
    "pencil": (MATITA + "M13.500 7.100l3.400 3.400", MATITA), "open": ("M13.500 4h6.500v6.500M20 4l-8.500 8.500M10.500 5.500H7A2.800 2.800 0 0 0 4.200 8.300V17A2.800 2.800 0 0 0 7 19.800h8.700a2.800 2.800 0 0 0 2.800-2.800v-3.500", ""), "sparkle": ("M11 3.800l1.700 4.700c.2.600.7 1.100 1.300 1.300l4.700 1.700-4.700 1.700c-.6.2-1.100.7-1.300 1.300L11 19.200l-1.700-4.700c-.2-.6-.7-1.100-1.300-1.300l-4.700-1.700L8 9.800c.6-.2 1.100-.7 1.300-1.300zM19 3.500v3.600M17.200 5.300h3.600", "M11 3.800l1.700 4.700c.2.600.7 1.100 1.300 1.300l4.700 1.700-4.700 1.700c-.6.2-1.100.7-1.300 1.300L11 19.200l-1.700-4.700c-.2-.6-.7-1.100-1.300-1.300l-4.700-1.700L8 9.800c.6-.2 1.100-.7 1.300-1.300z"),
    "term": (FINESTRA + "M7.500 9.500l2.700 2.600-2.700 2.600M12.500 14.700h4", FINESTRA), "code": ("M8 7.500L3.500 12 8 16.500M16 7.500l4.500 4.500-4.500 4.500M13.700 5l-3.400 14", ""), "box": ("M4 7.700l7-3.800c.6-.3 1.400-.3 2 0l7 3.800v8.600l-7 3.800c-.6.3-1.400.3-2 0l-7-3.800zM4 7.700l8 4.400 8-4.400M12 12.100v8.200", "M4 7.700l7-3.800c.6-.3 1.400-.3 2 0l7 3.800v8.600l-7 3.800c-.6.3-1.400.3-2 0l-7-3.800z"), "port": (ret(4, 5.5, 16, 13, 3) + "M8 10h2M8 14h2M14 10h2M14 14h2", ret(4, 5.5, 16, 13, 3)),
    "plane": ("M10.500 3.500l2.200 5.800h5.600c1 0 1.900.9 1.900 2s-.9 2-1.900 2h-5.600l-2.200 5.800H8.700l1-5.800H6.200L4.700 15H3.500l.8-3.700-.8-3.700h1.200l1.500 1.700h3.500l-1-5.800z", ""), "cloud": (NUVOLA, NUVOLA), "rain": ("M7.200 15.500a4.700 4.700 0 0 1-.4-9.400 5.800 5.800 0 0 1 11.200 1.300 4.100 4.100 0 0 1-.6 8.100M8.500 18.500l-1 2.500M12.500 18.500l-1 2.500M16.500 18.500l-1 2.500", ""), "snow": ("M7.200 15.500a4.700 4.700 0 0 1-.4-9.400 5.800 5.800 0 0 1 11.200 1.300 4.100 4.100 0 0 1-.6 8.100M8 19h.01M12 20.500h.01M16 19h.01", ""), "fog": ("M4 10h16M2.500 14h19M6 18h12M7 6h10", ""),
    "target": (cerchio(12, 12, 8.8) + cerchio(12, 12, 4) + "M12 12h.01", cerchio(12, 12, 8.8)), "bed": ("M3 6v13M3 16.500h18M21 19v-5.500a3 3 0 0 0-3-3h-7v6" + cerchio(7, 12, 1.9), ""), "film": (ret(3.5, 5, 17, 14, 3) + "M8 5v14M16 5v14M3.500 9.700H8M3.500 14.300H8M16 9.700h4.500M16 14.300h4.500", ret(3.5, 5, 17, 14, 3)), "pad": ("M7.200 7.200h9.600a5 5 0 0 1 4.900 4l.6 3.200a2.800 2.800 0 0 1-4.900 2.300l-1.300-1.600H7.900l-1.300 1.600a2.800 2.800 0 0 1-4.900-2.300l.6-3.200a5 5 0 0 1 4.900-4zM7.500 9.800v3M6 11.300h3M15.300 10.300h.01M17.300 12.300h.01", ""),
    "img": (ret(3.5, 4.5, 17, 15, 3) + "M4 16l4-4c.7-.7 1.800-.7 2.500 0l3 3 1.200-1.200c.7-.7 1.800-.7 2.500 0l3 3" + cerchio(15.7, 9, 1.4), ret(3.5, 4.5, 17, 15, 3)), "music": ("M9 17.500V7.200c0-.7.500-1.300 1.200-1.500l7-1.500c.9-.2 1.800.5 1.800 1.500v9.800" + cerchio(6.5, 17.5, 2.5) + cerchio(16.5, 15.500, 2.5), cerchio(6.5, 17.5, 2.5) + cerchio(16.5, 15.5, 2.5)), "video": (ret(2.8, 6, 12.7, 12, 3) + "M15.500 10.800l4.200-2.600c.7-.4 1.500.1 1.500.8v6c0 .7-.8 1.200-1.500.8l-4.200-2.600", ret(2.8, 6, 12.7, 12, 3)),
    "left": ("M14.500 6l-6 6 6 6", ""), "right": ("M9.500 6l6 6-6 6", ""), "up": ("M5.500 15.500L12 6.500l6.500 9zM5.500 19.500h13", "M5.500 15.500L12 6.500l6.500 9z"), "list": ("M9 6.500h11M9 12h11M9 17.500h11M4.500 6.500h.01M4.500 12h.01M4.500 17.500h.01", ""), "fit": ("M4 9V6.500A2.500 2.500 0 0 1 6.500 4H9M20 9V6.500A2.500 2.500 0 0 0 17.500 4H15M4 15v2.500A2.500 2.500 0 0 0 6.500 20H9M20 15v2.500a2.500 2.500 0 0 1-2.500 2.500H15", ""),
    "app": (FINESTRA + "M3 9.200h18M6.300 6.900h.01M8.900 6.900h.01", FINESTRA), "eye": ("M2.500 12.600c-.2-.4-.2-.8 0-1.200C4.200 8 7.600 5.500 12 5.500s7.800 2.500 9.500 5.900c.2.400.2.800 0 1.200-1.700 3.400-5.100 5.900-9.500 5.900s-7.800-2.500-9.500-5.900z" + cerchio(12, 12, 2.9), "M2.500 12.600c-.2-.4-.2-.8 0-1.200C4.200 8 7.600 5.500 12 5.500s7.800 2.500 9.500 5.900c.2.400.2.800 0 1.200-1.700 3.400-5.100 5.900-9.500 5.900s-7.800-2.500-9.500-5.900z"),
    "user": (cerchio(12, 8, 4) + "M4.500 20.500a7.500 7.500 0 0 1 15 0", cerchio(12, 8, 4)), "clock": (cerchio(12, 12, 8.8) + "M12 7.200V12l3.200 2", cerchio(12, 12, 8.8)), "brush": ("M20 4L10.500 13.500M10.500 13.500c-3 0-4.200 2-4.200 4 0 1.200-1 2.300-2.300 2.300 4 1.200 8.700.2 8.700-4.200 0-1.200-1-2.100-2.200-2.100z", "M10.500 13.500c-3 0-4.200 2-4.200 4 0 1.200-1 2.300-2.300 2.300 4 1.200 8.700.2 8.700-4.200 0-1.200-1-2.100-2.200-2.100z"),
    "crop": ("M7 2.500V15a2 2 0 0 0 2 2h12.500M2.500 7H15a2 2 0 0 1 2 2v12.500", ""), "pen": ("M4 20c5-1 4-6 8-9s6 2 8-6", ""), "marker": ("M5 20h14M7.300 15.500l8.300-10.200a1.500 1.500 0 0 1 2.200-.1l1.300 1.300a1.500 1.500 0 0 1-.1 2.200L8.800 17H7.300z", "M7.300 15.500l8.300-10.200a1.500 1.500 0 0 1 2.200-.1l1.300 1.300a1.500 1.500 0 0 1-.1 2.200L8.800 17H7.300z"), "riquadro": (ret(4, 5, 16, 14, 2.5), ""), "freccia": ("M5 19L19 5M10 5h9v9", ""),
    "text": ("M5 7V5.500A1.500 1.500 0 0 1 6.500 4h11A1.500 1.500 0 0 1 19 5.500V7M12 4v16M9 20h6", ""), "blur": ("".join(ret(x, y, 4, 4, 1) for x, y in ((5, 5), (15, 5), (10, 10), (5, 15), (15, 15))), "".join(ret(x, y, 4, 4, 1) for x, y in ((5, 5), (15, 5), (10, 10), (5, 15), (15, 15)))), "undo": ("M8 5L3.500 9.500 8 14M3.500 9.500H14a5.500 5.500 0 0 1 0 11h-3", ""), "copy": (ret(8.5, 8.5, 12, 12.500, 2.6) + "M5.500 15.500A2 2 0 0 1 3.500 13.500V6A2.500 2.500 0 0 1 6 3.500h7.500a2 2 0 0 1 2 2", ret(8.5, 8.5, 12, 12.5, 2.6)),
    "note": ("M6.500 3.500h11a3 3 0 0 1 3 3V13l-7 7.500h-7a3 3 0 0 1-3-3v-11a3 3 0 0 1 3-3zM20.500 13h-4.200a2.800 2.800 0 0 0-2.800 2.800v4.700M8 8.500h8M8 12.500h4", "M6.500 3.500h11a3 3 0 0 1 3 3V13l-7 7.500h-7a3 3 0 0 1-3-3v-11a3 3 0 0 1 3-3z"), "stella": ("M12 3.800l2.400 5 5.500.7-4 3.800 1 5.400L12 16l-4.900 2.700 1-5.400-4-3.800 5.500-.7z", "M12 3.800l2.400 5 5.500.7-4 3.800 1 5.400L12 16l-4.900 2.700 1-5.400-4-3.800 5.500-.7z"), "lingua": (cerchio(12, 12, 8.8) + "M3.200 12h17.600M12 3.200c3.400 3.300 3.400 14.300 0 17.600M12 3.200c-3.400 3.300-3.400 14.300 0 17.600", cerchio(12, 12, 8.8)),
}
ALIAS = {"desk": "pc", "sound": "vol", "mute": "volOff", "rotate": "restart", "refresh": "restart", "down": "download", "save": "download"}      # nomi usati dalle app
SOLO_APP = {"box": "riquadro", "arrow": "freccia"}

# simboli dove la regola generale non basta: (forme piene, forme da togliere, tratti pieni, tratti tenui)
SOLO_LINEE = {"search", "marker", "eyeOff"}
BARRATI = {"wifiOff": "wifi", "micOff": "mic", "bell0": "bell"}      # il simbolo pieno con una barra sopra
SPECIALI = {
    "trash": ("M5.600 8.800l.7 10.300a2.400 2.400 0 0 0 2.400 2.200h6.600a2.400 2.400 0 0 0 2.400-2.200l.7-10.300z", ret(9.1, 11.6, 1.8, 6.6, .9) + ret(13.1, 11.6, 1.8, 6.6, .9), "M4.400 5.900h15.200", "M9.800 2.900h4.400"),
    "user": (cerchio(12, 7.6, 4.5), "", "", "", "M3.900 20.300a8.100 7.200 0 0 1 16.200 0c0 .7-.5 1.200-1.200 1.200H5.100c-.7 0-1.200-.5-1.200-1.200z"),
    "gear": (ruota(8, 7.3, 10), cerchio(12, 12, 3.1), "", ""),
    "clock": (cerchio(12, 12, 9.6), "", "", ""),
    "half": ("M12 2.400a9.600 9.600 0 0 0 0 19.200z", "", "", "M14.400 4a8.500 8.500 0 0 1 0 16"),
    "target": (cerchio(12, 12, 3.2), "", "", cerchio(12, 12, 8.6)),
    "wifi": ("", "", "M8.700 15.700A4.700 4.700 0 0 1 15.300 15.700M12 19.400h.01M5.500 12.200A9.300 9.300 0 0 1 18.500 12.200M2.500 8.600A13.600 13.600 0 0 1 21.500 8.600", ""),
}


def pieno(nome, linee, corpo):
    """→ (forma piena, forma tenue) dello stesso colore; None se il simbolo è fatto solo di linee"""
    r = _maschere(nome, linee, corpo); return r and tuple(forme.scrivi(m) if m else "" for m in r)


def _maschere(nome, linee, corpo):
    M, T = (lambda d: forme.maschera(forme.leggi(d))), (lambda d, w: forme.maschera(forme.leggi(d), w)); su, giu = forme.su, forme.giu
    if nome in BARRATI:
        a, b = _maschere(BARRATI[nome], *S[BARRATI[nome]]); taglio, barra = T("M3.800 3.200L21 20.400", 2.2), T("M3 4.400L19.600 21", 2.3); via = su(taglio, barra)
        return su(giu(a, via), barra), giu(b, via) if b else None
    if nome in ("plane", "pad"):
        parti = ["M" + x for x in linee.split("M")[1:]]; a = su(M(parti[0]), T(parti[0], .9)); return giu(a, T("".join(parti[1:]), 1.75)) if parti[1:] else a, None
    if nome in SPECIALI:
        p, via, forti, tenui, *tp = SPECIALI[nome]; a = M(p) if p else M("")
        if nome == "clock": a = giu(a, T("M12 6.800V12.200l3.600 2.200", 2))
        if via: a = giu(a, M(via))
        if forti: a = su(a, T(forti, 2.7))
        return a, M(tp[0]) if tp else T(tenui, 2.4) if tenui else None
    if not corpo or nome in SOLO_LINEE: return None
    det = linee[len(corpo):] if linee.startswith(corpo) else linee.replace(corpo, "")
    grande = su(M(corpo), T(corpo, .9))          # il corpo prende anche metà del vecchio contorno
    if not det: return grande, None
    # ogni pezzo o sta dentro (e si ritaglia dal corpo) o sta fuori (e diventa la parte tenue): conta dove passa di più
    dentro, fuori = "", ""; x = y = 0
    for pezzo in re.findall(r"M[^M]*", det):
        q = forme.leggi(pezzo); n = [q.pointAtPercent(i / 24) for i in range(25)]; c = grande.load(); g = forme.G / forme.K
        k = sum(c[min(forme.LATO - 1, max(0, int(v.x() * g + forme.G))), min(forme.LATO - 1, max(0, int(v.y() * g + forme.G)))] > 127 for v in n)
        if k > 12: dentro += pezzo
        else: fuori += pezzo
    a = giu(grande, T(dentro, 1.75)) if dentro else grande
    return a, giu(T(fuori, 2.3), su(grande, T(corpo, 3.3))) if fuori else None


def main():
    q = lambda t: re.sub(r"(\.\d*?)0+(?=\D|$)", r"\1", t).replace(". ", " ")
    q = lambda t: re.sub(r"(\d*\.\d*?[1-9])0+(?=\D|$)", r"\1", t)        # via gli zeri inutili
    p = os.path.join(R, "etc/skel/.config/quickshell/orbita/Icons.qml")
    o = "pragma Singleton\nimport QtQuick\nimport Quickshell\n\n// Simboli su griglia 24×24. Li scrive strumenti/simboli.py: si cambiano là.\nSingleton {\n"
    o += "".join(f'    readonly property string {n}: "{q(a)}"\n' for n, (a, _) in S.items())
    o += "    // la parte chiusa di ogni simbolo, che Glyph riempie con un velo dello stesso colore\n    readonly property var fondi: { const f = {};\n" + "".join(f'        f[{n}] = "{q(b)}";\n' for n, (_, b) in S.items() if b) + "        return f; }\n"
    P = {n: pieno(n, q(a), q(b)) for n, (a, b) in S.items()}
    o += "    // i simboli pieni: [corpo con i dettagli ritagliati, ciò che sta intorno in tono tenue]\n    readonly property var pieni: { const p = {};\n" + "".join(f'        p[{n}] = ["{v[0]}", "{v[1]}"];\n' for n, v in P.items() if v) + "        return p; }\n}\n"
    open(p, "w", encoding="utf-8").write(o)
    p = os.path.join(R, "usr/lib/orbita/app/ui/Ui.qml"); s = open(p, encoding="utf-8").read(); T = {**S, **{k: S[v] for k, v in {**ALIAS, **SOLO_APP}.items()}}
    riga = lambda k: ",\n".join(f'        {n}: "{q(v[k])}"' for n, v in T.items() if v[k])
    nuovo = "readonly property var i: ({      // li scrive strumenti/simboli.py\n" + riga(0) + "\n    })\n    readonly property var fondi: ({\n" + riga(1) + "\n    })\n    readonly property var pieni: ({\n" + ",\n".join(f'        {n}: ["{P[v][0]}", "{P[v][1]}"]' for n, v in {**{k: k for k in S}, **ALIAS, **SOLO_APP}.items() if P[v]) + "\n    })\n}\n"
    s = s[:s.index("readonly property var i: ({")] + nuovo; open(p, "w", encoding="utf-8").write(s)
    if len(sys.argv) > 1: anteprima(sys.argv[1], {n: (q(v[0]), P[n]) for n, v in S.items()})


def anteprima(dove, P):
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    from PySide6.QtGui import QGuiApplication, QImage, QPainter
    from PySide6.QtSvg import QSvgRenderer
    from PySide6.QtCore import QByteArray
    app = QGuiApplication([]); col = 14; L = 84; righe = -(-len(P) // col); o = f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {col * L} {righe * (L + 12)}"><rect width="{col * L}" height="{righe * (L + 12)}" fill="#F4F8FD"/>'
    for i, (n, (l, p)) in enumerate(P.items()):
        x, y = i % col * L + 12, i // col * (L + 12) + 8
        for k, dx, dy in ((2, 0, 0), (.75, 52, 30)):
            o += f'<g transform="translate({x + dx} {y + dy}) scale({k})" fill="#14286A" fill-rule="evenodd">' + (f'<path d="{p[0]}"/>' + (f'<path d="{p[1]}" opacity=".42"/>' if p[1] else "") if p else f'<path d="{l}" fill="none" stroke="#14286A" stroke-width="2.3" stroke-linecap="round" stroke-linejoin="round"/>') + "</g>"
        o += f'<text x="{x}" y="{y + 66}" font-size="10" fill="#667">{n}</text>'
    im = QImage(col * L * 2, righe * (L + 12) * 2, QImage.Format.Format_RGB32); g = QPainter(im); QSvgRenderer(QByteArray((o + "</svg>").encode())).render(g); g.end(); im.save(dove)


if __name__ == "__main__": main()
