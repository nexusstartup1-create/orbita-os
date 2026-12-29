# Il disegno di Orbita, in una pagina

Le misure stanno in un punto solo per raccolta, con **gli stessi nomi e valori**: `Ui.qml` (app), `Theme.qml` (scrivania), `P.qml` (Cometa).
`python3 -B prove/misura-design.py . elenco` controlla che siano uguali e dice cosa è scritto a mano fuori scala.

## Misure
| Raggi | | Testo | | Altezze | | Movimento | |
|---|---|---|---|---|---|---|---|
| `rXs` 6 | etichette, quadratini | `tMini` 11 | numeretti | `hMini` 28 | in una riga stretta | `rapido` 90 | premere, passarci sopra |
| `rS` 10 | righe, simboli | `tNota` 12 | spiegazioni | `hPiccolo` 32 | dentro un riquadro | `breve` 160 | cambiare stato, comparire |
| `rM` 14 | caselle, voci di lato | `tVoce` 13 | pulsanti, menu | `hNormale` 36 | pulsanti, campi | `medio` 240 | aprire, spostarsi |
| `rL` 18 | riquadri, tessere | `tTesto` 14 | testo | `hGrande` 42 | la cosa principale | `lungo` 420 | pannelli grandi |
| `rXl` 22 | fogli, colonne, finestrelle | `tCapo` 16 | titolo di un riquadro | | | | |
| `rFinestra` 28 | pannelli della scrivania | `tTitolo` 18, `tPagina` 22, `tTestata` 28 | titoli | `margine` 10 | intorno ai fogli | | |

- Quello che è tutto tondo è `radius: height / 2`: pulsanti, campi, interruttori, linguette, segnalini.
- Oltre 32 il testo è libero: orologi, copertine, codici da leggere da lontano.
- Pesi: Medium, DemiBold, Bold. Titoli in `display` (Space Grotesk), il resto in `font` (Manrope).

## Movimento
- Curve: `OutCubic` arriva, `InCubic` se ne va, `InOutCubic` si sposta, `OutBack` saltella (oggetti 3D), `InOutSine` respira. Molle: `mollaViva` per ciò che si tocca, `mollaCalma` per ciò che si sposta.
- Con «Meno movimento» le quattro durate valgono 0. Un movimento senza fine ha sempre `&& !fermo` in `running`.
- Mai `duration: Ui.breve` dentro un ciclo senza fine: con durata 0 girerebbe a vuoto.
- Oltre mezzo secondo è una scena (camion, genio, benvenuto) e ha i suoi tempi.

## Stati
Sopra `hover` · premuto si stringe a `premuto` (0.96) · scelto `scelta` · spento opacità 0.45 · fuoco da tastiera `Tasto {}` con bordo di 2. Quello che si preme ha la manina.

## Colori
- Mai un blu scritto a mano: `accent`, e `t1`/`t2` per le testate. La persona può scegliere viola o verde.
- `sole` è il secondo colore di Orbita: segnalini, Astro, il secondo dato di un grafico; `soleChiaro` sopra il colore pieno.
- `bene`, `attento`, `danger` per gli esiti; `tessera(i)` per le tessere colorate; `galleggia` per ciò che sta sopra a tutto; `velo` sotto una finestrella; `ombra` per le ombre.

## Pezzi comuni (app/ui)
`Btn` `IconBtn` `Field` `Pick` `Toggle` `Bar` `Menu` `Ask` `Group`/`Line` `Foglio` `Cielo`/`Scena` `Og`, e nuovi: `Vuoto` (non c'è niente: oggetto, titolo, cosa fare), `Avviso` (messaggio in basso, anche con un pulsante), `Fumetto` (nome di un simbolo), `Scorri` (barra per scorrere).
Una conferma (`Ask`) solo se si perde qualcosa; per dire com'è andata basta `Avviso`.

## Parole
**Togli**: esce da qui, ma non va perso (app, rete, dispositivo) · **Elimina**: sparisce quello che c'è scritto · **Sposta nel cestino** / **Svuota il cestino** · **Annulla** lascia tutto com'era · **Chiudi** chiude · **Fatto** finisce · **Va bene** risponde a un problema.

## Dove la personalità comanda
Calcolatrice a pixel, widget di carta, Cervello, camion e cestino, meteo, colori di Scrivi/Fogli/Presenta, benvenuto: tengono forme e colori loro. Rispettano comunque testo leggibile, «Meno movimento» e parole.
