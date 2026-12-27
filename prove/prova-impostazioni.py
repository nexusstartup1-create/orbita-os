"""Prova il motore di Impostazioni: indirizzi, abbinamento Bluetooth con i codici, audio, VPN.   python -B prove/prova-impostazioni.py"""
import importlib.util, os, sys, tempfile, time
A = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/app"); H = tempfile.mkdtemp(); os.makedirs(H + "/bin"); os.environ.update(HOME=H, PATH=H + "/bin:" + os.environ["PATH"], XDG_RUNTIME_DIR=H)
sp = importlib.util.spec_from_file_location("sistema", A + "/sistema.py"); s = importlib.util.module_from_spec(sp); sp.loader.exec_module(s); male = 0
def ok(n, c):
    global male
    if not c: male += 1; print("MALE", n)
def finto(n, t): open(f"{H}/bin/{n}", "w").write(t); os.chmod(f"{H}/bin/{n}", 0o755)
i = s.indirizzi
ok("a mano", i(False, "192.168.1.20", "192.168.1.1", "1.1.1.1, 9.9.9.9")[0][:6] == ["ipv4.addresses", "192.168.1.20/24", "ipv4.gateway", "192.168.1.1", "ipv4.dns", "1.1.1.1 9.9.9.9"])
ok("sbagliati", all(i(*x)[1] for x in ((False, "192.168.1.300", "", ""), (False, "", "", ""), (False, "10.0.0.2", "192.168.1.1", ""), (True, "", "", "pippo"), (False, "-x", "", ""))))
ok("automatico", i(True, "", "", "")[0][1] == "auto" and i(True, "", "", "1.1.1.1")[0][-1] == "yes")
# bluetoothctl finto, con i colori e le domande di quello vero
BT = r'''#!/usr/bin/env python3
import sys, os
def d(t): sys.stdout.write(t); sys.stdout.flush()
d("\x1b[0;94m[bluetoothctl]> \x1b[0mAgent registered\n\x1b[0;94m[bluetoothctl]> \x1b[0m"); sys.stdin.readline(); d("Attempting to pair\n"); k = os.environ["CASO"]
if k == "uguale":
    d("[\x1b[0;91magent\x1b[0m] Confirm passkey \x1b[1;90m012345\x1b[0m (yes/no): "); d("Pairing successful\n" if sys.stdin.readline().strip() == "yes" else "Failed to pair: org.bluez.Error.AuthenticationFailed\n")
elif k == "scrivi": d("[agent] Enter PIN code: "); d("Pairing successful\n" if sys.stdin.readline().strip() == "0042" else "Failed to pair\n")
elif k == "mostra": d("[agent] Passkey: \x1b[1;90m778899\x1b[0m\n"); __import__("time").sleep(.7); d("Pairing successful\n")
elif k == "semplice": d("Pairing successful\n")
else: d("Failed to pair: org.bluez.Error.ConnectionAttemptFailed\n")
sys.stdin.readline()
'''
finto("bluetoothctl", BT)
def prova(caso, r):
    v = []; os.environ["CASO"] = caso; s.ENV["CASO"] = caso; s.ENV["PATH"] = os.environ["PATH"]; t = time.time(); e = s.abbina("AA:BB:CC:DD:EE:03", lambda *a: v.append(a), lambda: r, t=12); return e, v, time.time() - t
for caso, r, atteso, dice in (("uguale", "si", True, [("uguale", "012345")]), ("uguale", "", False, [("uguale", "012345")]), ("scrivi", "0042", True, [("scrivi", "")]), ("mostra", "", True, [("mostra", "778899")]), ("semplice", "", True, []), ("rotto", "", False, [])):
    e, v, t = prova(caso, r); ok(f"abbina {caso} {r}: {e} {v} {t:.1f}s", e == atteso and v == dice and t < 6)
# rete: quello che si chiede a nmcli, e il ritorno indietro
finto("nmcli", '#!/bin/sh\necho "$*" >> $HOME/n\ncase "$*" in *ipv4.method,*) printf "yes\\nmanual\\n10.0.0.5/24\\n10.0.0.1\\n1.1.1.1\\n";; "con up"*) [ ! -e $HOME/rotta ];; *import*) echo "Connection x (12345678-1234-1234-1234-123456789abc) successfully added.";; esac\n'); s.ENV["HOME"] = H
ok("salva", s.a_rete("indirizzo", "u1", True, "", "", "").startswith("ok:")); open(H + "/rotta", "w").close(); r = s.a_rete("indirizzo", "u1", True, "", "", ""); n = open(H + "/n").read(); ok("torna indietro", "com'era prima" in r and "con mod u1 ipv4.addresses 10.0.0.5/24" in n)
ok("dettagli", s.dettagli("u1", "x") == {"uuid": "u1", "name": "x", "auto": False, "ip": "10.0.0.5/24", "gw": "10.0.0.1", "dns": "1.1.1.1"}); ok("vpn", s.a_rete("vpn-file", "/x/casa.conf").startswith("ok:") and "type wireguard" in open(H + "/n").read())
print("RISULTATO impostazioni", "tutto bene" if not male else f"{male} da sistemare"); sys.exit(bool(male))
