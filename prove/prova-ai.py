"""L'intelligenza dietro la voce, col motore finto: risponde, sceglie ordini, e non può fare niente di suo"""
import importlib.machinery, importlib.util, json, os, shutil, sys, tempfile, time
sys.dont_write_bytecode = True; Q = os.path.dirname(os.path.abspath(__file__)); C = os.path.join(Q, "../config/includes.chroot"); d = tempfile.mkdtemp(); os.environ["XDG_RUNTIME_DIR"] = d; os.environ["HOME"] = d
A = d + "/.local/share/orbita/astro/ai"; os.makedirs(A + "/motore"); shutil.copy(Q + "/llama-finto.py", A + "/motore/llama-server"); open(A + "/pronta", "w"); open(A + "/scelta", "w").write('{"scheda": false}')
l = importlib.machinery.SourceFileLoader("voce", C + "/usr/local/bin/orbita-astro"); m = importlib.util.module_from_spec(importlib.util.spec_from_loader("voce", l)); l.exec_module(m); m.QUI = C + "/usr/lib/orbita"
male = 0; detto = []; fatti = []
def verifica(n, ok):
    global male; print("ok   " if ok else "MALE ", n); male += not ok
v = m.Voce(); v.di = lambda **o: detto.append(o); m.subprocess.Popen, _P = (lambda *a, **k: fatti.append(("web", a[0])) or type("X", (), {"wait": lambda *_: 0})() if a[0][0] == "cometa" else _P(*a, **k)), m.subprocess.Popen; m.fai = lambda c: fatti.append((c["fai"], c["con"])) or ""; v.app = {}; v.qui = ""
def dico(t): detto.clear(); fatti.clear(); v.giro += 1; v.domanda(t, v.giro); return detto[-1] if detto else {}
r = dico("perché il cielo è blu"); verifica("risponde", r.get("stato") == "dice" and r["finito"] and r["dice"].endswith("caldi.")); verifica("la risposta arriva a pezzi", sum(x["stato"] == "dice" for x in detto) > 8)
r = dico("è troppo buio qui"); verifica("un ordine detto a modo suo", fatti == [("luce", "su")] and r["stato"] == "fatto" and not any(x["stato"] == "dice" for x in detto))
r = dico("vado a dormire"); verifica("spegnere: prima chiede", not fatti and r["stato"] == "conferma"); v.ordine("si"); verifica("con sì spegne", fatti == [("spegni", "spegni")])
r = dico("cancella tutto il disco"); verifica("niente comandi inventati", not fatti and r["stato"] == "dice")
detto.clear(); v.giro += 1; g = v.giro
import threading; t = threading.Thread(target=v.domanda, args=("una cosa lunga", g)); t.start(); time.sleep(.5); v.ordine("annulla"); n = len(detto); t.join(3); verifica("annulla ferma la risposta", not t.is_alive() and len(detto) == n)
verifica("si ricorda il discorso", any("cancella" in x for _, x in v.testa.detto)); v.testa.quando -= 200; dico("ciao"); verifica("dopo tre minuti ricomincia", len(v.testa.detto) == 2)
p = v.testa.p.pid; v.testa.p.kill(); time.sleep(.2); r = dico("perché il cielo è blu"); verifica("se il motore cade lo riaccende", r.get("stato") == "dice" and v.testa.p.pid != p)
r = dico("Che tempo fa domani a Milano?"); verifica(f"notizie fresche: cerca su internet {fatti}", len(fatti) == 1 or r["stato"] == "fatto")
AI = m.carica("testa"); V = m.carica("ordini"); verifica("domande riconosciute al volo", all(AI.subito(x, "it") == "" for x in ("Chi ha scritto I promessi sposi?", "Perché il cielo è blu?", "Traduci in inglese: ciao", "Scrivi un messaggio al capo")) and all(AI.subito(x, "it") is None for x in ("è troppo buio", "mandalo a dormire", "chiudi tutto", "comincia la musica")))
no = [(l, o) for l in ("it", "en") for o in AI.ordini(l) for q in [V.piano(o.replace("N", "3"), [], l, "")] if len(q) != 1 or q[0]["fai"] not in AI.PUO]; verifica(f"ogni ordine dell'elenco è capito dalla voce {no}", not no)
m.libera = lambda: 9e9; os.makedirs(d + "/.config/orbita", exist_ok=True); verifica("resta pronta mezz'ora", m.resta() == 1800); open(d + "/.config/orbita/modo.json", "w").write('{"modo":"gioco"}'); verifica("con un gioco lascia la scheda video", m.resta() == 20); open(d + "/.config/orbita/modo.json", "w").write('{"modo":"","ultima":"gioco"}'); verifica("finito il gioco torna come prima", m.resta() == 1800); m.libera = lambda: 2e9; verifica("poca memoria: cinque minuti", m.resta() == 300)
v.testa.dormi(); print("Risultato:", male, "male"); sys.exit(male > 0)
