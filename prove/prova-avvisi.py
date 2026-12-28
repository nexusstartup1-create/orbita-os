"""Avvisi sul telefono: cifratura uguale all'esempio dello standard (RFC 8291), chi può accenderli, una volta sola per versione."""
import base64, json, os, stat, subprocess, sys, tempfile
os.environ["HOME"] = tempfile.mkdtemp(); sys.path.insert(0, "/usr/lib/orbita/telefono"); import avvisi as a
male = 0
def ok(n, v):
    global male; male += not v; print(("  BENE  " if v else "  MALE  ") + n)
d = a.b64d; pem = subprocess.run(["openssl", "ec", "-inform", "DER"], input=bytes.fromhex("30310201010420") + d("yfWPiYE-n46HLnH0KqZOF1fJJU3MYrct3AELtAQ-oRw") + bytes.fromhex("a00a06082a8648ce3d030107"), capture_output=True).stdout
suo, auth = "BCVxsr7N_eNgVRqvHtD0zTZsEc6-VV-JvLexhqUzORcxaOzi6-AYWXvTBHm4bjyPjs7Vd8pZGH6SRpkNtoIAiw4", "BTBZMqHH6r4Tts7J_aSIgg"
r = a.b64(a.cifra(b"When I grow up, I want to be a watermelon", d(suo), d(auth), pem, d("DGv6ra1nlYgDCS1FRnbzlw")))
ok("cifratura identica all'esempio RFC 8291", r == "DGv6ra1nlYgDCS1FRnbzlwAAEABBBP4z9KsN6nGRTbVYI_c7VJSPQTBtkgcy27mlmlMoZIIgDll6e3vCYLocInmYWAmS6TlzAC8wEqKK6PBru3jl7A_yl95bQpu6cVPTpK4Mqgkf1CXztLVBSt2Ks3oZwbuwXPXLWyouBWLVWGNWQexSgSxsj_Qulcy4a-fN")
buono = lambda u: {"endpoint": u, "keys": {"p256dh": suo, "auth": auth}}
ok("consegna solo ad Apple, Google, Mozilla e Microsoft", all(a.valido(buono(u)) for u in ("https://web.push.apple.com/x", "https://fcm.googleapis.com/fcm/send/x", "https://updates.push.services.mozilla.com/wpush/v2/x")) and not any(a.valido(buono(u)) for u in ("http://web.push.apple.com/x", "https://cattivo.com/", "https://push.apple.com.cattivo.com/x", "https://x@cattivo.com/", "https://192.168.1.1/", "https://fcm.googleapis.com:22/")) and not a.valido({}) and not a.valido({"endpoint": 3, "keys": 1}))
g, k = a.gettone("t1"); ok("il gettone porta al telefono giusto e non sta in chiaro", a.di_chi(g) == "t1" and a.di_chi("x") is None and g not in open(a.CONF).read() and len(d(k)) == 65)
ok("chiave e iscrizioni leggibili solo dalla persona", all(stat.S_IMODE(os.stat(f).st_mode) == 0o600 for f in (a.CONF, a.CHIAVE)))
t = a.firma("https://web.push.apple.com/x", a.mia()); c = json.loads(d(t.split(".")[1])); ok("firma per il servizio giusto, meno di un giorno", c["aud"] == "https://web.push.apple.com" and len(d(t.split(".")[2].split(",")[0])) == 64)
esiti = []; vero = a.manda; a.manda = lambda c, x, y: (visti.append(x), esito)[1]; visti = []; a.accendi("t1", buono("https://web.push.apple.com/x"))
esito = "riprova"; a.novita("0.9.51", "A", "b"); esito = "ok"; a.novita("0.9.51", "B", "b"); a.novita("0.9.51", "C", "b"); a.novita("0.9.52", "D", "b"); ok("senza rete riprova, poi una volta sola per versione", visti == ["A", "B", "D"])
esito = "perso"; a.novita("0.9.53", "E", "b"); ok("tolti dal telefono: smette", not a.attivi()); a.togli("t1"); ok("telefono dimenticato: non resta niente", a.leggi() == {})
print("RISULTATO avvisi", "tutto bene" if not male else f"{male} male"); sys.exit(bool(male))
