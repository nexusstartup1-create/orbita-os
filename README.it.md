<div align="center">

<img src="docs/img/apertura.webp" alt="Orbita OS: una stella che ribolle in ASCII mentre un pianeta le passa davanti" width="100%">

<br>

**Un desktop Linux che sembra un posto.**<br>
Sotto c'è Debian, le finestre sono di Hyprland, e sopra una shell disegnata da zero.

[**Sito**](https://orbita-os-lac.vercel.app/) &nbsp;·&nbsp; [**Scarica**](../../releases/latest) &nbsp;·&nbsp; [Guida all'installazione](docs/INSTALL.it.md) &nbsp;·&nbsp; [Contribuisci](CONTRIBUTING.md) &nbsp;·&nbsp; [English](README.md)

</div>

<br>

**[▶ Guarda il film](site/media/orbita-os.mp4)**: tutto il sistema in cento secondi, con l'audio.

Quella stella la disegna davvero il terminale. È il comando `pianeta`: una stella, un pianeta e la sua ombra, calcolati in 3D una volta sola e trasformati in caratteri a ogni fotogramma.

<img src="docs/img/scene.webp" alt="Le quattro scene del comando pianeta" width="100%">

Apri il terminale e ti saluta. Scrivi `pianeta` per vederla a tutto schermo, poi viaggia con le frecce e avvicinati con `+` e `-`.

## La scrivania

<img src="docs/img/desktop.webp" alt="La scrivania di Orbita con il terminale aperto" width="100%">

Barra, launcher, widget, notifiche, schermata di blocco e prima configurazione sono un pezzo solo, in QML. Niente è un tema messo sopra a qualcos'altro.

<table>
<tr>
<td width="50%"><img src="docs/img/lock.webp" alt="Schermata di blocco"><br><b>Blocco schermo.</b> Un piccolo mondo continua a girare mentre non ci sei.</td>
<td width="50%"><img src="docs/img/hello.webp" alt="Prima configurazione"><br><b>Primo avvio.</b> Lingua, tastiera, Wi-Fi, il tuo nome. Poi è tuo.</td>
</tr>
<tr>
<td><img src="docs/img/quick.webp" alt="Impostazioni rapide"><br><b>Impostazioni rapide.</b> Wi-Fi, Bluetooth, firewall, VPN, luce e suoni.</td>
<td><img src="docs/img/modes.webp" alt="Modalità"><br><b>Modalità.</b> Silenzio, lavoro, riposo, cinema, gioco. Ognuna cambia tutta la scrivania.</td>
</tr>
</table>

## Ti presento Astro

Tieni premuto Super+D e parla. Astro apre le app, ci lavora dentro, risponde alle domande e si prende lavori interi:

- **«Crea una presentazione su Napoleone.»** Si documenta, sceglie le foto su Wikimedia Commons con la loro didascalia, aggiunge grafici veri e date importanti quando ci sono, impagina ogni diapositiva in uno di quattro stili, la anima, scrive le note per chi parla e apre tutto, modificabile, con tutte le fonti e gli autori delle foto nell'ultima pagina.
- **«Scrivi una relazione sulla fotosintesi per la scuola.»** Un documento impaginato come una rivista, con copertina, indice, note a piè di pagina e fonti. Prepara anche le lettere.
- **«Fammi un foglio Excel con la popolazione delle regioni italiane.»** Trova la tabella, scrive le formule e prepara un quadro con i numeri chiave e il grafico. Anche spese di casa, preventivi, ore di lavoro e mutui.
- **«Fai un prompt su Claude per creare il sito della pizzeria Brandi a Napoli.»** Cerca sul web, legge il sito della pizzeria, raccoglie indirizzo, telefono e storia con le fonti, elenca quello che manca e ti lascia il prompt in Claude, da spedire.

<img src="docs/img/astro.webp" alt="La stessa presentazione su Napoleone nei quattro stili di Astro: Orbita, rivista, manifesto e notte" width="100%">

Per una presentazione così basta una frase. Se vuoi scegliere tu lo stile, aggiungi «in stile manifesto». Il riconoscimento della voce e l'intelligenza girano sul tuo computer: niente account, niente abbonamento, niente voce nel cloud. Escono solo le parole da cercare. Ogni riga viene confrontata con la pagina da cui arriva, e i numeri o i nomi che lì non ci sono si buttano. È un modello piccolo: rileggi prima di presentare.

Astro è un notch: spunta dal bordo in alto quando lo chiami, si apre mentre ti ascolta e si allarga per rispondere. In fondo il nero si scioglie in vetro liquido, che ondeggia con la tua voce. Lo disegna un piccolo plugin di Hyprland, e il vetro piega quello che c'è davvero dietro, finestre comprese.

## Gli aggiornamenti decollano

<img src="docs/img/updates.webp" alt="La finestra degli aggiornamenti: un razzo passa accanto a un pianeta con gli anelli" width="100%">

Ogni passo dell'installazione è una tappa della rotta. Dietro al razzo:

- ogni versione è **firmata**, e Orbita rifiuta quello che non torna con firma e impronta;
- la versione che hai viene **messa da parte prima**;
- se la scrivania nuova non parte, quella vecchia **torna da sola**.

## Cosa c'è dentro

| | |
|---|---|
| **Cometa** | Un browser basato su Chromium che apre ogni pagina come una carta, blocca i tracker e ha una finestra a parte sulla rete Tor |
| **Astro** | Tieni premuto Super+D e di' cosa fare, anche dentro le app e più cose insieme («apri la calcolatrice e fammi due per tre», «lancia un comando a caso sul terminale», «cerca su Cometa ricette veloci»), o Super+Maiusc+D per dettare in qualsiasi app. In italiano e in inglese. Il riconoscimento gira sul computer e si scarica una volta sola, 510 MB |
| **Sicurezza** | Una pagina in Impostazioni dice in parole semplici che cosa non va e lo sistema con un clic. Astro esegue i comandi in una stanza chiusa, senza rete e senza vedere password e chiavi. |
| **Sfondi in vetro liquido** | Orizzonti, Incontro e Lama di luce: due mondi che si sfiorano, in 4K, di giorno e di notte. |
| **Astro, il segretario** | Gli dici che lavoro fai e si adatta. Segna appuntamenti e promemoria, cerca e legge i tuoi file, prepara tabelle e documenti. Per i compiti lunghi fa un piano e ricontrolla il risultato: riescono meglio con un cervello online, che accendi tu. Prima di pagare, inviare, cancellare o lanciare un comando delicato chiede sempre |
| **Ufficio** | Scrivi, Fogli e Presenta: documenti, conti e presentazioni con l'interfaccia di Orbita e il motore di LibreOffice. Pagine già composte, quattro stili completi, animazioni, foto dentro le forme, quadri d'insieme in un clic. Aprono e salvano file di Word, Excel e PowerPoint, e si salvano da soli |
| **Mente** | Pagine, liste, tabelle e bacheche collegate fra loro, in file `.md` leggibili. E un cervello da esplorare: ogni pagina è una stella attorno a un anello di luce calcolato con la fisica vera dei buchi neri |
| **Punti di ripristino** | Tutto il sistema com'era: programmi, kernel e impostazioni. Tre secondi per crearne uno, nessuno spazio raddoppiato, e si torna indietro anche se la scrivania non parte più |
| **Accessibilità** | Contrasto alto, lente, meno movimento, lettore di schermo (Orca) e app che si usano solo con la tastiera |
| **App di Orbita** | File, Note, Immagini, Calcolatrice, Impostazioni, Progetti, schermate da ritoccare, cronologia degli appunti, backup |
| **App per tutti** | Flathub nella barra, oppure `installa gimp` nel terminale. I programmi Windows si aprono con Wine |
| **Per chi programma** | Docker che parte solo quando serve, git, ripgrep, fzf, zoxide, lazygit, direnv. VS Code è a un clic |
| **Lingue** | 7 complete, altre 44 con quello che si vede ogni giorno, tastiere e date per quasi 300 |

### Comandi da provare

Nel terminale premi `Ctrl+O` e li cerchi tutti.

| Comando | Cosa fa |
|---|---|
| `pianeta` | La stella. Vai a vederla |
| `luna` | La luna di stanotte, in caratteri |
| `cruscotto` | Processore, memoria, disco e rete dal vivo |
| `spazio` | Cosa riempie il disco |
| `scudo` | Quanto è sicuro il computer, con un voto e cosa sistemare |
| `controlla file.pdf` | Guarda un file o un link *prima* che tu lo apra |
| `gabbia ./programma` | Prova un programma senza rete e senza i tuoi file |
| `password` | È forte? È già stata rubata? O te ne crea una |
| `pulisci foto.jpg` | Toglie posizione, autore e date |

> Gli strumenti di sicurezza spiegano e proteggono. Usa quelli che analizzano solo su sistemi tuoi o per cui hai un'autorizzazione scritta.

## Provalo

Servono un PC a 64 bit o un Mac Intel, 4 GB di memoria e una scheda grafica con OpenGL. I Mac con chip **M1 o M2** hanno [un installatore loro](docs/INSTALL.it.md#su-un-mac-con-chip-m1-o-m2), ancora sperimentale.

1. Prendi l'immagine dall'[ultima versione](../../releases/latest) e [rimettila insieme](docs/INSTALL.it.md#1-prendi-limmagine).
2. Scrivila su una chiavetta, oppure [aprila in una macchina virtuale](docs/INSTALL.it.md#in-una-macchina-virtuale).
3. Avvia da lì. Orbita gira dalla chiavetta e **non tocca niente sul disco** finché non scegli *Installa Orbita*.

| Tasti | |
|---|---|
| `Super` (⌘ sui Mac, ⊞ sulle altre tastiere) | Launcher: app, file, conti, comandi |
| `Super` `Invio` | Terminale |
| `Super` `Tab` | Tutti gli spazi di lavoro |
| `Super` `N` | Impostazioni rapide |
| `Super` `←` `→` | Finestra su un lato |
| `Super` `C` / `Super` `V` | Copia e incolla, anche nel terminale |
| `Super` `Maiusc` `V` | Cronologia degli appunti |
| `Super` `L` | Blocca |

## Costruiscilo da te

```bash
git clone https://github.com/nexusstartup1-create/orbita-os.git
cd orbita-os
./build-docker.sh amd64     # oppure arm64, per le macchine virtuali sui Mac con chip Apple
mac/costruisci.sh           # dopo arm64: il pacchetto per i Mac M1 e M2
```

Serve Docker. Scarica circa 2 GB di pacchetti e lascia una `.iso` nella cartella. Com'è fatta la repo è spiegato nel [README in inglese](README.md#build-it-yourself).

## A che punto è

Orbita è giovane. Viene usato ogni giorno su un iMac Intel e provato in macchine virtuali; il resto è territorio nuovo, e le [segnalazioni](../../issues) servono. Provalo dalla chiavetta prima di installarlo, e tieni un backup.

## Licenza

Orbita è software libero, con licenza [GPL-3.0](LICENSE). Caratteri, fotografie e driver fatti da altri tengono la loro: vedi [THIRD_PARTY.md](THIRD_PARTY.md). Orbita non è affiliato a Debian né a Hyprland.
