# La memoria di Astro
import os, stat, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/astro")); import ricordi as r
f = os.path.join(tempfile.mkdtemp(), "a/memoria.db"); m = r.Memoria(f); male = 0
def v(t, x):
    global male; print("  BENE " if x else "  MALE ", t); male += not x
ff = lambda: [x["testo"] for x in m.fatti()]
v("lo legge solo la persona", stat.S_IMODE(os.stat(f).st_mode) == 0o600)
for t, x in (("Ricordati che sono allergico alle noci", "sono allergico alle noci"), ("ricorda: il wifi della nonna è lento", "il wifi della nonna è lento"), ("Remember that my dog is called Rex", "my dog is called Rex"), ("ti ricordi chi ha vinto?", None), ("ricordami di comprare il latte fra 5 minuti", None)):
    k = r.RICORDA.match(t); v(t, (k and k["x"]) == x)
m.fatto("sono allergico alle noci"); m.fatto("Sono allergico alle noci."); v("niente doppioni", ff() == ["Sono allergico alle noci"])
for t in ("la password del wifi è pippo123", "il mio pin è 1234", "la carta è 4111 1111 1111 1111", "IT60X0542811101000000123456", "la chiave è gsk_abcdefghijklmnop"): v("non entra: " + t[:22], not m.fatto(t))
m.annota("domanda", "la mia password è pippo", "ok"); v("nemmeno nella storia", m.quante() == 0)
m.impara("Ciao, mi chiamo Ada e abito a Torino, domani parto"); v("impara da sola", set(ff()) >= {"Mi chiamo Ada", "Abito a Torino"} or print(ff()))
m.impara("mi sono trasferita: ora abito a Genova"); v("una casa sola, la nuova", "Abito a Genova" in ff() and "Abito a Torino" not in ff())
k = len(ff()); m.impara("come mi chiamo io?"); m.impara("mi chiamo quando arrivo"); v("una domanda non è un fatto", len(ff()) == k or print(ff()))
m.annota("domanda", "consigliami un ristorante a Genova", "Prova la trattoria Da Rina"); m.annota("compito", "sposta le foto in Mare", "3 file spostati")
for i in range(3000): m.annota("domanda", f"prova numero {i} sui pianeti", "ok")
m.d.execute("UPDATE storia SET quando=? WHERE id<=2", (int(time.time()) - 86400,)); m.d.execute("UPDATE storia SET quando=quando-9000 WHERE id>2")
t = time.monotonic(); c = m.contesto("com'era quel ristorante?", "it", 1200); v("ritrova fra tremila scambi, in un attimo", "Da Rina" in c and time.monotonic() - t < .2)
v("ieri", "Mare" in m.contesto("cosa ti ho chiesto ieri?", "it", 1200)); v("quello che c'entra davanti", m.contesto("posso mangiare le noci?", "it", 400).startswith("- Sono allergico"))
v("sta nello spazio", all(len(m.contesto("prova pianeti Genova", "it", s)) <= s for s in (200, 400, 1500)))
v("frasi strane", all(isinstance(m.contesto(x, "it", 400), str) for x in ('"', "a AND OR NOT", "*** (", "' OR 1=1 --", "", "NEAR(a b)")))
v("dimentica", m.dimentica("ristorante Genova") >= 1 and "Da Rina" not in m.contesto("ristorante", "it", 1200)); m2 = r.Memoria(f); v("resta dopo un riavvio", len(m2.fatti()) == len(ff()))
m.svuota(); v("dimentica tutto", not m.fatti() and not m.quante() and b"allergico" not in open(f, "rb").read())
for t in ("cosa sai di me?", "Cosa ti ricordi di me", "what do you know about me?"): v(t, bool(r.COSA_SAI.match(t)))
v("cosa sai dei buchi neri", not r.COSA_SAI.match("cosa sai dei buchi neri"))
print("tutto bene" if not male else f"{male} male"); sys.exit(male > 0)
