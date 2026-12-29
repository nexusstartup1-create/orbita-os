"""Fotografa le pagine di Impostazioni e di Ritocca con comandi di sistema finti.   python prove/foto-app.py USCITA [scuro] [pagina…]   (serve PySide6)"""
import glob, importlib.util, json, os, sys, tempfile, time
OUT, *ARG = sys.argv[1:]; dark = "scuro" in ARG; only = [a for a in ARG if a != "scuro"]
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot"); A = R + "/usr/lib/orbita/app"
H = tempfile.mkdtemp(); B = H + "/bin"; os.makedirs(B); os.makedirs(H + "/.config/orbita"); os.makedirs(H + "/.config/quickshell"); os.makedirs(H + "/run")
os.symlink(os.path.abspath(R + "/etc/skel/.config/quickshell/orbita"), H + "/.config/quickshell/orbita")
open(H + "/.config/orbita/tema-app", "w").write("scuro" if dark else "chiaro"); open(H + "/.config/orbita/nome", "w").write("Prova\n")
F = {"nmcli": r'''case "$*" in *"radio wifi") echo enabled;; *UUID,TYPE,ACTIVE*) printf 'u1:802-11-wireless:yes:Casa\nu2:wireguard:no:Casa mia\n';; *ipv4*) printf 'yes\nauto\n\n\n1.1.1.1\n';; *"con show") printf 'Casa:u1:802-11-wireless\n';; *ssid*) echo Casa;; *"wifi list"*) printf '*:Casa:82:WPA2\n :Bar\\: ospiti:61:\n :Vicino di sopra:44:WPA2 WPA3\n :Ufficio:20:WPA2 802.1X\n';; *DEVICE*) printf 'wlan0:wifi:connected:Casa\n';; esac''',
     "ip": "echo '1.1.1.1 via 192.168.1.1 dev wlan0 src 192.168.1.74 uid 1000'",
     "bluetoothctl": r'''case "$*" in show) echo "Powered: yes";; "devices Paired") printf 'Device AA:BB:CC:DD:EE:01 Magic Keyboard\nDevice AA:BB:CC:DD:EE:02 Cuffie blu\n';; "devices Connected") echo 'Device AA:BB:CC:DD:EE:01 Magic Keyboard';; devices) echo 'Device AA:BB:CC:DD:EE:03 Cassa del bagno';; info*01) printf 'Icon: input-keyboard\nBattery Percentage: 0x40 (64)\n';; info*) echo 'Icon: audio-headset';; esac''',
     "pw-dump": "cat " + H + "/pw.json", "hyprctl": r'''case "$*" in *monitors*) cat ''' + H + r'''/mon.json;; *sensitivity*) echo '{"float":0.2}';; *kb_layout*) echo '{"str":"it"}';; *getoption*) echo '{"int":1}';; *devices*) echo '{"mice":[{"name":"apple-trackpad"}]}';; esac''',
     "brightnessctl": "echo 'b,backlight,60,60%,100'", "qs": '''echo '{"modo":"lavoro"}' ''', "lspci": "echo '01:00.0 VGA compatible controller: Advanced Micro Devices, Inc. [AMD/ATI] Baffin [Radeon Pro 555] (rev c0)'",
     "timedatectl": r'''case "$1" in show) printf 'Timezone=Europe/Rome\nNTP=yes\nCanNTP=yes\n';; *) printf 'Europe/Rome\nEurope/London\nAmerica/New_York\n';; esac'''}
F.update({"cupsd": "", "lp": "", "lpstat": r'''case "$1" in -r) echo "scheduler is running";; -e) printf 'HP_LaserJet_MFP\nEPSON_ET_2850\n';; -d) echo "system default destination: HP_LaserJet_MFP";; -p) echo "printer EPSON_ET_2850 disabled since oggi";; -o) echo "HP_LaserJet_MFP-12 io 184320 oggi";; esac''',
     "dpkg": "echo rotto", "wpctl": 'echo "Volume: 0.40 [MUTED]"', "ps": 'echo "900000 3.0 cometa"', "busctl": """echo '{"data":[{"/d":{"org.freedesktop.UDisks2.Drive":{"Model":{"data":"APPLE HDD ST1000"}},"org.freedesktop.UDisks2.Drive.Ata":{"SmartNumBadSectors":{"data":8},"SmartUpdated":{"data":1}}}}]}'"""})
F["scudo"] = """echo '{"voto": 71, "cose": [{"id":"firewall","stato":"ok","quanti":0,"cosa":""},{"id":"aggiornamenti","stato":"bad","quanti":3,"cosa":"openssl, libssl3, curl"},{"id":"automatici","stato":"ok","quanti":0,"cosa":""},{"id":"disco","stato":"warn","quanti":0,"cosa":""},{"id":"apparmor","stato":"ok","quanti":0,"cosa":""},{"id":"cartella","stato":"ok","quanti":0,"cosa":""},{"id":"docker","stato":"warn","quanti":0,"cosa":""},{"id":"porte","stato":"info","quanti":0,"cosa":"sshd, porta 47800"},{"id":"antivirus","stato":"warn","quanti":0,"cosa":""},{"id":"sentinella","stato":"ok","quanti":0,"cosa":""}]}'"""
for n, t in F.items(): open(f"{B}/{n}", "w").write("#!/bin/sh\n" + t + "\n"); os.chmod(f"{B}/{n}", 0o755)
N = lambda i, c, n, d, v: {"id": i, "type": "PipeWire:Interface:Node", "info": {"props": {"media.class": c, "node.name": n, "node.description": d}, "params": {"Props": [{"channelVolumes": [v, v], "mute": False}]}}}
if os.environ.get("PRONTA"): os.makedirs(H + "/.local/share/orbita/astro/voce"); open(H + "/.local/share/orbita/astro/voce/pronta", "w").close()
json.dump([{"type": "PipeWire:Interface:Metadata", "props": {"metadata.name": "default"}, "metadata": [{"key": "default.audio.sink", "value": {"name": "a"}}, {"key": "default.audio.source", "value": {"name": "m"}}]},
           N(40, "Audio/Sink", "a", "Casse integrate", .216), N(41, "Audio/Sink", "b", "HDMI", 1), N(42, "Audio/Source", "m", "Microfono integrato", .125), {"id": 60, "type": "PipeWire:Interface:Node", "info": {"props": {"media.class": "Stream/Output/Audio", "application.name": "Spotify", "node.name": "s"}, "params": {"Props": [{"channelVolumes": [.4, .4], "mute": False}]}}},
           {"id": 30, "type": "PipeWire:Interface:Device", "info": {"props": {"media.class": "Audio/Device", "device.description": "Audio integrato"}, "params": {"Profile": [{"index": 1}], "EnumProfile": [{"index": 0, "description": "Spento"}, {"index": 1, "description": "Casse e microfono"}, {"index": 2, "description": "HDMI"}]}}}], open(H + "/pw.json", "w"))
json.dump([{"name": "eDP-1", "make": "Apple Computer Inc", "model": "iMac", "width": 1920, "height": 1080, "refreshRate": 60.0, "scale": 1.0, "transform": 0, "availableModes": ["1920x1080@60.00Hz", "1920x1080@59.94Hz", "1600x900@60.00Hz", "1280x720@60.00Hz"]}], open(H + "/mon.json", "w"))
os.environ.update(HOME=H, PATH=B + ":" + os.environ["PATH"], QT_QPA_PLATFORM="offscreen", XDG_RUNTIME_DIR=H + "/run")
sp = importlib.util.spec_from_file_location("app", A + "/orbita-app.py"); m = importlib.util.module_from_spec(sp); sp.loader.exec_module(m)
from PySide6.QtCore import QUrl
from PySide6.QtGui import QFontDatabase
app = m.QGuiApplication([])
for f in glob.glob(R + "/usr/share/fonts/truetype/orbita-bundled/**/*.[to]tf", recursive=True): QFontDatabase.addApplicationFont(f)
sp = importlib.util.spec_from_file_location("sistema", A + "/sistema.py"); sis = importlib.util.module_from_spec(sp); sp.loader.exec_module(sis)
s = m.Sys([]); x = sis.Impostazioni(); e = m.QQmlApplicationEngine(); e.addImageProvider("tema", m.Icons()); e.rootContext().setContextProperty("Sys", s); e.rootContext().setContextProperty("Set", x)
e.load(QUrl.fromLocalFile(A + "/Impostazioni.qml")); w = e.rootObjects()[0]


def go(sec):
    t = time.time()
    while time.time() - t < sec: app.processEvents(); time.sleep(.01)


def apri_altro():
    from PySide6.QtCore import QObject
    def cerca(o):
        if o.property("altro") is not None and o.property("open") is not None: return o
        for c in o.childItems() if hasattr(o, "childItems") else []:
            if (r := cerca(c)) is not None: return r
    o = cerca(w.contentItem()); o.setProperty("altro", True); go(.4); w.setHeight(1500); go(.4)


os.makedirs(OUT, exist_ok=True)
for p in only or list(sis.PAGES): w.go(p); go(1.3); (p == "rete" and os.environ.get("ALTRO")) and apri_altro(); w.grabWindow().save(f"{OUT}/{p}{'-scuro' if dark else ''}.png")
os._exit(0)
