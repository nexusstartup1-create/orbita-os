"""orbita-microfono con una scheda finta fatta come quella dell'iMac.   python3 prove/prova-microfono.py"""
import json, os, subprocess, sys, tempfile
Q = os.path.dirname(os.path.abspath(__file__)); X = Q + "/../config/includes.chroot/usr/local/bin/orbita-microfono"; male = 0
def prova(n, vuole, chiamate, vol=1.0, muto=False, ora=1, suono=0.0, interno=True, nome="mic", punta="mic", disp="no"):
    global male
    with tempfile.TemporaryDirectory() as d:
        R = [{"index": 0, "name": "analog-input-internal-mic", "direction": "Input", "available": disp, "profiles": [7, 1]}] * interno + [{"index": 1, "name": "analog-input-mic", "direction": "Input", "available": "yes", "profiles": [7, 1]}]
        J = [{"id": 9, "metadata": [{"key": "default.audio.source", "value": {"name": nome}}]}, {"id": 58, "info": {"props": {"media.class": "Audio/Source", "node.name": "mic", "device.id": 49, "object.serial": 580}, "params": {"Props": [{"mute": muto, "channelVolumes": [vol, vol]}]}}},
             {"id": 49, "info": {"props": {"media.class": "Audio/Device"}, "params": {"EnumRoute": R, "Route": [{"index": ora, "direction": "Input", "device": 0, "profile": 1}]}}}]
        json.dump(J, open(d + "/j", "w"))
        for c, t in (("pw-dump", f"cat {d}/j"), ("wpctl", f'echo "wpctl $*" >> {d}/c'), ("pw-cli", f'echo "pw-cli $*" >> {d}/c'),
                     ("pw-record", f"exec {sys.executable} -c 'import sys,struct,time\nwhile 1: sys.stdout.buffer.write(struct.pack(\"<f\",{suono})*8820); sys.stdout.flush(); time.sleep(.05)'")):
            open(f"{d}/{c}", "w").write("#!/bin/sh\n" + t + "\n"); os.chmod(f"{d}/{c}", 0o755)
        e = subprocess.run([sys.executable, "-I", X], env={**os.environ, "XDG_RUNTIME_DIR": d, "PATH": d + ":" + os.environ["PATH"]}).returncode
        c = open(d + "/c").read() if os.path.exists(d + "/c") else ""; ok = e == vuole and all(x in c for x in chiamate) and bool(c) == bool(chiamate); f = open(d + "/orbita-microfono").read() if os.path.exists(d + "/orbita-microfono") else ""; ok = ok and f == punta; c += " punta:" + f
        male += not ok; print("ok   " if ok else "MALE ", n, "" if ok else (e, c))
prova("presa bugiarda: silenzio perfetto, si passa all'interno", 0, ['"index": 0'])
prova("cuffie vere: c'è fruscio, non si tocca", 1, [], suono=2e-5, punta="")
prova("volume a zero", 0, ["wpctl set-volume 58 1.0"], vol=0.0, ora=0)
prova("volume a zero e presa bugiarda", 0, ["wpctl set-volume", '"index": 0'], vol=0.0)
prova("spento apposta: resta spento", 1, [], muto=True, punta="")
prova("già quello interno, ma il sistema ascolta gli altoparlanti: si chiama per nome", 0, [], ora=0, nome="alsa_output.x")
prova("già quello interno, e il sistema lo vede", 1, [], ora=0, disp="unknown", punta="")
prova("nessun microfono interno", 1, [], interno=False, punta="")
print("Risultato:", male, "male"); sys.exit(bool(male))
