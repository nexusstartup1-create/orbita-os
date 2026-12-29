# Astro ritrova il ricordo giusto? Frasi scritte senza guardare il codice: 19 su 21 al primo colpo (la 0.9.57: 6).   python3 -B prove/prova-senso.py config/includes.chroot/usr/lib/orbita/astro
import sys,tempfile,os,time
sys.path.insert(0,sys.argv[1]); import ricordi as r
def giro(B,Q,li):
    m=r.Memoria(os.path.join(tempfile.mkdtemp(),"a/m.db")); [m.fatto(b) for b in B]; ok=0
    for q,a in Q:
        c=m.contesto(q,li,400).split("\n")[0]; x=a in c; ok+=x
        if not x: print("   NO",q,"→",c[:60])
    print(li,ok,"su",len(Q)); return m
giro(["Vivo a Bari","La mia gatta si chiama Luna","Mio marito è Paolo","Lavoro come infermiera","Porto le scarpe numero 38","Mio fratello Andrea abita a Berlino","Sono vegetariana","Il mio libro preferito è Il nome della rosa","La bolletta della luce arriva ogni due mesi","Il mio capo si chiama Marta","Suono la chitarra dal 2010","Il corso di inglese è il giovedì","La caldaia è una Vaillant","Mia madre compie gli anni il 4 maggio","Prendo la pastiglia per la pressione alle 8"],
 [("in che città abito?","Bari"),("cosa do da mangiare al gatto?","Luna"),("chiama il mio sposo","Paolo"),("che mestiere faccio?","infermiera"),("che taglia di scarpe ho?","38"),("dove sta mio fratelo?","Andrea"),("cosa cucino stasera, qualcosa di vegetariano","vegetariana"),("consigliami un romanzo","libro"),("quando arrivano le bollette?","bolletta"),("scrivi al mio responsabile","Marta"),("che strumento suono?","chitarra"),("quando ho lezione di inglese?","giovedì"),("la caldaia perde","Vaillant"),("quando è il compleanno di mamma?","4 maggio"),("a che ora la medicina?","pastiglia")],"it")
m=giro(["I live in Boston","My dog is called Max","I work as a nurse","I am allergic to peanuts","My favorite color is green","My sister Kate lives in Rome"],
 [("where is my house?","Boston"),("what do my dogs eat?","Max"),("what is my job?","nurse"),("can I eat this peanut cake?","peanuts"),("which colour do I like?","green"),("call my sister","Kate")],"en")
v=r.Memoria(os.path.join(tempfile.mkdtemp(),"a/m.db")); S=r.S
F=["Abito a Torino","Il mio cane si chiama Rex","Faccio il commercialista","Sono allergico alle noci"]
for q in ("quanto fa 12 per 7?","chi ha scritto la Divina Commedia?","spiegami i buchi neri","che tempo fa domani?","traduci buongiorno in tedesco","apri il terminale"):
    x=[f for f in F if S.voto(S.radici(q),S.radici(f))>.4]
    if x: print("   PESCA A SPROPOSITO",q,x)
for t,n in (("Mia figlia si chiama Anna","Mia figlia si chiama Giulia"),("Faccio il medico","Faccio la spesa il sabato"),("Mia moglie si chiama Elena","Mia moglie si chiama Sara"),("Il mio colore preferito è il blu","Il mio colore preferito è il verde"),("Mia madre è a Napoli","Mia madre compie gli anni il 4 maggio")):
    a=r.Memoria(os.path.join(tempfile.mkdtemp(),"a/m.db")); a.fatto(t); a.fatto(n); print(len(a.fatti()),t,"+",n)
a=time.struct_time((2026,12,28,12,0,0,0,362,-1)); T=time.mktime(a)
for q in ("cosa ti ho chiesto lunedì scorso?","cosa abbiamo fatto la settimana scorsa","cosa ti ho chiesto il 12 marzo","che ho fatto a novembre","riunione lunedì alle 10","3 giorni fa","mese scorso","l'altro ieri"):
    g=r.giorni(q,T); print(q,"→",g and [time.strftime("%d/%m/%y",time.localtime(x)) for x in g])
