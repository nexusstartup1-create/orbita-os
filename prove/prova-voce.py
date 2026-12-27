"""Che cosa capisce la voce: frase ⇒ passi.   python3 prove/prova-voce.py
   Davanti alla frase c'è l'app aperta: c calcolatrice, f file, i immagini, s Scrivi, g Fogli, p Presenta, w Cometa, t Terminale, n Note; en = in inglese"""
import os, sys
sys.dont_write_bytecode = True; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../config/includes.chroot/usr/lib/orbita/astro"))
import ordini as V
A=[(*n,f"/usr/share/applications/{d}.desktop") for *n,d in [("Scrivi","Write","orbita-scrivi"),("Fogli","Sheets","orbita-fogli"),("Presenta","Present","orbita-presenta"),("Cometa","browser","internet","cometa"),("File","i file","Files","orbita-file"),("Note","Notes","orbita-note"),("Calcolatrice","Calculator","orbita-calcolatrice"),("Immagini","Images","orbita-immagini"),("Impostazioni","orbita-impostazioni"),("Terminale","terminal","orbita-terminal"),("Visual Studio Code","code"),("Progetti","orbita-progetti"),("Spotify","spotify")]]
def b(t,qui="",l="it"): return " | ".join(":".join(str(x).replace("/usr/share/applications/","") for x in (c["fai"],c["con"],c.get("dati") or c.get("n") or "") if x!="") for c in V.piano(t,A,l,qui)) or "-"
K = {"c": V.CALC, "f": V.FILE, "i": V.IMM, "s": V.SCR, "g": V.FOG, "p": V.PRE, "w": V.COM, "t": "foot", "n": V.NOTE}; male = 0
FRASI = """> Apri la calcolatrice Fanni 120 diviso 4.  ⇒  app:orbita-calcolatrice.desktop | ordine:conto:120÷4
> Copia in colla.  ⇒  tasti:ctrl+c | tasti:ctrl+v
> Apri calcolatrice e fammi due per tre.  ⇒  app:orbita-calcolatrice.desktop | ordine:conto:2×3
> Apri la calcolatrice e fammi 2 per 3.  ⇒  app:orbita-calcolatrice.desktop | ordine:conto:2×3
> Apri calcolatrice fammi due per tre  ⇒  app:orbita-calcolatrice.desktop | ordine:conto:2×3
> Quanto fa duecentocinquanta diviso cinque?  ⇒  ordine:conto:250÷5
> Quanto fa il 20 per cento di 150?  ⇒  ordine:conto:20%×150
> Calcola la radice quadrata di 144.  ⇒  ordine:conto:√144
> Apri la calcolatrice, fammi 1.500 più 2,5 e poi chiudi la finestra.  ⇒  app:orbita-calcolatrice.desktop | ordine:conto:1500+2,5 | finestra:chiudi
> due più due  ⇒  ordine:conto:2+2
> Fammi cinque al quadrato più tre virgola quattordici  ⇒  ordine:conto:5²+3,14
> quanto fa tremiladuecento meno centottantuno  ⇒  ordine:conto:3200−181
> quanto fa due più tre tutto per quattro  ⇒  ordine:conto:(2+3)×4
> quanto fa meno cinque per tre  ⇒  ordine:conto:−5×3
c> più cinque  ⇒  ordine:conto:…+5
c> diviso per 2  ⇒  ordine:conto:…÷2
c> cancella tutto  ⇒  ordine:azzera
c> al quadrato  ⇒  ordine:conto:…²
> più cinque  ⇒  -
> Fammi uno screenshot  ⇒  foto:full
> Apri note e scrivi comprare il latte e il pane.  ⇒  app:orbita-note.desktop | ordine:nota:comprare il latte e il pane
> Scrivi una nota: chiamare Marco alle 15.30  ⇒  ordine:nota:chiamare Marco alle 15.30
> Segnati di pagare la bolletta e poi apri Cometa  ⇒  ordine:nota:pagare la bolletta | app:cometa.desktop
> Apri Scrivi e scrivi buongiorno a tutti  ⇒  app:orbita-scrivi.desktop | scrivi:buongiorno a tutti
> Apri Scrivi e scrivi buongiorno a tutti e poi salva  ⇒  app:orbita-scrivi.desktop | scrivi:buongiorno a tutti | tasti:ctrl+s
s> Metti in grassetto e scrivi Relazione annuale  ⇒  ordine:grassetto | scrivi:Relazione annuale
s> Inserisci una tabella 3 per 4  ⇒  ordine:tabella:4 3
s> tabella con 3 righe e 4 colonne  ⇒  ordine:tabella:4 3
s> esporta in pdf  ⇒  ordine:pdf
> apri fogli e scrivi 25 nella cella B3  ⇒  app:orbita-fogli.desktop | ordine:metti:B3\t25
g> scrivi totale in A1 e poi vai alla cella B7  ⇒  ordine:metti:A1\ttotale | ordine:cella:B7
g> fai la somma  ⇒  ordine:somma
> Apri presenta e aggiungi una diapositiva  ⇒  app:orbita-presenta.desktop | ordine:nuova
p> avvia la presentazione  ⇒  ordine:proietta
> Apri Cometa e cerca su internet ristoranti a Milano  ⇒  app:cometa.desktop | web:ristoranti a Milano
> Apri Cometa e vai su YouTube  ⇒  app:cometa.desktop | sito:https://youtube.com
> vai su wikipedia.org  ⇒  sito:https://wikipedia.org
> apri youtube  ⇒  sito:https://youtube.com
w> nuova scheda  ⇒  tasti:ctrl+t
w> torna indietro  ⇒  tasti:alt+Left
> Apri i file e crea una cartella vacanze  ⇒  app:orbita-file.desktop | ordine:cartella:vacanze
f> crea una cartella chiamata Foto 2026  ⇒  ordine:cartella:Foto 2026
f> apri vacanze  ⇒  ordine:apri:vacanze
f> ordina per data  ⇒  ordine:ordina:time
i> prossima foto e ruota  ⇒  ordine:avanti | ordine:ruota
i> ingrandisci  ⇒  ordine:piu
> ingrandisci la finestra  ⇒  finestra:su
> copia e incolla  ⇒  tasti:ctrl+c | tasti:ctrl+v
> annulla  ⇒  tasti:ctrl+z
> abbassa il volume e metti il tema scuro  ⇒  volume:giu | tema:scuro
> volume a 20 e luminosità a 50  ⇒  volume:#:20 | luce:#:50
> Apri Scrivi e Fogli  ⇒  app:orbita-scrivi.desktop | app:orbita-fogli.desktop
> Cerca film e musica  ⇒  cerca:film e musica
> cerca la fattura di novembre e poi apri scrivi  ⇒  cerca:fattura di novembre | app:orbita-scrivi.desktop
> spegni il computer  ⇒  spegni:spegni
> abbassa il volume e spegni il computer  ⇒  volume:giu | spegni:spegni
> Domani vado al mare con Marco e poi andiamo a cena.  ⇒  -
> Secondo me due per tre non basta mai  ⇒  -
> ho comprato tre mele e due pere  ⇒  -
> il treno parte alle 15.30, poi vediamo  ⇒  -
> Non so se apri tu o apro io la porta  ⇒  -
en> Open the calculator and do two times three  ⇒  app:orbita-calcolatrice.desktop | ordine:conto:2×3
en> What is 15 percent of 80?  ⇒  ordine:conto:15%×80
en> open notes and write buy some milk  ⇒  app:orbita-note.desktop | ordine:nota:buy some milk
en> what's one thousand two hundred and five divided by five  ⇒  ordine:conto:1205÷5
en> open calculator and calculate 3.5 plus 1,200  ⇒  app:orbita-calcolatrice.desktop | ordine:conto:3,5+1200
> Apri calcolatrice e Fanni 2x3.  ⇒  app:orbita-calcolatrice.desktop | ordine:conto:2×3
> Apri calcolatrice F2x3.  ⇒  app:orbita-calcolatrice.desktop | ordine:conto:2×3
> Apri la cartolatrice Pam 120 diviso 4  ⇒  app:orbita-calcolatrice.desktop | ordine:conto:120÷4
> Quanto fai il 20% di 150?  ⇒  ordine:conto:20%×150
> Quanto sa 2 più 3 tutto per 4.  ⇒  ordine:conto:(2+3)×4
> Copia incolla.  ⇒  tasti:ctrl+c | tasti:ctrl+v
i> Prossima foto è ruota.  ⇒  ordine:avanti | ordine:ruota
s> Inserisci nella tabella 3x4  ⇒  ordine:tabella:4 3
> timer di 10 minuti  ⇒  timer:#m:10
> volume al 30%  ⇒  volume:#:30
> apri note 5  ⇒  -
> vai alla scrivania 3  ⇒  scrivania:#:3
> Fanni 2x3  ⇒  -
> Ci vediamo alle 3 per 2 ore  ⇒  -
> Marco ha 2 figli più 3 nipoti  ⇒  -
c> Oggi ho mangiato 3 mele  ⇒  -
> Apri calcolatrice Fammi2x3.  ⇒  app:orbita-calcolatrice.desktop | ordine:conto:2×3
> Apri, scrivi e scrivi buongiorno a tutti.  ⇒  app:orbita-scrivi.desktop | scrivi:buongiorno a tutti
f> Apri Cometa e vai su YouTube.  ⇒  app:cometa.desktop | sito:https://youtube.com
f> apri vacanze e ordina per data  ⇒  ordine:apri:vacanze | ordine:ordina:time
> Lancia un comando casuale sul terminale  ⇒  comando:?
> Apri il terminale e lancia un comando casuale.  ⇒  app:orbita-terminal.desktop | comando:?
> Lancia un comando a caso sul terminale.  ⇒  comando:?
t> Lancia un comando casuale  ⇒  comando:?
t> LS  ⇒  comando:ls
t> lancia ls trattino la  ⇒  comando:ls -la
> Lancia il comando LS sul terminale  ⇒  comando:ls
> Lancia il comando df trattino h  ⇒  comando:df -h
> Apri il terminale e lancia ls  ⇒  app:orbita-terminal.desktop | comando:ls
> Apri il terminale e scrivi ls  ⇒  app:orbita-terminal.desktop | scrivi:ls
> Apri il terminale, lancia date e poi lancia uptime  ⇒  app:orbita-terminal.desktop | comando:date | comando:uptime
> Quanto spazio c'è sul disco nel terminale?  ⇒  comando:df -h
> Apri il terminale e fammi vedere la luna  ⇒  app:orbita-terminal.desktop | comando:luna
t> Mostra i file  ⇒  comando:ls
t> crea una cartella prove  ⇒  comando:mkdir -p prove
t> entra in Documenti  ⇒  comando:cd Documenti
t> crea una cartella prove e poi entra in prove  ⇒  comando:mkdir -p prove | comando:cd prove
t> lancia rm trattino rf documenti  ⇒  comando:rm -rf documenti
> Lancia il comando sudo reboot  ⇒  comando:sudo reboot
t> installa gimp  ⇒  comando:installa gimp
t> aggiorna il sistema  ⇒  comando:sudo apt update && sudo apt upgrade
t> torna indietro  ⇒  comando:cd ..
t> apri Cometa  ⇒  app:cometa.desktop
t> lancia Cometa  ⇒  app:cometa.desktop
> lancia Cometa  ⇒  app:cometa.desktop
> lancia Spotify  ⇒  app:spotify.desktop
t> spegni il computer  ⇒  spegni:spegni
> Mostra i file nel terminale  ⇒  comando:ls
> Fai una ricerca su Cometa di ricette veloci  ⇒  web:ricette veloci
> Fai una ricerca su Cometa  ⇒  app:cometa.desktop
> Fammi una ricerca su cometa su come fare la pizza.  ⇒  web:come fare la pizza
> Cerca su Cometa ricette di pasta al forno  ⇒  web:ricette di pasta al forno
> Cerca ricette di pasta al forno su Cometa  ⇒  web:ricette di pasta al forno
> Apri Cometa e cerca il meteo di Milano  ⇒  app:cometa.desktop | web:meteo di Milano
> Apri come ta e cerca voli per Londra  ⇒  app:cometa.desktop | web:voli per Londra
> Apri Cometa e fai una ricerca su i pianeti del sistema solare  ⇒  app:cometa.desktop | web:i pianeti del sistema solare
> Fai una ricerca sulla storia di Roma  ⇒  web:storia di Roma
> Cerca gatti buffi su YouTube  ⇒  sito:https://www.youtube.com/results?search_query=gatti%20buffi
> Cerca su Wikipedia Leonardo da Vinci  ⇒  sito:https://it.wikipedia.org/w/index.php?search=Leonardo%20da%20Vinci
t> lancia sudoriboot  ⇒  comando:sudo reboot
> Lancia il comando sudo ri boot  ⇒  comando:sudo reboot
w> Cerca scarpe da corsa  ⇒  web:scarpe da corsa
w> Apri il primo risultato  ⇒  ordine:risultato:1
w> Apri il secondo video  ⇒  ordine:risultato:2
w> Clicca su Accedi  ⇒  ordine:clicca:Accedi
w> Cerca nella pagina ingredienti  ⇒  ordine:trova:ingredienti
w> vai in fondo alla pagina  ⇒  tasti:End
w> metti in pausa il video  ⇒  ordine:video:pausa
> Apri Cometa, cerca ricette veloci e apri il primo risultato  ⇒  app:cometa.desktop | web:ricette veloci | ordine:risultato:1
> Apri Cometa e cerca ricette veloci e poi apri il primo risultato  ⇒  app:cometa.desktop | web:ricette veloci | ordine:risultato:1
> cerca la fattura di novembre  ⇒  cerca:fattura di novembre
> cerca su internet ristoranti a Milano  ⇒  web:ristoranti a Milano
en> run a random command in the terminal  ⇒  comando:?
en> open the terminal and run ls  ⇒  app:orbita-terminal.desktop | comando:ls
en> search for cheap flights on Cometa  ⇒  web:cheap flights
> esegui i compiti  ⇒  -
> lancia la palla  ⇒  -
> Ho fatto una ricerca su Napoleone  ⇒  -
f> crea una cartella vacanze  ⇒  ordine:cartella:vacanze
n> scrivi una nota lancia il comando ls  ⇒  ordine:nota:lancia il comando ls
t> Domani vado al mare  ⇒  -
t> che bella giornata  ⇒  -
> Il terminale dell'aeroporto è lontano  ⇒  -
> Ci vediamo al terminale tre  ⇒  -"""
NIENTE = """Ci vediamo domani mattina davanti alla stazione
Ho comprato il pane, il latte e due bottiglie d'acqua
Secondo me dovremmo andare al mare questo fine settimana
Mia sorella ha aperto un negozio di fiori e poi lo ha chiuso
Non mi ricordo dove ho messo le chiavi della macchina
Ieri sera abbiamo cenato alle otto e mezzo
La riunione è stata spostata a giovedì alle quindici
Per favore di' a Marco di richiamarmi
Il film di ieri era lunghissimo ma mi è piaciuto
Quanto costa un biglietto per Roma?
Hai visto la partita? Due a uno per noi
Ha tre figli e due cani
Il gatto dorme sul divano e il cane in giardino
Prendi l'autobus numero 15 e scendi alla quarta fermata
Oggi piove e fa freddo
Mi passi il sale per favore
La finestra della cucina non si chiude bene
Le foto delle vacanze sono bellissime
Devo finire la presentazione entro venerdì
Il volume di questo libro è troppo pesante
La nuova scheda grafica costa 300 euro
Questa cartella è piena di fogli
Siamo in dodici più i bambini
Aspetta un attimo che arrivo
Sì, va bene, allora ci sentiamo dopo
Che bella giornata
Ma tu cosa ne pensi?
Il computer nuovo arriva martedì
Dopo pranzo vado a dormire un'ora
Non so se copiare o tagliare questa parte"""
for r in FRASI.splitlines():
    f, att = r.split("  ⇒  "); q, t = f.split("> ", 1); v = b(t, K.get(q, ""), "en" if q == "en" else "it")
    if v != att: male += 1; print("MALE ", f, "⇒", v, "  doveva essere", att)
for t in NIENTE.splitlines():                       # chiacchiere: non devono far partire niente, qualunque app ci sia davanti
    for q in ("", *K.values()):
        if b(t, q) != "-": male += 1; print("MALE ", q, t, "⇒", b(t, q))
for q, t, si in (("t", "lancia rm trattino rf documenti", 1), ("", "lancia il comando sudo reboot", 1), ("t", "installa gimp", 1), ("t", "lancia ls", 0), ("", "lancia un comando a caso sul terminale", 0)):      # quello che cambia qualcosa chiede prima
    if any(c.get("conferma") for c in V.piano(t, A, "it", K.get(q, ""))) != bool(si): male += 1; print("MALE  conferma:", t)
print("Risultato:", male, "male"); sys.exit(bool(male))
